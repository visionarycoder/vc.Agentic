"""Local operator endpoint. Run only in the protected host account."""
import argparse
from contextlib import closing
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time


def require(test, reason):
    if not test:
        raise ValueError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


PLANNERS = {
    "discovery": r"agent/po",
    "architecture": r"agent/(sa|ea|aa/[a-z0-9][a-z0-9.-]*|security-architect|devops-architect)",
    "verification-design": r"agent/ta",
    "planning": r"agent/pm",
}


def validate_planning(grant):
    require(isinstance(grant.get("planning", {}), dict) and isinstance(grant.get("planningDocuments", []), list),
            "invalid planning grant")
    for key, item in grant.get("planning", {}).items():
        require(key.strip() and set(item) == {"kind", "to", "message"} and item["kind"] in PLANNERS
                and re.fullmatch(PLANNERS[item["kind"]], item["to"]) and item["to"] in grant["agents"]
                and isinstance(item["message"], str) and item["message"].strip(), "invalid planning assignment")
    for path in grant.get("planningDocuments", []):
        owner = grant["documents"].get(path, "")
        require(path.startswith(("docs/business/", "docs/design/", "docs/adr/", "docs/plan/"))
                and path.endswith(".md") and not set(path.split("/")) & {"", ".", "..", ".git"}
                and "\\" not in path and ":" not in path and
                any(re.fullmatch(pattern, owner) for pattern in PLANNERS.values()), "invalid planning document")


def authenticate(home, suite, grant=None):
    require(home.is_absolute() and home.resolve() == home and
            not home.is_relative_to(suite) and not suite.is_relative_to(home),
            "use a dedicated absolute host directory outside the suite")
    if os.name == "posix":
        require(home.stat().st_uid == os.getuid() and not home.stat().st_mode & 0o077,
                "host directory must be private to its owner")
    from qualify import read
    if grant is None:
        grant = read(home / "grant.json")
    validate_planning(grant)
    config = read(suite / "framework.json")
    require(grant["root"] == str(suite) and grant["suiteId"] == config["suiteId"]
            and grant["suiteId"] and grant["launch"], "suite or launch mismatch")
    token = os.environ.get("VC_RUNTIME_TOKEN", "")
    operators = grant["operators"]
    identities = grant.get("principals", {})
    require(isinstance(identities, dict) and identities.keys() <= operators.keys()
            and all(isinstance(value, str) and value.strip() for value in identities.values()),
            "invalid recorded principal identities")
    require(token and len(set(operators.values())) == len(operators) and
            all(re.fullmatch("[0-9a-f]{64}", key) for key in operators.values()), "invalid credentials")
    for actor, key in operators.items():
        if hmac.compare_digest(key, digest(token)):
            return grant, actor
    raise ValueError("unknown credential")


def verify_chain(db):
    previous = ""
    for row in db.execute("SELECT * FROM events ORDER BY seq"):
        require(digest(previous + encode(row[:-1])) == row[-1], "broken audit chain")
        previous = row[-1]
    return previous


def record(db, actor, kind, data):
    seq, previous = db.execute(
        "SELECT seq,digest FROM events ORDER BY seq DESC LIMIT 1").fetchone() or (0, "")
    row = (seq + 1, time.time_ns(), actor, kind, encode(data))
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (*row, digest(previous + encode(row))))


def execute(command, home, suite, grant, actor, payload):
    if command in ("write", "publish"):
        _execute("prepare-" + command, home, suite, grant, actor, payload)
        command = "apply-" + command
    return _execute(command, home, suite, grant, actor, payload)


