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

import assignments


def require(test, reason):
    if not test:
        raise ValueError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


PLANNERS = {
    "discovery": r"agent/po",
    "architecture": rf"agent/(sa|ea|aa/{assignments.COMPONENT}|security-architect|devops-architect)",
    "verification-design": r"agent/ta",
    "planning": r"agent/pm",
}
DESIGN_PURPOSES = ("architecture", "verification-design")


def planning_gate(item):
    return "design" if item["kind"] in DESIGN_PURPOSES else "ready"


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
    from qualify import read
    require(read(home / "grant.json") == grant, "host grant changed")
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
        result = apply(command, home, suite, grant, actor, payload, state)
        if command in ("start", "restart", "resume"):
            db.executemany("INSERT OR REPLACE INTO heartbeats VALUES(?,?)",
                           [(service, time.monotonic()) for service in ("agent/pm", "agent/auditor")])
        if command in ("status", "overview", "audit", "read", "readiness", "clarifications"):
            return result
        snapshot = encode(state)
        if not item or snapshot != item[0]:
            db.execute("INSERT OR REPLACE INTO runtime VALUES(1,?)", (snapshot,))
        if command == "tick" and item[0] != snapshot:
            verify_chain(db)
        if not item or snapshot != item[0] or command == "delivery":
            record(db, actor, command, {"snapshot": digest(snapshot), "request": digest(encode(payload)),
                                       "id": payload.get("id"), "generation": state["generation"]})
        return result


