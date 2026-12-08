"""Provision an approved launch or continuously operate one authenticated service role."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import assignments
import host
from recovery import ACTIVATION_REASONS, TIMING_REASONS
from host import encode, require
from qualify import OntologyPrerequisitePending, checker, read

CONTROLS = {"agent/ceo", "agent/scribe", "agent/auditor", "agent/supervisor"}
REQUIRED = CONTROLS | {"agent/pm", "agent/po", "agent/ta"}


def provision(home, suite):
    launch = home / "launch.json"
    path = home / "grant.json"
    require(not launch.is_symlink() and not path.is_symlink(), "linked authority file")
    grant = read(launch)
    require(not {"operators", "agents", "documents"}.intersection(grant), "use only launch roles")
    operators, agents, documents = {}, {}, {}
    for role in grant.pop("roles"):
        name = role["address"]
        require(assignments.valid_address(name) and name not in operators
                and name != "agent/governance-auditor"
                and role.keys() <= {"address", "credential", "documents", "provider"}, "invalid role")
        if name == "agent/observer":
            require(set(role) == {"address", "credential"}, "observer must be independent")
        operators[name] = role["credential"]
        if "provider" in role:
            provider = role["provider"]
            require(name not in CONTROLS and (provider is None or
                    grant.get("providers", {}).get(provider, {}).get("enabled") is True), "invalid routing")
            agents[name] = provider
        for doc in role.get("documents", []):
            target = suite / doc
            require(name != "agent/scribe" and target.resolve() == target and target.is_relative_to(suite)
                    and target.relative_to(suite).as_posix() == doc and target.suffix == ".md"
                    and ".git" not in target.parts and "\\" not in doc and ":" not in doc
                    and doc.casefold() not in {v.casefold() for v in documents}, "invalid document owner")
            documents[doc] = name
    require(REQUIRED <= operators.keys(), "missing launch role")
    grant.update(operators=operators, agents=agents, documents=documents)
    _, actor = host.authenticate(home, suite, grant)
    require(actor == "agent/ceo" and time.time() < grant.get("expires", float("inf")), "active CEO required")
    require(type(grant.get("concurrency", 1)) is int and grant.get("concurrency", 1) > 0, "invalid capacity")
    if not path.exists():
        require(not (home / "runtime.db").exists(), "recover the existing grant")
        with tempfile.NamedTemporaryFile(dir=home, delete=False) as stream:
            stream.write((encode(grant) + "\n").encode())
        try:
            os.link(stream.name, path)
        finally:
            Path(stream.name).unlink()
    require(read(path) == grant, "conflicting launch, reconcile before rebind")
    return host.execute("init", home, suite, grant, actor, {})


def serve(home, suite, once=False, role=None):
    """One principal per process. Dispatch children retain only the PM's execution context."""
    workers = []
    identity = None
    next_beat = 0
    while True:
        grant, actor = host.authenticate(home, suite)
        require(actor in {"agent/pm", "agent/supervisor", "agent/auditor"}
                and (not role or actor == "agent/" + role), "wrong service role")
        current = host.digest(encode(grant))
        require(identity in (None, current), "restart service after rebind")
        identity = current

        def call(command, **data):
            return host.execute(command, home, suite, grant, actor, data)

        pm = actor == "agent/pm"
        status = call("overview" if pm else "status")
        state = status["state"]
        result = {"actor": actor, "state": state}
        if actor == "agent/supervisor":
            result.update(call("tick"))
            if result["alerts"] and state == "running":
                result["state"] = "paused"
        elif state != "stopped" and time.monotonic() >= next_beat:
            if not pm:
                result.update(call("audit"))
                result.update(call("audit-progress"))
            if state == "running":
                try:
                    call("pulse")
                except host.recovery.CoverageExpired:
                    state = result["state"] = "paused"
                    result["coverageExpired"] = True
            policy = checker["load_policy"](Path(grant["governance"]) / "templates/agent-context/recovery-policy.json")
            next_beat = time.monotonic() + policy["pmHeartbeatSeconds" if pm else "auditorHeartbeatSeconds"]
        if pm and state == "running":
            result.update(call("recovery-scan"))
            if result["activationMisses"] or result["expired"]:
                status = call("overview")
            jobs = status["jobs"]
            waiting = [job["id"] for job in jobs if job["state"] == "blocked" and job.get("reason") in ACTIVATION_REASONS]
            if waiting:
                result["waitingForActivationRecovery"] = waiting
            existing = {job["id"] for job in jobs}
            escalated = {d["id"] for d in status["decisions"]}
            if status["pendingClarifications"]:
                result["waitingForClarification"] = status["pendingClarifications"]
            for job in jobs:
                key = f"blocked-{job['id']}-{job['attempts']}"
                if (job["state"] == "blocked" and job.get("reason") not in (*TIMING_REASONS, "owner clarification pending")
                        and key not in escalated):
                    call("escalate", id=key, question="Review assignment " + job["id"] + ": " + job["reason"])
            for key, item in grant.get("planning", {}).items():
                if key not in existing:
                    try:
                        jobs.append(dict(call("send", id=key), to=item["to"]))
                    except OntologyPrerequisitePending:
                        result.setdefault("waitingForOntology", []).append(key)
                    except assignments.AssignmentPending:
                        result.setdefault("waitingForAssignment", []).append(key)
            ready = {j["to"] for j in jobs if j["state"] == "queued" and j.get("providerReady", True) and grant["agents"].get(j["to"])
                     and status["agents"].get(j["to"]) != "running"}
            for _ in range(min(len(ready), grant.get("concurrency", 1) - len(workers))):
                workers.append(subprocess.Popen([sys.executable, "-E", "-s", host.__file__, "run", "--suite", suite],
                                                 stdout=subprocess.DEVNULL))
        for worker in workers.copy():
            code = worker.wait() if once or state == "stopped" else worker.poll()
            if code is not None:
                workers.remove(worker)
                if code:
                    call("escalate", id=f"dispatch-{time.time_ns()}", question="Dispatch failed. Reconcile blocked work.")
                    raise RuntimeError("dispatch failed, reconcile before restarting")
        if once or state == "stopped" or any(result.get(k) for k in ("alerts", "expired", "activationMisses",
                                                                   "operationChecks", "nudges", "overduePm",
                                                                   "coverageExpired")):
            print(encode(result), flush=True)
        if once or state == "stopped":
            return
        time.sleep(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("provision", "serve"))
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--role", choices=("pm", "auditor", "supervisor"))
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        home, suite = Path(os.environ["VC_RUNTIME_HOME"]), args.suite.resolve(strict=True)
        if args.command == "provision":
            require(not args.once and not args.role, "service options require serve")
            print(encode(provision(home, suite)))
        else:
            serve(home, suite, args.once, args.role)
    except Exception as error:
        print(encode({"error": str(error)}))
        raise SystemExit(1)
