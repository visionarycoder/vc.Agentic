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
import tempfile
import time


def require(test, reason):
    if not test:
        raise ValueError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def authenticate(home, suite):
    require(home.is_absolute() and home.resolve() == home and
            not home.is_relative_to(suite) and not suite.is_relative_to(home),
            "use a dedicated absolute host directory outside the suite")
    if os.name == "posix":
        require(home.stat().st_uid == os.getuid() and not home.stat().st_mode & 0o077,
                "host directory must be private to its owner")
    from qualify import read
    grant = read(home / "grant.json")
    config = read(suite / "framework.json")
    require(grant["root"] == str(suite) and grant["suiteId"] == config["suiteId"]
            and grant["suiteId"] and grant["launch"], "suite or launch mismatch")
    token = os.environ.get("VC_RUNTIME_TOKEN", "")
    operators = grant["operators"]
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


def publish(suite, proposal):
    path = suite / proposal["path"]
    require(path.is_relative_to(suite) and path.resolve() == path and path.suffix == ".md"
            and ".git" not in path.parts, "unapproved destination")
    data = proposal["content"].encode()
    current = digest(path.read_bytes()) if path.exists() else None
    if current != digest(data):  # a crash may have occurred after replacement
        require(current == proposal["expected"], "destination revision changed")
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temp = Path(stream.name)
        try:
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    require(digest(path.read_bytes()) == digest(data), "publication verification failed")
    return digest(data)