def _execute(command, home, suite, grant, actor, payload):
    from authority import verify as verify_authority
    from qualify import read
    require(read(home / "grant.json") == grant, "host grant changed")
    if command == "init":
        require(actor == "agent/ceo", "CEO required")
    verify_authority(home, suite, grant, command == "init")
    path = home / "runtime.db"
    require(not path.is_symlink() and (path.exists() or command == "init"), "initialize host first")
    with closing(sqlite3.connect(path, timeout=30)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if command == "init":
            require(actor == "agent/ceo", "CEO required")
            db.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,stamp,actor,kind,detail,digest)")
            db.execute("CREATE TABLE IF NOT EXISTS runtime(id INTEGER PRIMARY KEY, snapshot TEXT)")
        item = db.execute("SELECT snapshot FROM runtime WHERE id=1").fetchone()
        if item:
            state = json.loads(item[0])
            last = db.execute("SELECT detail FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            require(last and json.loads(last[0])["snapshot"] == digest(item[0]), "state integrity failure")
        else:
            require(command == "init" and not db.execute("SELECT 1 FROM events").fetchone(),
                    "missing runtime state")
            state = dict(state="stopped", generation=0, grant=digest(encode(grant)), jobs={},
                         proposals={}, intake=["ontology", "requirements"], reserved={})
        require(state["grant"] == digest(encode(grant)), "host grant changed")
        if command not in ("status", "overview", "pulse", "tick"):
            verify_chain(db)
        if command in ("pulse", "start", "restart", "resume", "tick"):
            db.execute("CREATE TABLE IF NOT EXISTS heartbeats(actor TEXT PRIMARY KEY, stamp REAL)")
        if command == "pulse":
            require(actor in ("agent/pm", "agent/auditor") and state["state"] == "running"
                    and time.time() < grant.get("expires", float("inf")), "inactive service")
            db.execute("INSERT OR REPLACE INTO heartbeats VALUES(?,?)", (actor, time.monotonic()))
            return {"actor": actor}
        if command == "tick":
            payload = dict(db.execute("SELECT actor,stamp FROM heartbeats"))
        require(read(home / "grant.json") == grant, "host grant changed")
        failure = None
        try:
            result = apply(command, home, suite, grant, actor, payload, state)
        except (ValueError, OSError, KeyError, TypeError) as error:
            if command not in ("prepare-write", "apply-write", "prepare-publish", "apply-publish"):
                raise
            failure = error
            job = state["jobs"].get(str(payload.get("assignment")), {})
            proposal = state["proposals"].get(str(payload.get("id")), {})
            owner = proposal.get("owner") or job.get("construction", {}).get("owner")
            report = dict(actor=actor, owner=owner, action=command, id=payload.get("id"),
                          assignment=payload.get("assignment"), path=proposal.get("path", payload.get("path")),
                          reason=str(error), requestSha256=digest(encode(payload)))
            state.setdefault("notices", {}).setdefault(digest(encode(report)), report)
            if job.get("state") == "running" and job.get("executor") == actor and job.get("lease") == payload.get("lease"):
                job.update(state="blocked", reason="denied write, reconcile effects")
        if command in ("start", "restart", "resume"):
            db.executemany("INSERT OR REPLACE INTO heartbeats VALUES(?,?)",
                           [(service, time.monotonic()) for service in ("agent/pm", "agent/auditor")])
        if command in ("status", "overview", "audit", "read", "readiness", "notices", "verification-task"):
            return result
        snapshot = encode(state)
        if not item or snapshot != item[0]:
            db.execute("INSERT OR REPLACE INTO runtime VALUES(1,?)", (snapshot,))
        if command == "tick" and item[0] != snapshot:
            verify_chain(db)
        if not item or snapshot != item[0] or command == "delivery":
            record(db, actor, command, {"snapshot": digest(snapshot), "request": digest(encode(payload)),
                                       "id": payload.get("id"), "generation": state["generation"]})
    if failure is not None:
        raise failure
    return result


def apply(command, home, suite, grant, actor, p, state):
    def role(name):
        require(actor == "agent/" + name, "requires " + name)

    jobs = state["jobs"]
    agents = grant.get("agents", {})
    now = time.time()
    active = [j for j in jobs.values() if j["state"] == "running"]
    if command not in ("pause", "stop", "hold"):
        require(now < grant.get("expires", float("inf")), "grant expired")
    if command == "audit":
        role("auditor")
        return {"valid": True, "generation": state["generation"]}
    if command in ("escalate", "decide"):
        decisions = state.setdefault("decisions", {})
        key = p["id"]
        require(isinstance(key, str) and key.strip(), "missing decision ID")
        if command == "escalate":
            require(actor in ("agent/pm", "agent/auditor", "agent/supervisor")
                    and isinstance(p["question"], str) and p["question"].strip(), "invalid escalation")
            item = decisions.setdefault(key, dict(id=key, actor=actor, question=p["question"]))
            require(item["actor"] == actor and item["question"] == p["question"], "escalation ID reused")
        else:
            role("ceo")
            require(key in decisions, "unknown escalation")
            item = decisions[key]
            require(isinstance(p["answer"], str) and p["answer"].strip()
                    and item.setdefault("answer", p["answer"]) == p["answer"], "invalid or conflicting decision")
        return item
    if command == "notices":
        return [note for note in state.get("notices", {}).values()
                if actor in ("agent/ceo", "agent/pm", "agent/auditor", note["owner"], note["actor"])]
    if command in ("status", "init", "overview"):
        status = {k: state[k] for k in ("state", "generation", "intake", "reserved")}
        status.update({key: sum(j["state"] == key for j in jobs.values())
                       for key in ("queued", "running", "completed", "blocked")})
        status["agents"] = {a: "running" if any(j["to"] == a for j in active) else "sleeping" for a in agents}
        if command == "overview":
            require(actor in ("agent/ceo", "agent/pm"), "CEO or PM required")
            status.update(hold=state.get("hold"), decisions=list(state.get("decisions", {}).values()),
                          notices=list(state.get("notices", {}).values()),
                          jobs=[{**{k: j[k] for k in ("id", "to", "state", "attempts", "reason", "generation") if k in j},
                                 "providerReady": not (j.get("construction") or j.get("verification"))
                                 and all(jobs[k]["state"] == "completed" for k in j.get("after", []))}
                                for j in jobs.values()])
        return status
    if command == "rebind":
        role("ceo")
        require(state["state"] == "stopped" and "hold" not in state and not active,
                "stop and reconcile active work before replacing a grant")
        raw = (home / "next-grant.json").read_bytes()
        require(digest(raw) == p["sha256"], "unapproved successor grant")
        successor = json.loads(raw)
        validate_planning(successor)
        require(all(grant.get(k) == successor.get(k) for k in ("suiteId", "root", "launch", "authorityHome"))
                and successor["operators"]["agent/ceo"], "different launch, authority registry or missing CEO")
        from construction import principal
        replaced = {a for a in agents if a not in successor["agents"] or
                    agents[a] != successor["agents"][a] or
                    grant["operators"][a] != successor["operators"].get(a)}
        require(not any(job["to"] in replaced and job["state"] != "completed" for job in jobs.values()),
                "resolve outstanding obligations before changing an address")
        retired = set(state.get("retired", [])) | (grant["operators"].keys() - successor["operators"].keys()) | (
            agents.keys() - successor["agents"].keys())
        require(not retired & successor["operators"].keys(), "retired address cannot be registered")
        require(all(principal(grant, a) == principal(successor, a)
                    for a in grant["operators"].keys() & successor["operators"].keys()), "principal identity changed")
        state["retired"] = sorted(retired)
        state["grant"] = digest(encode(successor))
        return {"approved": p["sha256"]}
    if command == "read":
        job = jobs[p["id"]]
        require(actor in (job["to"], "agent/pm"), "private mailbox")
        return {k: v for k, v in job.items() if k != "lease"}
    if command == "tick":
        role("supervisor")
        expired = [j for j in active if j["until"] <= now]
        for job in expired:
            job.update(state="blocked", reason="expired lease, reconcile effects")
        alerts = []
        if state["state"] == "running" and "governance" in grant:
            from qualify import checker
            policy = checker["load_policy"](Path(grant["governance"]) / "templates/agent-context/recovery-policy.json")
            limits = {"agent/pm": policy["pmRecoverySeconds"],
                      "agent/auditor": policy["auditorHeartbeatSeconds"] * policy["missedHeartbeatThreshold"]}
            alerts = [a for a, limit in limits.items() if a not in p or not 0 <= time.monotonic() - p[a] < limit]
            if alerts:
                state.update(state="paused", hold={"missing": alerts})
        return {"expired": [j["id"] for j in expired], "alerts": alerts}
    if command == "hold":
        role("auditor")
        if state["state"] != "stopped":
            state["state"] = "paused"
        state["hold"] = p["reason"]
        return {"state": state["state"]}
    if command == "release":
        role("auditor")
        state.pop("hold", None)
        return {"state": state["state"]}
    plans = grant.get("planning", {})
    gate = "planned"
    if command == "delivery":
        role("scribe")
        from delivery import execute as deliver
        action = p["command"]
        def journal():
            return deliver(home, suite, grant, action, {k: v for k, v in p.items() if k != "command"})
        if action in ("read", "history", "next", "publication-revision", "contract-publication", "generation"):
            return journal()
        if action in ("confirm-at", "assess"):
            gate = "ready"
        if action == "advance":
            from qualify import read
            request = read(home / "request.json")
            control = read(home / "control.json")
            require(control["RequestHash"] == digest((home / "request.json").read_bytes())
                    and control["Suite"] == grant["suiteId"] and control["Launch"] == grant["launch"],
                    "mismatched delivery request")
            if request["Target"] == "Blocked":
                return journal()
            if request["Kind"] == "planning":
                require(request["Item"] in plans and plans[request["Item"]]["to"] == control["Worker"],
                        "unregistered planning transition")
                gate = "ready"
            elif request["Target"] in ("Requested", "Defined"):
                gate = "ready"
            for name in ("scope.json", "delivery.json"):
                if name == "delivery.json" and request["Kind"] == "integration" and request["Target"] in ("Accepted", "Completed"):
                    from files import target
                    final = target(home, "evidence/delivery.json")
                    require(control["Digests"][name] == digest(final.read_bytes()), "unconfirmed integration evidence")
                    baseline = read(home / name)
                    integrated = read(final)
                    changed = {"candidate", "runs", "features", "applications", "closure"}
                    require({k: v for k, v in integrated.items() if k not in changed} ==
                            {k: v for k, v in baseline.items() if k not in changed}, "integrated plan differs from approval")
                    continue
                require(control["Digests"][name] == digest((home / name).read_bytes()),
                        "journal evidence differs from active decision")
        if action in ("init", "activate"):
            require(state["state"] == "stopped" and "hold" not in state, "stop first")
            return journal()
    transitions = {"start": (["stopped"], "running"), "pause": (["running"], "paused"),
                   "resume": (["paused"], "running"), "restart": (["running", "paused"], "running"),
                   "stop": (["paused", "running"], "stopped")}
    if command in transitions:
        role("ceo")
        sources, target = transitions[command]
        require(state["state"] in sources, "invalid transition")
        if target != "running":
            state["state"] = target
            return {"state": target}
    require("hold" not in state, "audit hold")
    from qualify import verify
    if command == "readiness":
        require(actor in ("agent/ceo", "agent/pm", "agent/auditor") and not p,
                "Readiness inspection requires CEO, PM or auditor and no input")
    if command in (*transitions, "discover", "receive", "run", "readiness"):
        gate = "ready"
    if command == "send":
        role("pm")
        require(p.keys() <= {"id", "to", "message", "priority", "after", "verification"} and
                ("id" in p and (p["id"] in plans or {"to", "message"} <= p.keys())), "invalid dispatch fields")
        if p["id"] in plans:
            item = plans[p["id"]]
            p = {"to": item["to"], "message": item["message"], **p}
            require(all(p[k] == item[k] for k in ("to", "message")) and not p.keys() & {"after", "verification"},
                    "planning assignment mismatch")
            gate = "ready"
    if command in ("retry", "ack", "fail"):
        gate = jobs[p["id"]].get("gate", "planned")
    if command in ("propose", "prepare-publish", "apply-publish"):
        path = p["path"] if command == "propose" else state["proposals"][p["id"]]["path"]
        if path in grant.get("planningDocuments", []) or (
                grant["documents"][path] == "agent/po" and path.startswith("docs/business/")):
            gate = "ready"
    evidence = verify(home, suite, grant, gate)
    require(evidence, "missing qualification")
    now = time.time()
    require(now < grant.get("expires", float("inf")), "grant expired")
    if command == "readiness":
        return dict(scope="development", gate=gate, decisionSha256=evidence,
                    state=state["state"], generation=state["generation"])
    if command in transitions:
        if (home / "delivery.db").exists():
            from delivery import execute as deliver
            current = deliver(home, suite, grant, "generation", {})["result"]
            generation = state["generation"]
            if current == generation:
                current = deliver(home, suite, grant, "activate", {}, expected_generation=generation)["result"]
            require(current == generation + 1, "reconcile the delivery generation before activation")
        state["generation"] += 1
        for job in active:
            job.update(state="blocked", reason="previous activation, reconcile effects")
        state.pop("beats", None)
        state["state"] = "running"
        return {"state": "running", "generation": state["generation"]}
    require(state["state"] == "running", "host is not running")
    if command == "delivery":
        if action == "advance" and request["Kind"] != "planning":
            from provenance import candidate, integrity
            if request["Target"] not in ("Requested", "Defined"):
                job = jobs.get(request["Item"])
                require(job and job.get("generation") == state["generation"] and job["evidence"] == evidence
                        and job.get("execution") == control["Execution"]
                        and control["Generation"] == f"pm@{state['generation']}"
                        and control["Worker"] == job["to"] and control["Manager"] == "agent/pm",
                        "delivery transition differs from the active assignment")
                if request["Kind"] == "service":
                    result = deliver(home, suite, grant, "contract-publication",
                                     {"dependencies": request["Dependencies"]})["result"]
                    require(control["Receipts"].get("publication") == result["Reference"],
                            "delivery contract publication changed")
            if request["Target"] == "Ready for Review":
                item = candidate(suite, state, control["Receipts"]["candidate"], evidence)
                require(item["item"] == request["Item"], "candidate belongs to another item")
            elif request["Target"] in ("Accepted", "Completed"):
                integrity(home, suite, grant, state, request["Item"], control["Receipts"], evidence)
        return journal()
    if command == "discover":
        role("po")
        return {"intake": state["intake"], "suiteId": grant["suiteId"]}
    if command in ("audit-debt", "justify-debt", "defer-debt", "request-increment-closure", "close-increment"):
        import debt
        if command == "audit-debt":
            role("auditor")
            return debt.scan(home, suite, grant, state, p, evidence)
        if command == "justify-debt":
            role("sa")
            return debt.justify(suite, grant, state, p, evidence)
        if command == "defer-debt":
            role("ceo")
            return debt.defer(suite, grant, state, p, evidence)
        if command == "request-increment-closure":
            role("pm")
            return debt.request_closure(home, suite, grant, state, p, evidence)
        role("scribe")
        return debt.close(home, suite, grant, state, p, evidence)
    if command in ("freeze-candidate", "approve-verification-plan", "verification-task",
                   "observe-verification", "approve-verification", "review-candidate"):
        import provenance
        if command == "freeze-candidate":
            role("pm")
            return provenance.freeze(suite, grant, state, p, evidence)
        if command == "verification-task":
            return provenance.task(suite, grant, actor, state, p, evidence, now)
        if command == "observe-verification":
            role("observer")
            return provenance.observe(home, suite, grant, state, p, evidence, now)
        if command == "review-candidate":
            return provenance.review_candidate(home, suite, grant, actor, state, p, evidence)
        role("ta")
        if command == "approve-verification-plan":
            return provenance.design(suite, grant, state, p, evidence)
        return provenance.approve(home, suite, grant, state, p, evidence)
    if command in ("approve-plan", "prepare-write", "apply-write"):
        from construction import approve, write
        if command == "approve-plan":
            return approve(home, suite, grant, actor, state, p, evidence)
        return write(home, suite, grant, actor, state, p, evidence, now, command == "prepare-write")
    if command == "propose":
        from files import target
        require(grant["documents"][p["path"]] == actor and actor != "agent/scribe" and p["content"] and "expected" in p,
                "owner and expected revision required")
        require(target(suite, p["path"]).suffix == ".md", "Scribe only publishes Markdown")
        proposal = {"owner": actor, "path": p["path"], "content": p["content"],
                    "expected": p["expected"], "evidence": evidence}
        saved = state["proposals"].setdefault(p["id"], proposal)
        require(all(saved[k] == v for k, v in proposal.items()), "proposal ID reused")
        return {"id": p["id"]}
    if command in ("prepare-publish", "apply-publish"):
        from files import record_effect, replace, revision, target
        role("scribe")
        proposal = state["proposals"][p["id"]]
        require(proposal["evidence"] == evidence, "stale proposal")
        destination = target(suite, proposal["path"])
        data = proposal["content"].encode()
        expected = digest(data)
        actual = revision(destination)
        if "published" in proposal:
            require(actual == proposal["published"], "published destination changed")
        elif not proposal.get("prepared"):
            require(command == "prepare-publish" and actual == proposal["expected"], "destination revision changed")
            proposal["prepared"] = True
        elif command == "apply-publish":
            if actual != expected:
                require(actual == proposal["expected"], "destination revision changed")
                replace(destination, data)
            require(revision(destination) == expected, "publication verification failed")
            proposal["published"] = expected
            record_effect(state, proposal)
        return {"sha256": expected}
    if command == "send":
        require(p["to"] in agents and isinstance(p["message"], str) and p["message"]
                and isinstance(p["id"], str) and p["id"] and type(p.get("priority", 0)) is int,
                "invalid assignment")
        key = p["id"]
        request = digest(encode(p))
        if key in jobs:
            job = jobs[key]
            require(job["request"] == request and job["evidence"] == evidence, "message ID reused or superseded")
            return {"id": key, "state": job["state"]}
        after = p.get("after", [])
        require(isinstance(after, list) and len(set(after)) == len(after) and all(k in jobs for k in after),
                "assignments can wait only on distinct registered dependencies")
        job = dict(id=key, to=p["to"], message=p["message"], priority=p.get("priority", 0),
                   created=time.time_ns(), attempts=0, state="queued", request=request,
                   gate=gate, evidence=evidence, after=after)
        if key in grant.get("construction", {}):
            from construction import authorize_assignment
            from provenance import snapshot
            require(gate == "planned" and "verification" not in p, "construction requires the planned gate")
            job["construction"] = authorize_assignment(home, suite, grant, state, key, p["to"], evidence)
            job["baseline"] = snapshot(suite)
            job["baselineSequence"] = state.get("fileEffectSequence", 0)
        if "verification" in p:
            from provenance import verification_assignment
            job["verification"] = verification_assignment(suite, grant, state, key, p["to"], p["verification"], evidence)
        jobs[key] = job
        return {"id": p["id"], "state": job["state"]}
    if command == "retry":
        role("pm")
        job = jobs[p["id"]]
        require(job["state"] == "blocked" and p["reconciliation"] and job["evidence"] == evidence,
                "reconciliation required")
        require(job["attempts"] <= min(grant.get("retries", 3), 3), "recovery exhausted")
        require(job["id"] not in state.get("verificationRuns", {}), "observed result requires a new assignment")
        if job.get("construction"):
            from construction import authorize_assignment, reconcile
            authorize_assignment(home, suite, grant, state, job["id"], job["to"], evidence)
            reconcile(suite, state, job["id"])
        job.pop("reason", None)
        job.update(state="queued", reconciliation=p["reconciliation"])
        return {"state": "queued"}
    if command in ("receive", "run"):
        if command == "run":
            role("pm")
        else:
            require(actor in agents, "unregistered recipient")
        busy = [j["to"] for j in active]
        if len(active) >= grant.get("concurrency", 1):
            return None
        for job in sorted(jobs.values(), key=lambda j: (-j["priority"], j["created"])):
            address = job["to"]
            if job["state"] != "queued" or (command == "receive" and address != actor):
                continue
            if job["evidence"] != evidence:
                job.update(state="blocked", reason="superseded assignment, issue a new ID")
                continue
            if address in busy or any(jobs[k]["state"] != "completed" for k in job.get("after", [])):
                continue
            if command == "run" and (job.get("construction") or job.get("verification")):
                continue
            provider = agents[address]
            if command == "run" and not provider:
                continue
            if job.get("gate", "planned") == "planned":
                require(verify(home, suite, grant, "planned") == evidence, "assignment decision changed")
                now = time.time()
                require(now < grant.get("expires", float("inf")), "grant expired")
            config = grant.get("providers", {}).get(provider, {}) if command == "run" else {}
            if command == "run":
                require(config and config.get("enabled") is True, "provider unavailable")
                if sum(agents[a] == provider for a in busy) >= config.get("concurrency", 1):
                    continue
                for key in ("maxTokens", "maxCostMicros"):
                    if key in grant.get("budget", {}):
                        amount = config[key] + state["reserved"].get(key, 0)
                        require(0 < config[key] and amount <= grant["budget"][key], "budget exhausted")
                        state["reserved"][key] = amount
            job.update(state="running", attempts=job["attempts"] + 1, lease=secrets.token_hex(32),
                       execution=secrets.token_hex(16),
                       until=now + config.get("timeout", grant.get("leaseSeconds", 600)) + (10 if config else 0),
                       executor=actor, generation=state["generation"])
            return {k: job[k] for k in ("id", "to", "message", "lease", "until", "execution", "verification") if k in job}
        return None
    require(command in ("ack", "fail"), "unknown command")
    job = jobs[p["id"]]
    require(job.get("executor") == actor and job["lease"] == p["lease"] and
            job["generation"] == state["generation"] and job["state"] == "running"
            and job["until"] > now and job["evidence"] == evidence, "inactive lease")
    if command == "ack":
        require(not any(v["assignment"] == job["id"] and v["state"] == "prepared"
                        for v in state.get("sourceEffects", {}).values()), "reconcile pending file effects first")
        if "verification" in job:
            run = state.get("verificationRuns", {}).get(job["id"])
            require(run and run["execution"] == job["execution"], "controlled test execution is missing")
    if command == "fail":
        job["reason"] = "failed assignment, reconcile effects"
    job.update(state="completed" if command == "ack" else "blocked", result=p["result"])
    return {"id": job["id"], "state": job["state"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command")
    parser.add_argument("--suite", required=True, type=Path)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    home = Path(os.environ["VC_RUNTIME_HOME"])
    suite = args.suite.resolve(strict=True)
    grant, actor = authenticate(home, suite)
    payload = json.loads(args.input.read_text(encoding="utf-8")) if args.input else {}
    require(isinstance(payload, dict), "request object required")
    result = execute(args.command, home, suite, grant, actor, payload)
    if args.command == "run" and result:
        from providers import dispatch
        response = {k: result[k] for k in ("id", "lease")}
        try:
            response["result"] = dispatch(grant["providers"][grant["agents"][result["to"]]], result["message"])
            outcome = "ack"
        except Exception:
            response["result"] = "provider failure, reconcile before retry"
            outcome = "fail"
        grant, actor = authenticate(home, suite)
        result = execute(outcome, home, suite, grant, actor, response)
        require(outcome == "ack", "provider failure, assignment blocked")
    print(encode(result))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(encode({"error": str(error)}))
        raise SystemExit(1)