def apply(command, home, suite, grant, actor, p, state):
    def role(name):
        require(actor == "agent/" + name, "requires " + name)

    jobs = state["jobs"]
    clarifications = state.get("clarifications", {})
    agents = grant.get("agents", {})
    operators = grant["operators"]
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
    if command in ("status", "init", "overview"):
        status = {k: state[k] for k in ("state", "generation", "intake", "reserved")}
        status.update({key: sum(j["state"] == key for j in jobs.values())
                       for key in ("queued", "running", "responded", "needs-clarification", "submitted", "blocked")})
        status["responded"] += sum(j["state"] == "completed" for j in jobs.values())
        status["agents"] = {a: "running" if any(j["to"] == a for j in active) else "sleeping" for a in agents}
        if command == "overview":
            require(actor in ("agent/ceo", "agent/pm"), "CEO or PM required")
            waiting = [job["id"] for job in jobs.values() if job["state"] == "needs-clarification"
                       and "defined" not in clarifications.get(job.get("assignment", {}).get("sha256"), {})]
            status.update(hold=state.get("hold"), decisions=list(state.get("decisions", {}).values()),
                          pendingClarifications=waiting,
                          jobs=[{k: j[k] for k in ("id", "item", "to", "state", "attempts", "reason", "generation")
                                 if k in j} for j in jobs.values()])
        return status
    if command == "rebind":
        role("ceo")
        require(state["state"] == "stopped" and "hold" not in state and not active,
                "stop and reconcile active work before replacing a grant")
        raw = (home / "next-grant.json").read_bytes()
        require(digest(raw) == p["sha256"], "unapproved successor grant")
        successor = json.loads(raw)
        validate_planning(successor)
        require(all(grant[k] == successor[k] for k in ("suiteId", "root", "launch"))
                and successor["operators"]["agent/ceo"], "different launch or missing CEO")
        state["grant"] = digest(encode(successor))
        return {"approved": p["sha256"]}
    if command == "clarifications":
        require(not p, "clarifications takes no input")
        return [item for item in clarifications.values() if actor in ("agent/pm", item["owner"])]
    if command == "resolve-clarification":
        require(set(p) == {"id", "assignment", "answer"} and assignments.matches(assignments.DIGEST, p["assignment"])
                and assignments.nonempty(p["answer"]), "provide the original assignment and owner decision")
        item = clarifications.get(p["assignment"])
        require(item and item["id"] == p["id"] and actor == item["owner"], "requires the assignment owner")
        require(item.setdefault("answer", p["answer"]) == p["answer"], "clarification decision changed")
        if "receipt" not in item:
            item["receipt"] = "clarification/" + digest(encode(item)) + "@1"
        return {"receipt": item["receipt"]}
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
                for job in active:
                    job.update(state="blocked", reason="oversight interrupted, reconcile and reassign")
        return {"expired": [j["id"] for j in expired], "alerts": alerts}
    if command == "hold":
        role("auditor")
        if state["state"] != "stopped":
            state["state"] = "paused"
        state["hold"] = p["reason"]
        for job in active:
            job.update(state="blocked", reason="audit hold interrupted execution, reconcile and reassign")
        return {"state": state["state"]}
    if command == "release":
        role("auditor")
        state.pop("hold", None)
        return {"state": state["state"]}
    plans = grant.get("planning", {})
    gate = "planned"

    def live_claim(job, lease, *, worker=None):
        require(job.get("lease") == lease and isinstance(lease, str) and job["state"] == "running"
                and job["generation"] == state["generation"] and job["until"] > time.time()
                and (worker is None or job["executor"] == worker), "inactive lease")

    def pending_clarifications(item_id):
        return [item for item in clarifications.values() if item["item"] == item_id and "defined" not in item]

    def confirmed_work(job, lease, *stages):
        live_claim(job, lease, worker=job["to"])
        confirmation = job.get("confirmation", {})
        require(job.get("mode") == "manual" and confirmation, "worker confirmation required")
        assignment = assignments.current(home, suite, grant, job, *stages)
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], job["to"], operators)
        require(confirmation.get("outcome") == scope["outcome"]
                and confirmation.get("preserve") == sorted(scope["preserve"]), "worker intent confirmation required")
        require(not pending_clarifications(assignment["item"]), "resolve the owner's clarification first")
        return assignment

    def block_execution(job, reason):
        job.update(state="blocked", reason=reason)

    if command == "delivery":
        role("scribe")
        from delivery import execute as deliver
        action = p["command"]
        def journal():
            return deliver(home, suite, grant, action, {k: v for k, v in p.items() if k != "command"})
        if action in ("read", "history", "next", "publication-revision"):
            return journal()
        reconciled = None
        if action in ("confirm-at", "assess", "publish-contract"):
            gate = "ready"
        if action == "advance":
            from qualify import read
            request = read(home / "request.json")
            control = read(home / "control.json")
            require(control["RequestHash"] == digest((home / "request.json").read_bytes())
                    and control["Suite"] == grant["suiteId"] and control["Launch"] == grant["launch"],
                    "mismatched delivery request")
            if request["Target"] == "Blocked":
                response = journal()
                for job in active:
                    if job.get("item", job["id"]) == request["Item"]:
                        block_execution(job, "work item suspended, reconcile and reassign")
                return response
            pending = pending_clarifications(request["Item"])
            if pending:
                require(request["Target"] == "Defined" and len(pending) == 1
                        and request["Expected"] > pending[0]["revision"]
                        and request["Actor"] == control["Manager"] == "agent/pm"
                        and pending[0].get("receipt")
                        and control["Receipts"].get("resolution") == pending[0]["receipt"],
                        "record the assignment owner's clarification before proceeding")
                reconciled = pending[0]
            if request["Kind"] == "planning":
                require(request["Item"] in plans and plans[request["Item"]]["to"] == control["Worker"]
                        and plans[request["Item"]]["kind"] == control.get("PlanningPurpose"),
                        "unregistered planning transition")
                gate = ("ready" if request["Target"] in ("Requested", "Defined")
                        else planning_gate(plans[request["Item"]]))
            elif request["Target"] in ("Requested", "Defined"):
                gate = "ready"
            if request["Target"] == "Assigned":
                require(control["Manager"] == "agent/pm" and control["Worker"] in agents
                        and assignments.valid_address(control["Worker"]), "invalid registered assignment")
                assignments.validate_scope(control.get("Assignment"), control["Receipts"].get("plan"),
                                           control["Worker"], operators)
            if request["Target"] == "In Progress":
                matching = [job for job in active if job.get("item") == request["Item"]]
                require(len(matching) == 1, "work requires a live confirmed assignment")
                job = matching[0]
                assignment = confirmed_work(job, job["lease"], "Assigned", "In Progress")
                require(request["Expected"] == assignment["revision"] and
                        request["Actor"] == control["Worker"] == assignment["worker"] and
                        control["Execution"] == assignment["execution"] and
                        control["Generation"] == assignment["generation"] and
                        control["Receipts"].get("plan") == assignment["plan"] and
                        control["Receipts"].get("confirmation") == job["confirmation"]["receipt"],
                        "start differs from confirmed assignment")
            for name in ("scope.json", "delivery.json"):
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
    from qualify import OntologyPrerequisitePending, verify

    def observed_gate(required):
        current = {key: state["proposals"][key] for key in state.get("publications", {}).values()}
        return verify(home, suite, grant, required, current)

    def assignment_gate(item_id):
        return planning_gate(plans[item_id]) if item_id in plans else "planned"

    if command == "readiness":
        require(actor in ("agent/ceo", "agent/pm", "agent/auditor") and not p,
                "Readiness inspection requires CEO, PM or auditor and no input")
    if command in (*transitions, "discover", "receive", "run", "readiness"):
        gate = "ready"
    if command == "send":
        role("pm")
        require(p.keys() <= {"id", "item", "to", "message", "priority"}
                and isinstance(p.get("id"), str) and p["id"].strip(), "invalid dispatch fields")
        item_id = p.get("item", p["id"])
        require(isinstance(item_id, str) and item_id.strip(), "invalid work item")
        p = {**p, "item": item_id}
        if item_id in plans:
            item = plans[item_id]
            p = {"to": item["to"], "message": item["message"], **p}
            require(all(p[k] == item[k] for k in ("to", "message")), "planning assignment mismatch")
            gate = planning_gate(item)
        require({"to", "message"} <= p.keys(), "recipient and message required")
    if command in ("retry", "ack", "fail", "confirm-assignment"):
        job = jobs[p["id"]]
        gate = assignment_gate(job.get("item", job["id"]))
        require(job.get("gate", "planned") == gate, "superseded assignment")
    if command in ("propose", "publish"):
        path = p["path"] if command == "propose" else state["proposals"][p["id"]]["path"]
        owner = grant["documents"][path]
        if owner == "agent/po" and path.startswith("docs/business/"):
            gate = "ready"
        elif path in grant.get("planningDocuments", []):
            design = path.startswith("docs/design/") or any(
                re.fullmatch(PLANNERS[kind], owner) for kind in DESIGN_PURPOSES)
            gate = "design" if design else "ready"
    evidence = observed_gate(gate)
    require(evidence, "missing qualification")
    now = time.time()
    require(now < grant.get("expires", float("inf")), "grant expired")
    if command == "readiness":
        return dict(scope="development", gate=gate, decisionSha256=evidence,
                    state=state["state"], generation=state["generation"])
    if command in transitions:
        if command != "resume":
            state["generation"] += 1
            for job in active:
                job.update(state="blocked", reason="previous activation, reconcile effects")
        state.pop("beats", None)
        state["state"] = "running"
        return {"state": "running", "generation": state["generation"]}
    require(state["state"] == "running", "host is not running")
    if command == "delivery":
        response = journal()
        if reconciled is not None:
            entry = response["result"]
            require(json.loads(entry["Content"])["Control"]["Receipts"].get("resolution") == reconciled["receipt"],
                    "journal did not record the owner's clarification")
            reconciled["defined"] = entry["Revision"]
        return response
    if command == "discover":
        role("po")
        return {"intake": state["intake"], "suiteId": grant["suiteId"]}
    if command == "confirm-assignment":
        job = jobs[p["id"]]
        live_claim(job, p["lease"], worker=actor)
        require(job["mode"] == "manual" and actor == job["to"] and job["evidence"] == evidence,
                "the assigned worker must confirm")
        assignment = assignments.current(home, suite, grant, job, "Assigned")
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], actor, operators)
        require(not pending_clarifications(assignment["item"]), "resolve the owner's clarification first")
        require(p.get("assignment") == assignment["sha256"] and assignments.nonempty(p.get("understanding"))
                and p.get("outcome") == scope["outcome"], "confirm the exact assignment and understood outcome")
        preserve = p.get("preserve")
        require(isinstance(preserve, list) and all(isinstance(key, str) for key in preserve)
                and sorted(preserve) == sorted(scope["preserve"]), "confirm every approved preservation criterion")
        confirmation = dict(assignment=p["assignment"], understanding=p["understanding"],
                            outcome=scope["outcome"], preserve=sorted(scope["preserve"]))
        receipt = "confirmation/" + digest(encode(dict(confirmation, lease=job["lease"]))) + "@1"
        confirmation["receipt"] = receipt
        require(job.setdefault("confirmation", confirmation) == confirmation, "confirmation changed")
        return {"id": job["id"], "receipt": receipt}

    def document_work(job, path, expected):
        assignment = confirmed_work(job, job["lease"], "In Progress")
        operation = "create" if expected is None else "update"
        require(operation in assignment["scope"]["markdown"].get(path, []), "document outside assignment scope")
        require(observed_gate(job["gate"]) == job["evidence"], "assignment evidence changed")

    if command == "propose":
        require(grant["documents"][p["path"]] == actor and actor != "agent/scribe" and p["content"] and "expected" in p,
                "owner and expected revision required")
        job = jobs.get(p.get("job"))
        require(job and job["to"] == actor and job.get("lease") and job["lease"] == p.get("lease"), "active document assignment required")
        document_work(job, p["path"], p["expected"])
        proposal = {"owner": actor, "path": p["path"], "content": p["content"],
                    "expected": p["expected"], "evidence": evidence, "job": job["id"],
                    "leaseSha256": digest(job["lease"])}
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
            job = jobs.get(proposal.get("job"))
            require(job and job["to"] == proposal["owner"]
                    and digest(job.get("lease", "")) == proposal.get("leaseSha256"), "stale document assignment")
            document_work(job, proposal["path"], proposal["expected"])
            proposal["published"] = publish(suite, proposal)
            state.setdefault("publications", {})[proposal["path"]] = p["id"]
        return {"sha256": proposal["published"]}
    if command == "send":
        require(assignments.valid_address(p["to"]) and p["to"] in agents
                and isinstance(p["message"], str) and p["message"].strip()
                and type(p.get("priority", 0)) is int, "invalid assignment")
        request_hash = digest(encode(p))
        if p["id"] in jobs:
            prior = jobs[p["id"]]
            require(prior["request"] == request_hash and prior["evidence"] == evidence and prior["gate"] == gate,
                    "message ID reused or superseded")
            return {"id": prior["id"], "state": prior["state"]}
        if pending_clarifications(p["item"]):
            raise assignments.AssignmentPending("resolve the owner's clarification first")
        assignment = assignments.resolve(home, suite, grant, p["item"])
        binding = assignments.bind(assignment, worker=p["to"], message=p["message"],
                                   purpose=plans.get(p["item"], {}).get("kind"), operators=operators)
        require(not any(job.get("assignment") == binding for job in jobs.values()),
                "assignment already has a mailbox request")
        jobs[p["id"]] = dict(id=p["id"], item=p["item"], to=p["to"], message=p["message"],
                             priority=p.get("priority", 0), created=time.time_ns(), attempts=0, state="queued",
                             request=request_hash, gate=gate, evidence=evidence, assignment=binding)
        return {"id": p["id"], "state": "queued"}
    if command == "retry":
        role("pm")
        job = jobs[p["id"]]
        require(job["state"] in ("blocked", "needs-clarification") and job.get("assignment"),
                "reconciliation required")
        require(job["attempts"] <= min(grant.get("retries", 3), 3), "recovery exhausted")
        require(not pending_clarifications(job["item"]), "resolve the owner's clarification first")
        assignment = assignments.resolve(home, suite, grant, job["item"])
        binding = assignments.bind(assignment, worker=job["to"], message=job["message"],
                                   purpose=plans.get(job["item"], {}).get("kind"), operators=operators)
        require(binding["execution"] != job["assignment"]["execution"] and
                binding["revision"] > job["assignment"]["revision"], "reconcile and reassign in the journal")
        require(not any(other is not job and other.get("assignment") == binding for other in jobs.values()),
                "assignment already has a mailbox request")
        for key in ("reason", "lease", "confirmation", "result"):
            job.pop(key, None)
        job.update(state="queued", assignment=binding, evidence=evidence)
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
            required = assignment_gate(job.get("item", job["id"]))
            if job["evidence"] != evidence or job.get("gate", "planned") != required:
                job.update(state="blocked", reason="superseded assignment, issue a new ID")
                continue
            if address in busy:
                continue
            provider = agents[address]
            if command == "run" and not provider:
                continue
            if required != "ready":
                try:
                    require(observed_gate(required) == evidence, "assignment decision changed")
                except OntologyPrerequisitePending:
                    job.update(state="blocked", reason="ontology prerequisite changed, issue a new ID")
                    continue
                now = time.time()
                require(now < grant.get("expires", float("inf")), "grant expired")
            try:
                assignment = assignments.current(home, suite, grant, job, "Assigned")
            except assignments.AssignmentPending:
                block_execution(job, "journal assignment unavailable, reconcile and reassign")
                continue
            if pending_clarifications(assignment["item"]):
                block_execution(job, "owner clarification pending")
                continue
            try:
                assignments.validate_scope(assignment["scope"], assignment["plan"], address, operators)
            except ValueError:
                block_execution(job, "approved assignment scope unavailable, reconcile and reassign")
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
                       executor=actor, generation=state["generation"],
                       mode="provider" if command == "run" else "manual")
            return {**{k: job[k] for k in ("id", "to", "message", "lease", "until")}, "assignment": assignment}
        return None
    require(command in ("ack", "fail"), "unknown command")
    job = jobs[p["id"]]
    live_claim(job, p["lease"], worker=actor)
    require(job["evidence"] == evidence, "assignment evidence changed")
    assignment = assignments.current(home, suite, grant, job, "Assigned", "In Progress", "Ready for Review")
    disposition = "blocked" if command == "fail" else p.get("disposition", "responded")
    require(disposition in ("responded", "needs-clarification", "submitted", "blocked")
            and (job["mode"] == "manual" or disposition in ("responded", "blocked")), "invalid worker disposition")
    if disposition == "submitted":
        confirmed_work(job, p["lease"], "In Progress", "Ready for Review")
    if disposition == "needs-clarification":
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], actor, operators)
        require(assignments.nonempty(p.get("result")), "clarification question required")
        item = dict(id=job["id"], item=assignment["item"], assignment=assignment["sha256"],
                    revision=assignment["revision"], owner=scope["owner"], question=p["result"])
        require(not pending_clarifications(item["item"]), "a clarification is already pending")
        state.setdefault("clarifications", {})[item["assignment"]] = item
        job["reason"] = "worker requested clarification"
    elif disposition == "blocked":
        job["reason"] = "worker requested reconciliation"
    job.update(state=disposition, result=p["result"])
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