def execute(command, home, suite, grant, actor, payload):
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
        verify_chain(db)
        result = apply(command, home, suite, grant, actor, payload, state)
        snapshot = encode(state)
        if not item or snapshot != item[0]:
            db.execute("INSERT OR REPLACE INTO runtime VALUES(1,?)", (snapshot,))
        if command not in ("status", "audit", "read") and (not item or snapshot != item[0] or command == "delivery"):
            record(db, actor, command, {"snapshot": digest(snapshot), "request": digest(encode(payload)),
                                       "id": payload.get("id"), "generation": state["generation"]})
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
    if command == "pulse":
        require(actor in ("agent/pm", "agent/auditor") and state["state"] == "running", "inactive service")
        state["beats"][actor] = time.monotonic()
        return {"actor": actor}
    if command == "audit":
        role("auditor")
        return {"valid": True, "generation": state["generation"]}
    if command in ("status", "init"):
        return {**{k: state[k] for k in ("state", "generation", "intake", "reserved")},
                **{key: sum(j["state"] == key for j in jobs.values())
                   for key in ("queued", "running", "completed", "blocked")},
                "agents": {a: "running" if any(j["to"] == a for j in active) else "sleeping"
                           for a in agents}}
    if command == "rebind":
        role("ceo")
        require(state["state"] == "stopped" and "hold" not in state and not active,
                "stop and reconcile active work before replacing a grant")
        raw = (home / "next-grant.json").read_bytes()
        require(digest(raw) == p["sha256"], "unapproved successor grant")
        successor = json.loads(raw)
        require(all(grant[k] == successor[k] for k in ("suiteId", "root", "launch"))
                and successor["operators"]["agent/ceo"], "different launch or missing CEO")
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
            alerts = [a for a, limit in limits.items() if not 0 <= time.monotonic() - state["beats"][a] < limit]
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
    if command == "delivery":
        role("scribe")
        from delivery import execute as deliver
        action = p["command"]
        if action in ("read", "history", "next", "publication-revision"):
            return deliver(home, suite, grant, action, {k: v for k, v in p.items() if k != "command"})
        if action in ("init", "activate"):
            require(state["state"] == "stopped" and "hold" not in state, "stop first")
            return deliver(home, suite, grant, action, {k: v for k, v in p.items() if k != "command"})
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
    gate = "ready" if command in (*transitions, "discover") else "planned"
    if command in ("propose", "publish"):
        path = p["path"] if command == "propose" else state["proposals"][p["id"]]["path"]
        if grant["documents"][path] == "agent/po" and path.startswith("docs/business/"):
            gate = "ready"
    evidence = verify(home, suite, grant, gate)
    require(evidence, "missing qualification")
    now = time.time()
    require(now < grant.get("expires", float("inf")), "grant expired")
    if command in transitions:
        if command != "resume":
            state["generation"] += 1
            for job in active:
                job.update(state="blocked", reason="previous activation, reconcile effects")
        state["beats"] = dict.fromkeys(("agent/pm", "agent/auditor"), time.monotonic())
        state["state"] = "running"
        return {"state": "running", "generation": state["generation"]}
    require(state["state"] == "running", "host is not running")
    if command == "delivery":
        return deliver(home, suite, grant, action, {k: v for k, v in p.items() if k != "command"})
    if command == "discover":
        role("po")
        return {"intake": state["intake"], "suiteId": grant["suiteId"]}
    if command == "propose":
        require(grant["documents"][p["path"]] == actor and actor != "agent/scribe" and p["content"] and "expected" in p,
                "owner and expected revision required")
        proposal = {"owner": actor, "path": p["path"], "content": p["content"],
                    "expected": p["expected"], "evidence": evidence}
        require(state["proposals"].setdefault(p["id"], proposal) == proposal, "proposal ID reused")
        return {"id": p["id"]}
    if command == "publish":
        role("scribe")
        proposal = state["proposals"][p["id"]]
        require(proposal["evidence"] == evidence, "stale proposal")
        if "published" in proposal:
            destination = suite / proposal["path"]
            require(destination.resolve() == destination and digest(destination.read_bytes()) == proposal["published"],
                    "published destination changed")
        else:
            proposal["published"] = publish(suite, proposal)
        return {"sha256": proposal["published"]}
    if command == "send":
        role("pm")
        require(p["to"] in agents and isinstance(p["message"], str) and p["message"]
                and isinstance(p["id"], str) and p["id"] and type(p.get("priority", 0)) is int,
                "invalid assignment")
        job = jobs.setdefault(p["id"], dict(id=p["id"], to=p["to"], message=p["message"],
                              priority=p.get("priority", 0), created=time.time_ns(), attempts=0,
                              state="queued", request=digest(encode(p)), evidence=evidence))
        require(job["request"] == digest(encode(p)), "message ID reused")
        return {"id": p["id"], "state": job["state"]}
    if command == "retry":
        role("pm")
        job = jobs[p["id"]]
        require(job["state"] == "blocked" and p["reconciliation"] and job["evidence"] == evidence,
                "reconciliation required")
        require(job["attempts"] <= min(grant.get("retries", 3), 3), "recovery exhausted")
        job.update(state="queued", reconciliation=p["reconciliation"])
        return {"state": "queued"}
    if command in ("receive", "run"):
        if command == "run":
            role("pm")
        busy = [j["to"] for j in active]
        if len(active) >= grant.get("concurrency", 1):
            return None
        for job in sorted(jobs.values(), key=lambda j: (-j["priority"], j["created"])):
            address = job["to"]
            if job["state"] != "queued" or address in busy or job["evidence"] != evidence:
                continue
            provider = agents[address]
            if command == "receive" and address != actor:
                continue
            if command == "run" and not provider:
                continue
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
                       until=now + config.get("timeout", grant.get("leaseSeconds", 600)) + (10 if config else 0),
                       executor=actor, generation=state["generation"])
            return {k: job[k] for k in ("id", "to", "message", "lease", "until")}
        return None
    require(command in ("ack", "fail"), "unknown command")
    job = jobs[p["id"]]
    require(job.get("executor") == actor and job["lease"] == p["lease"] and
            job["generation"] == state["generation"] and job["state"] == "running"
            and job["until"] > now and job["evidence"] == evidence, "inactive lease")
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
