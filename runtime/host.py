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

import addressing
import assignments
import recovery
import document_owners


def require(test, reason):
    if not test:
        raise ValueError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def latest_context(state, address):
    entries = state.get("agentContexts", {}).get(address, [])
    previous = ""
    for revision, entry in enumerate(entries, 1):
        record = {key: value for key, value in entry.items() if key != "sha256"}
        require(record["address"] == address and record["revision"] == revision
                and record["previous"] == previous and digest(encode(record)) == entry["sha256"],
                "agent context integrity failure")
        previous = entry["sha256"]
    return entries[-1] if entries else None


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
    if "systemDesign" in grant:
        path = grant["systemDesign"]
        require(isinstance(path, str) and path.startswith("docs/design/") and path in grant.get("planningDocuments", [])
                and grant["documents"][path] == "agent/sa", "register the SA-owned System Design planning path")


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
    document_owners.validate(grant)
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


def activate_writer(home, suite, grant, generation):
    if not (home / "delivery.db").exists():
        return
    from delivery import execute as deliver
    current = deliver(home, suite, grant, "generation", {})["result"]
    require(type(current) is int and 0 <= current <= generation,
            "reconcile the durable delivery generation before activation")
    # Earlier hosts could lead their journal fence. Resume at the observed fence after a partial activation.
    while current < generation:
        advanced = deliver(home, suite, grant, "activate", {}, expected_generation=current)["result"]
        require(type(advanced) is int and advanced == current + 1, "delivery writer generation did not advance once")
        current = advanced


def heartbeat_escalation(state, actor, missing):
    incidents = [recovery.open_outage(state, target)[0] for target in missing]
    escalation = "heartbeat/" + digest(encode(incidents))
    decisions = state.setdefault("decisions", {})
    if escalation in decisions:
        return False
    decisions[escalation] = dict(id=escalation, actor=actor, incidents=incidents,
                                question="Missing heartbeat from " + ", ".join(missing) + ". Review the supervisor hold.")
    return True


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
        addressing.routes(grant)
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
        running = state["state"] == "running"
        if running or command in ("pulse", "start", "restart", "resume", "tick"):
            db.execute("CREATE TABLE IF NOT EXISTS heartbeats(actor TEXT PRIMARY KEY, stamp REAL)")
        pulses = dict(db.execute("SELECT actor,stamp FROM heartbeats")) if running or command == "tick" else {}
        if command == "tick":
            payload = pulses
        require(read(home / "grant.json") == grant, "host grant changed")
        failure = None
        try:
            if command == "pulse":
                require(actor in ("agent/pm", "agent/auditor") and running
                        and time.time() < grant.get("expires", float("inf")), "inactive service")
                active = [job for job in state["jobs"].values() if job["state"] == "running"]
                recovery.require_coverage(state, active, pulses, grant)
                db.execute("INSERT OR REPLACE INTO heartbeats VALUES(?,?)", (actor, time.monotonic()))
                return {"actor": actor}
            result = apply(command, home, suite, grant, actor, payload, state, pulses)
        except addressing.RoutingError as error:
            if command != "send":
                raise
            failure = error
            notice = dict(actor=actor, owner=actor, action=command, id=payload["id"], request=payload,
                          reason=str(error), requestSha256=digest(encode(payload)))
            state.setdefault("notices", {}).setdefault(digest(encode(notice)), notice)
        except (ValueError, OSError, KeyError, TypeError) as error:
            if command not in ("prepare-write", "apply-write", "prepare-publish", "apply-publish"):
                if not isinstance(error, recovery.CoverageExpired):
                    raise
            else:
                proposal = state["proposals"].get(str(payload.get("id")), {})
                request_id = proposal.get("job", payload.get("assignment"))
                job = state["jobs"].get(str(request_id), {})
                owner = proposal.get("owner") or state.get("constructionApprovals", {}).get(job.get("planSha256"), {}).get("actor")
                report = dict(actor=actor, owner=owner, action=command, id=payload.get("id"),
                              assignment=request_id, path=proposal.get("path", payload.get("path")),
                              reason=str(error), requestSha256=digest(encode(payload)))
                state.setdefault("notices", {}).setdefault(digest(encode(report)), report)
                if job.get("state") == "running" and job.get("executor") == actor and job.get("lease") == payload.get("lease"):
                    job.update(state="blocked", reason="denied write, reconcile effects")
            failure = error
        if failure is None and command in ("start", "restart", "resume"):
            db.executemany("INSERT OR REPLACE INTO heartbeats VALUES(?,?)",
                           [(service, time.monotonic()) for service in ("agent/pm", "agent/auditor")])
        if failure is None and command in ("status", "overview", "audit", "read", "readiness", "clarifications",
                                           "notices", "verification-task", "ontology-changes", "read-ifx-capability",
                                           "recovery-incidents", "requirements-status", "agent-notification"):
            return result
        snapshot = encode(state)
        if not item or snapshot != item[0]:
            db.execute("INSERT OR REPLACE INTO runtime VALUES(1,?)", (snapshot,))
        if command in ("tick", "pulse") and item[0] != snapshot:
            verify_chain(db)
        if not item or snapshot != item[0] or command == "delivery":
            record(db, actor, command, {"snapshot": digest(snapshot), "request": digest(encode(payload)),
                                       "id": payload.get("id"), "generation": state["generation"]})
    if failure is not None:
        raise failure
    return result


def apply(command, home, suite, grant, actor, p, state, pulses=None, *, intake=None):
    import ontology_changes

    def role(name):
        require(actor == "agent/" + name, "requires " + name)

    jobs = state["jobs"]
    clarifications = state.get("clarifications", {})
    registry = state.get("documentOwnership", {})
    agents = grant.get("agents", {})
    operators = grant["operators"]
    now = time.time()
    active = [j for j in jobs.values() if j["state"] == "running"]

    def check_coverage():
        recovery.require_coverage(state, active, pulses if pulses is not None else {}, grant)

    def preserve_coverage_hold():
        try:
            check_coverage()
        except recovery.CoverageExpired:
            pass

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
        require(not p, "notices takes no input")
        return [notice for notice in state.get("notices", {}).values()
                if actor in ("agent/pm", "agent/auditor", notice["owner"])]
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
                                 if k in j} | {"providerReady": not (j.get("construction") or j.get("verification"))}
                                for j in jobs.values()])
        return status
    if command == "document-owner":
        require(actor in ("agent/pm", "agent/scribe", "agent/auditor") and set(p) == {"path"}
                and isinstance(p["path"], str), "requires a protected registry lookup")
        return document_owners.lookup(grant, registry, p["path"])
    if command in ("rebind", "confirm-rebind"):
        role("ceo" if command == "rebind" else "scribe")
        recent = state.get("documentTransfer", {})
        if command == "confirm-rebind" and recent.get("grant") == state["grant"] and recent.get("approved") == p["sha256"]:
            return {key: recent[key] for key in ("approved", "receipt")}
        require(state["state"] == "stopped" and "hold" not in state and not active,
                "stop and reconcile active work before replacing a grant")
        raw = (home / "next-grant.json").read_bytes()
        require(digest(raw) == p["sha256"], "unapproved successor grant")
        from qualify import checker
        successor = json.loads(raw, object_pairs_hook=checker["unique_object"])
        validate_planning(successor)
        document_owners.validate(successor)
        require(all(grant.get(k) == successor.get(k) for k in ("suiteId", "root", "launch", "authorityHome"))
                and successor["operators"]["agent/ceo"], "different launch, authority registry or missing CEO")
        from construction import principal
        replaced = {a for a in agents if a not in successor["agents"] or
                    agents[a] != successor["agents"][a] or
                    grant["operators"][a] != successor["operators"].get(a)}
        require(not any(job["to"] in replaced and job["state"] not in ("completed", "submitted", "responded") for job in jobs.values()),
                "resolve outstanding obligations before changing an address")
        retired = addressing.rebind(grant, successor, state.get("retired", []))
        require(all(principal(grant, a) == principal(successor, a)
                    for a in grant["operators"].keys() & successor["operators"].keys()), "principal identity changed")
        changed_documents = document_owners.changes(grant, successor, registry)
        approval = {"from": state["grant"], "sha256": p["sha256"]}
        response = {"approved": p["sha256"]}
        if changed_documents and command == "rebind":
            state["pendingDocumentTransfer"] = approval
            return dict(response, requiresScribe=True)
        if command == "confirm-rebind":
            require(changed_documents and state.get("pendingDocumentTransfer") == approval,
                    "requires the CEO approval of this exact successor grant")
            previous = [document_owners.lookup(grant, registry, path) for path in changed_documents]
            response["receipt"] = "ownership-transfer/" + digest(encode([approval, previous])) + "@1"
            document_owners.reconcile(suite, state, changed_documents, response["receipt"])
            document_owners.transfer(grant, successor, registry, changed_documents, response["receipt"])
            state["documentOwnership"] = registry
        state["retired"] = retired
        state["grant"] = digest(encode(successor))
        state.pop("pendingDocumentTransfer", None)
        if command == "confirm-rebind":
            state["documentTransfer"] = dict(response, grant=state["grant"])
        return response
    if command == "ontology-changes":
        require(not p and actor in ("agent/sa", "agent/pm", "agent/po", "agent/scribe", "agent/auditor"),
                "requires ontology handoff authority and no input")
        return list(state.get("ontologyChanges", {}).values())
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
    if command == "agent-notification":
        from scribe_notifications import read_notification
        return read_notification(state, actor, p)
    if command == "recovery-incidents":
        require(not p, "recovery-incidents takes no input")
        return dict(workers=[v for v in state.get("workerRecovery", {}).values()
                             if actor in ("agent/pm", "agent/ceo", v["owner"])],
                    oversight=list(state.get("supervisorRecovery", {}).values())
                    if actor in ("agent/supervisor", "agent/auditor", "agent/ceo") else [])
    if command == "audit-progress":
        role("auditor")
        require(not p, "audit-progress takes no input")
        return recovery.audit_progress(state, now)
    if command == "recovery-scan":
        role("pm")
        require(not p, "recovery-scan takes no input")
        return recovery.scan(state, now, grant, check_operations=True)
    if command == "activation-failed":
        role("pm")
        return recovery.wake_failed(state, p, now, grant)
    if command in ("supervisor-recovery-start", "supervisor-recovery-failed"):
        role("supervisor")
        return recovery.supervisor_attempt(state, command, p, now)
    if command == "tick":
        role("supervisor")
        pulses = p if pulses is None else pulses
        scheduled = recovery.scan(state, now, grant)
        missing, overdue, alerts = [], [], []
        if state["state"] == "running" and "governance" in grant:
            policy = recovery.policy(grant)
            missing = recovery.missed_heartbeats(pulses, policy)
            observations = state.get("pmProgressAlarms", {})
            overdue = [v for v in recovery.missed_checks(state, now) if observations.get(v["id"]) == v]
            alerts = [target for target in ("agent/pm", "agent/auditor")
                      if target in missing or (target == "agent/pm" and overdue)]
            if alerts:
                hold = {"missing": missing}
                if overdue:
                    hold["overduePm"] = [item["id"] for item in overdue]
                recovery.suspend_oversight(state, alerts, hold, policy, active)
                if missing:
                    heartbeat_escalation(state, actor, missing)
        elif state["state"] in ("paused", "stopped"):
            target = "agent/auditor"
            _, incident = recovery.open_outage(state, target)
            if incident and incident.get("coverageExpired") and heartbeat_escalation(state, actor, [target]):
                alerts = missing = [target]
        return dict(alerts=alerts, missedHeartbeats=missing,
                    overduePm=[item["id"] for item in overdue], **scheduled)
    if command == "hold":
        role("auditor")
        preserve_coverage_hold()
        if state["state"] != "stopped":
            state["state"] = "paused"
        state["hold"] = p["reason"]
        for job in active:
            job.update(state="blocked", reason="audit hold interrupted execution, reconcile and reassign")
        return {"state": state["state"]}
    if command == "release":
        role("auditor")
        recovery.reconcile_outage(state, p)
        state.pop("hold", None)
        return {"state": state["state"]}
    if command == "requirements-status":
        from reboot import requirements
        require(actor in ("agent/ceo", "agent/pm") and not p, "CEO or PM requirements inspection requires no input")
        return dict(requirementsSha256=requirements(suite), approvedSha256=state.get("requirementsSha256"),
                    rebootPlan=state.get("rebootPlan"))
    plans = grant.get("planning", {})
    gate = "planned"

    def construction_plan(assignment, decision, *, baseline=False):
        from construction import authorize_assignment
        ontology_changes.check_inputs(suite, grant, state, assignment)
        ontology_changes.check_dependencies(home, suite, grant, state, assignment.get("dependencies", {}))
        plan = authorize_assignment(home, suite, grant, state, assignment, decision, baseline=baseline)
        if plan is not None:
            from reuse_rollout import check_assignment
            check_assignment(home, suite, grant, state, assignment)
        return plan

    def current_document_owners(scope):
        document_owners.require_scope(grant, registry, scope)

    def live_claim(job, lease, *, worker=None):
        require(job.get("lease") == lease and isinstance(lease, str) and job["state"] == "running"
                and job["generation"] == state["generation"] and not recovery.expired(job, time.time())
                and (worker is None or job["executor"] == worker)
                and ("activationId" not in job or state.get("activations", {}).get(job["to"]) == job["activationId"]),
                "inactive lease")

    def pending_clarifications(item_id):
        return [item for item in clarifications.values() if item["item"] == item_id and "defined" not in item]

    def confirmed_work(job, lease, *stages):
        live_claim(job, lease, worker=job["to"])
        confirmation = job.get("confirmation", {})
        require(job.get("mode") == "manual" and confirmation, "worker confirmation required")
        assignment = assignments.current(home, suite, grant, job, *stages)
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], job["to"], operators)
        current_document_owners(scope)
        require(confirmation.get("outcome") == scope["outcome"]
                and confirmation.get("preserve") == sorted(scope["preserve"]), "worker intent confirmation required")
        require(not pending_clarifications(assignment["item"]), "resolve the owner's clarification first")
        construction_plan(assignment, job["evidence"], baseline=assignment["state"] == "Assigned")
        return assignment

    def block_execution(job, reason):
        job.update(state="blocked", reason=reason)

    if command == "delivery":
        role("scribe")
        from delivery import execute as deliver
        action = p["command"]
        import scribe_intake
        if action in scribe_intake.COMMANDS:
            return scribe_intake.handle(home, suite, grant, state, p, lambda directory: apply(
                "delivery", home, suite, grant, actor, {"command": "advance"}, state, pulses, intake=directory))

        def journal():
            encoder = None
            if action == "advance" and "notifications" in grant:
                from lingua_notifications import prepare_encoder
                encoder = prepare_encoder(grant["notifications"])
            inputs = {k: v for k, v in p.items() if k != "command"}
            if intake is not None:
                response = deliver(home, suite, grant, action, inputs, intake=intake)
            else:
                response = deliver(home, suite, grant, action, inputs)
            if action == "advance":
                from scribe_notifications import record_notification
                record_notification(state, response["result"], encoder)
            return response
        if action in ("read", "history", "next", "publication-revision", "generation", "recover-transition"):
            return journal()
        reconciled = None
        if action in ("confirm-at", "assess", "publish-contract"):
            gate = "ready"
        if action == "advance":
            from qualify import read
            journal_inputs = intake if intake is not None else home
            request = read(journal_inputs / "request.json")
            control = read(journal_inputs / "control.json")
            if intake is None:
                require(request.get("RequestId") not in state.get("scribeIntake", {}),
                        "apply the retained staged transition")
            require(control["RequestHash"] == digest((journal_inputs / "request.json").read_bytes())
                    and control["Suite"] == grant["suiteId"] and control["Launch"] == grant["launch"],
                    "mismatched delivery request")
            if request["Target"] == "Blocked":
                from construction import reconcile
                for job in jobs.values():
                    if job.get("item") == request["Item"]:
                        reconcile(suite, state, job["id"])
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
            if request["Target"] not in ("Requested", "Defined"):
                ontology_changes.check_execution(state, request)
                ontology_changes.check_dependencies(home, suite, grant, state, request.get("Dependencies", {}))
            if request["Target"] == "Assigned":
                require(control["Manager"] == "agent/pm" and control["Worker"] in agents
                        and assignments.valid_address(control["Worker"]), "invalid registered assignment")
                assignments.validate_scope(control.get("Assignment"), control["Receipts"].get("plan"),
                                           control["Worker"], operators)
                current_document_owners(control["Assignment"])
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
            if request["Target"] == "Ready for Review" and request["Kind"] != "planning":
                matching = [job for job in active if job.get("item") == request["Item"]
                            and job.get("assignment", {}).get("execution") == request["Execution"]]
                require(len(matching) == 1, "review requires a live confirmed assignment")
                job = matching[0]
                assignment = confirmed_work(job, job["lease"], "In Progress", "Ready for Review")
                require(request["Actor"] == control["Worker"] == assignment["worker"]
                        and control["Generation"] == assignment["generation"],
                        "review differs from confirmed assignment")
            if (registry or grant.get("documentOwnerLeases")) and request["Target"] in ("Ready for Review", "Accepted", "Completed"):
                history = deliver(home, suite, grant, "history", {"address": "work/" + request["Item"]})["result"]
                if history:
                    revision = json.loads(history[-1]["Content"]).get("AssignedRevision")
                    if revision is not None:
                        scope = json.loads(history[revision - 1]["Content"])["Control"].get("Assignment")
                        if scope is not None:
                            current_document_owners(scope)
            for name in ("scope.json", "delivery.json"):
                if name == "delivery.json" and request["Kind"] == "integration" and request["Target"] in ("Accepted", "Completed"):
                    from files import target
                    final = target(journal_inputs, "evidence/delivery.json")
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
            preserve_coverage_hold()
            state["state"] = target
            return {"state": target}
    require("hold" not in state, "audit hold")
    check_coverage()
    from qualify import OntologyPrerequisitePending, verify

    def observed_gate(required, continuation=None):
        current = {key: state["proposals"][key] for key in state.get("publications", {}).values()}
        options = {"continuation": continuation} if continuation is not None else {}
        observed = verify(home, suite, grant, required, current, **options)
        if required == "planned" and "systemDesign" in grant:
            from design_review import require_approved
            require_approved(home, suite, grant, state)
        return observed

    def assignment_gate(item_id):
        return planning_gate(plans[item_id]) if item_id in plans else "planned"

    if command == "readiness":
        require(actor in ("agent/ceo", "agent/pm", "agent/auditor") and not p,
                "Readiness inspection requires CEO, PM or auditor and no input")
    if command in (*transitions, "discover", "receive", "run", "readiness", "set-design-mandate", "plan-reboot"):
        gate = "ready"
    if command in ontology_changes.COMMANDS:
        gate = "ready"
    if command in ("submit-system-design", "review-system-design"):
        gate = "design"
    if command == "plan-reboot":
        role("ceo")
    if command == "send":
        role("pm")
        require(p.keys() <= {"id", "item", "to", "message", "priority", "verification"}
                and isinstance(p.get("id"), str) and p["id"].strip(), "invalid dispatch fields")
        item_id = p.get("item", p["id"])
        require(isinstance(item_id, str) and item_id.strip(), "invalid work item")
        p = {**p, "item": item_id}
        if "to" in p:
            p["to"] = addressing.recipient(grant, state.get("retired", []), p["to"])
        if item_id in plans:
            item = plans[item_id]
            p = {"to": item["to"], "message": item["message"], **p}
            require(all(p[k] == item[k] for k in ("to", "message")) and "verification" not in p, "planning assignment mismatch")
            gate = planning_gate(item)
        require({"to", "message"} <= p.keys(), "recipient and message required")
    if command in ("retry", "ack", "fail", "confirm-assignment", "register-operation",
                   "observe-operation", "review-operation", "worker-heartbeat"):
        job = jobs[p["id"]]
        gate = assignment_gate(job.get("item", job["id"]))
        require(job.get("gate", "planned") == gate, "superseded assignment")
    if command in ("propose", "prepare-publish", "apply-publish"):
        path = p["path"] if command == "propose" else state["proposals"][p["id"]]["path"]
        owner = grant["documents"][path]
        if owner == "agent/po" and path.startswith("docs/business/"):
            gate = "ready"
        elif path in grant.get("planningDocuments", []):
            design = path.startswith("docs/design/") or any(
                re.fullmatch(PLANNERS[kind], owner) for kind in DESIGN_PURPOSES)
            gate = "design" if design else "ready"
    def live_ontology_continuation():
        job = jobs[p["assignment"]]
        require(actor == job["to"] and job.get("construction") and job["gate"] == "planned",
                "continuation requires the assigned construction worker")
        assignment = confirmed_work(job, p["lease"], "In Progress")
        return assignment, state, job["evidence"]

    continuation = (live_ontology_continuation if grant.get("outcomeWork") and
                    command in ("prepare-write", "apply-write") else None)
    # Host lifecycle control can run before development qualification.
    # Governed actions still check the current qualification decision.
    evidence = None
    if command not in transitions:
        evidence = observed_gate(gate, continuation)
        require(evidence, "missing qualification")
    check_coverage()
    now = time.time()
    require(now < grant.get("expires", float("inf")), "grant expired")
    if command == "readiness":
        return dict(scope="development", gate=gate, decisionSha256=evidence,
                    state=state["state"], generation=state["generation"])
    if command == "plan-reboot":
        from reboot import plan
        return plan(suite, grant, state, p)
    if command in transitions:
        from reboot import handback
        requirements, changed = handback(suite, state, p)
        pending_reboot = state.get("rebootPlan")
        if command != "resume" or pending_reboot or changed:
            generation = state["generation"] + 1
            activate_writer(home, suite, grant, generation)
            state["generation"] = generation
            for job in active:
                job.update(state="blocked", reason="previous activation, reconcile effects")
        if changed:
            for job in jobs.values():
                if job["state"] == "queued":
                    job.update(state="blocked", reason="requirements changed, reconcile assignment")
        if pending_reboot:
            state.setdefault("rebootHandbacks", {})[pending_reboot] = dict(
                generation=state["generation"], requirementsSha256=requirements, command=command)
            del state["rebootPlan"]
        state["requirementsSha256"] = requirements
        state.pop("beats", None)
        state["state"] = "running"
        return {"state": "running", "generation": state["generation"]}
    require(state["state"] == "running", "host is not running")
    if command == "delivery":
        if action == "promote-release":
            from migrations import check_release
            check_release(home, suite, grant, state, evidence)
        if action == "advance" and request["Target"] == "Assigned":
            assignment = dict(item=request["Item"], worker=control["Worker"], kind=request["Kind"],
                              plan=control["Receipts"]["plan"], scope=control["Assignment"],
                              dependencies=request.get("Dependencies", {}))
            construction_plan(assignment, evidence, baseline=True)
            if grant.get("outcomeWork"):
                import product_priority
                product_priority.assign(home, suite, grant, state, request, control, evidence)
        if action == "advance" and request["Target"] in ("Accepted", "Completed"):
            from construction import KINDS
            if request["Kind"] in KINDS:
                require(any(j.get("item") == request["Item"] and j.get("construction") and j["state"] == "submitted"
                            and j.get("assignment", {}).get("execution") == request["Execution"] for j in jobs.values()),
                        "current source assignment must be submitted")
                import provenance
                from reuse_rollout import check_migration_completion
                check_migration_completion(home, suite, grant, state, request["Item"])
                manifest = {"manifest": intake / "evidence/change-set.lsi.json"} if intake is not None else {}
                provenance.integrity(home, suite, grant, state, request["Item"], control["Receipts"], evidence, **manifest)
            elif request["Kind"] == "integration":
                from clone_review import resolved
                receipts = control["Receipts"]
                resolved(home, suite, grant, state, receipts.get("duplicateScan"), receipts["candidate"], evidence)
        response = journal()
        if reconciled is not None:
            entry = response["result"]
            require(json.loads(entry["Content"])["Control"]["Receipts"].get("resolution") == reconciled["receipt"],
                    "journal did not record the owner's clarification")
            reconciled["defined"] = entry["Revision"]
            recovery.close_worker(state, jobs[reconciled["id"]], now, "clarification reconciled")
        return response
    if command == "request-ontology-change":
        return ontology_changes.request(home, suite, grant, actor, state, p)
    if command == "route-ontology-change":
        role("pm")
        require(set(p) == {"id", "job"}, "expected request and follow-up work")
        assignment = assignments.current(home, suite, grant, jobs[p["job"]], "Assigned", "In Progress")
        return ontology_changes.route(grant, state, actor, p, assignment)
    if command == "dispose-ontology-change":
        role("po")
        require(set(p) == {"id", "job", "lease", "disposition", "rationale"}
                and p["disposition"] in ("rejected", "deferred"), "expected PO rejection or deferral")
        job = jobs[p["job"]]
        confirmed_work(job, p["lease"], "In Progress")
        return ontology_changes.decision(state, actor, p["id"], job, p["disposition"], p["rationale"])
    if command == "discover":
        role("po")
        return {"intake": state["intake"], "suiteId": grant["suiteId"]}
    if command in ("order-product-outcomes", "select-product-work"):
        import product_priority
        if command == "order-product-outcomes":
            role("po")
            return product_priority.order(grant, state, p, evidence)
        role("pm")
        return product_priority.select(home, suite, grant, state, p, evidence)
    if command == "set-design-mandate":
        from design_review import mandate
        return mandate(grant, actor, state, p)
    if command in ("submit-system-design", "review-system-design"):
        from design_review import review, submit
        operation = submit if command == "submit-system-design" else review
        return operation(home, suite, grant, actor, state, p)
    if command == "migration-readiness":
        role("scribe")
        from migrations import readiness
        return readiness(home, suite, grant, state, p, evidence)
    if command in ("record-duplicate-scan", "review-duplicate", "decide-duplicate-proposal"):
        import clone_review
        operation = {"record-duplicate-scan": clone_review.capture, "review-duplicate": clone_review.review,
                     "decide-duplicate-proposal": clone_review.decide}[command]
        return operation(home, suite, grant, actor, state, p, evidence)
    if command in ("publish-ifx-capability", "read-ifx-capability", "observe-ifx-capability", "guide-ifx-reuse",
                   "issue-ifx-migration", "record-ifx-migration", "close-ifx-rollout"):
        import reuse_rollout
        if command == "read-ifx-capability":
            return reuse_rollout.read_surface(home, suite, grant, state, p)
        if command == "publish-ifx-capability":
            role("scribe")
            return reuse_rollout.publish(home, suite, grant, state, p)
        if command == "close-ifx-rollout":
            role("scribe")
            return reuse_rollout.close(home, suite, grant, state, p)
        operation = {"observe-ifx-capability": reuse_rollout.observe_publication, "guide-ifx-reuse": reuse_rollout.guide,
                     "issue-ifx-migration": reuse_rollout.issue, "record-ifx-migration": reuse_rollout.record_migration}[command]
        return operation(home, suite, grant, actor, state, p)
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
            job = jobs[p["id"]]
            confirmed_work(job, job.get("lease"), "In Progress")
            return provenance.freeze(suite, grant, state, p, evidence)
        if command == "verification-task":
            require(actor in ("agent/observer", jobs[p["id"]]["to"]), "requires the worker or observer")
            job = jobs[p["id"]]
            confirmed_work(job, job.get("lease"), "In Progress", "Ready for Review")
            return provenance.task(suite, grant, actor, state, p, evidence, now)
        if command == "observe-verification":
            role("observer")
            job = jobs[p["id"]]
            confirmed_work(job, job.get("lease"), "In Progress", "Ready for Review")
            return provenance.observe(home, suite, grant, state, p, evidence, now)
        if command == "review-candidate":
            return provenance.review_candidate(home, suite, grant, actor, state, p, evidence)
        role("ta")
        if command == "approve-verification-plan":
            return provenance.design(suite, grant, state, p, evidence)
        return provenance.approve(home, suite, grant, state, p, evidence)
    if command in ("review-increment", "start-increment", "approve-construction", "prepare-write", "apply-write"):
        import construction
        if command == "review-increment":
            return construction.review_increment(suite, grant, state, actor, p, evidence)
        if command == "start-increment":
            role("pm")
            return construction.start_increment(suite, state, p, evidence)
        if command == "approve-construction":
            return construction.approve(home, suite, grant, actor, state, p, evidence)
        job = jobs[p["assignment"]]
        require(job["evidence"] == evidence and actor == job["to"], "assignment evidence changed")
        assignment = confirmed_work(job, p["lease"], "In Progress")
        plan = construction_plan(assignment, evidence)
        check_coverage()
        return construction.write(suite, grant, actor, state, job, plan, p, command == "prepare-write")
    if command == "worker-heartbeat":
        require(set(p) == {"id", "lease"}, "provide the active worker lease")
        job = jobs[p["id"]]
        live_claim(job, p["lease"], worker=actor)
        require(job["mode"] == "manual" and actor == job["to"] and job["evidence"] == evidence,
                "active worker heartbeat required")
        assignments.current(home, suite, grant, job, "Assigned", "In Progress", "Ready for Review")
        return recovery.heartbeat(job, now, grant)
    if command in ("register-operation", "observe-operation", "review-operation"):
        observing = command == "observe-operation"
        role("auditor" if observing else "pm")
        job = jobs[p["id"]]
        confirmed_work(job, job.get("lease"), "In Progress")
        require(job["evidence"] == evidence, "assignment evidence changed")
        if command == "register-operation":
            return recovery.register_operation(job, p, now, grant)
        return recovery.record_operation(job, p, now, observe=observing)
    if command == "confirm-assignment":
        job = jobs[p["id"]]
        live_claim(job, p["lease"], worker=actor)
        require(job["mode"] == "manual" and actor == job["to"] and job["evidence"] == evidence,
                "the assigned worker must confirm")
        assignment = assignments.current(home, suite, grant, job, "Assigned")
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], actor, operators)
        current_document_owners(scope)
        require(not pending_clarifications(assignment["item"]), "resolve the owner's clarification first")
        construction_plan(assignment, evidence, baseline=True)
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
        saved = state["proposals"].get(p["id"])
        if saved is None:
            ontology_changes.protect_update(home, suite, state, actor, p, job, proposal)
            state["proposals"][p["id"]] = proposal
        else:
            require(all(saved[k] == value for k, value in proposal.items())
                    and saved.get("ontologyChange") == p.get("ontologyChange")
                    and (not saved.get("ontologyChange") or saved.get("ontologyRationale") == p.get("rationale")),
                    "proposal ID reused")
        return {"id": p["id"]}
    if command in ("prepare-publish", "apply-publish"):
        from files import record_effect, replace, revision, target
        role("scribe")
        proposal = state["proposals"][p["id"]]
        require("supersededBy" not in proposal, "document proposal superseded by owner transfer")
        require(proposal["evidence"] == evidence, "stale proposal")
        destination = target(suite, proposal["path"])
        data = proposal["content"].encode()
        expected = digest(data)
        if "published" in proposal:
            require(revision(destination) == proposal["published"], "published destination changed")
        else:
            job = jobs.get(proposal.get("job"))
            require(job and job["to"] == proposal["owner"]
                    and digest(job.get("lease", "")) == proposal.get("leaseSha256"), "stale document assignment")
            document_work(job, proposal["path"], proposal["expected"])
            actual = revision(destination)
            check_coverage()
            if not proposal.get("prepared"):
                require(command == "prepare-publish" and actual in (proposal["expected"], expected),
                        "destination revision changed")
                proposal["prepared"] = True
            elif command == "apply-publish":
                if actual != expected:
                    require(actual == proposal["expected"], "destination revision changed")
                    replace(destination, data)
                require(revision(destination) == expected, "publication verification failed")
                proposal["published"] = expected
                record_effect(state, proposal)
                state.setdefault("publications", {})[proposal["path"]] = p["id"]
                if ontology_changes.is_ontology(proposal["path"]):
                    ontology_changes.published(state, proposal, p["id"])
        return {"sha256": expected}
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
        current_document_owners(assignment["scope"])
        require(not any(job.get("assignment") == binding for job in jobs.values()),
                "assignment already has a mailbox request")
        plan = construction_plan(assignment, evidence, baseline=True)
        from product_priority import dispatch
        priority = dispatch(home, suite, grant, state, p, assignment, evidence)
        job = dict(id=p["id"], item=p["item"], to=p["to"], message=p["message"],
                             priority=p.get("priority", 0), created=time.time_ns(), attempts=0, state="queued",
                             request=request_hash, gate=gate, evidence=evidence, assignment=binding)
        job.update(priority)
        if plan:
            from provenance import snapshot
            job.update(construction=plan, planSha256=assignment["scope"]["planSha256"], baseline=snapshot(suite),
                       baselineSequence=state.get("fileEffectSequence", 0))
        if "verification" in p:
            from provenance import verification_assignment
            require(assignment["kind"] == "integration", "verification executes under independent integration authority")
            job["verification"] = verification_assignment(suite, grant, state, p["id"], p["to"], p["verification"], evidence)
        ontology_changes.remember(job, assignment)
        incident = recovery.worker_incident(state, job["item"])
        check_coverage()
        if incident:
            previous = jobs[incident["job"]]
            require(previous["state"] == "blocked", "another recovery attempt is pending")
            from construction import reconcile
            reconcile(suite, state, previous["id"])
            recovery.reserve_worker(incident, job, binding, now)
        job["owner"] = assignment["scope"]["owner"]
        recovery.arm(job, now, grant)
        jobs[p["id"]] = job
        return {"id": p["id"], "state": "queued"}
    if command == "retry":
        role("pm")
        job = jobs[p["id"]]
        require(job["state"] in ("blocked", "needs-clarification") and job.get("assignment"),
                "reconciliation required")
        require(not pending_clarifications(job["item"]), "resolve the owner's clarification first")
        incident = recovery.worker_incident(state, job["item"])
        if job["state"] == "blocked" and incident is None:
            incident = recovery.worker_block(state, job, job["reason"], now, grant)
        if incident:
            require(incident["job"] == job["id"], "another recovery attempt is pending")
            recovery.worker_capacity(incident)
        assignment = assignments.resolve(home, suite, grant, job["item"])
        binding = assignments.bind(assignment, worker=job["to"], message=job["message"],
                                   purpose=plans.get(job["item"], {}).get("kind"), operators=operators)
        current_document_owners(assignment["scope"])
        require(binding["execution"] != job["assignment"]["execution"] and
                binding["revision"] > job["assignment"]["revision"], "reconcile and reassign in the journal")
        require(not any(other is not job and other.get("assignment") == binding for other in jobs.values()),
                "assignment already has a mailbox request")
        from construction import reconcile
        reconcile(suite, state, job["id"])
        require(job["id"] not in state.get("verificationRuns", {}), "observed result requires a new assignment")
        plan = construction_plan(assignment, evidence, baseline=True)
        if plan:
            from provenance import snapshot
            job.update(construction=plan, planSha256=assignment["scope"]["planSha256"], baseline=snapshot(suite),
                       baselineSequence=state.get("fileEffectSequence", 0))
        check_coverage()
        if incident:
            recovery.reserve_worker(incident, job, binding, now)
        for key in ("reason", "lease", "confirmation", "result", "longOperation", "response"):
            job.pop(key, None)
        ontology_changes.remember(job, assignment)
        job.update(state="queued", assignment=binding, evidence=evidence, owner=assignment["scope"]["owner"])
        recovery.arm(job, now, grant)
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
            if recovery.activation_due(job, now, grant):
                continue
            required = assignment_gate(job.get("item", job["id"]))
            if job["evidence"] != evidence or job.get("gate", "planned") != required:
                job.update(state="blocked", reason="superseded assignment, issue a new ID")
                continue
            if address in busy:
                continue
            provider = agents[address]
            if command == "run" and (not provider or job.get("construction") or job.get("verification")):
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
                current_document_owners(assignment["scope"])
            except assignments.AssignmentPending:
                block_execution(job, "journal assignment unavailable, reconcile and reassign")
                continue
            if pending_clarifications(assignment["item"]):
                block_execution(job, "owner clarification pending")
                continue
            try:
                assignments.validate_scope(assignment["scope"], assignment["plan"], address, operators)
                construction_plan(assignment, job["evidence"], baseline=True)
            except (ValueError, OSError, KeyError, TypeError) as error:
                block_execution(job, str(error) + ", reconcile and reassign")
                continue
            if recovery.activation_due(job, time.time(), grant):
                continue
            if "productPriority" in job:
                from product_priority import dispatch
                try:
                    priority = dispatch(home, suite, grant, state, {}, assignment, evidence)
                except (ValueError, OSError, KeyError, TypeError) as error:
                    job["priorityHold"] = str(error)
                    continue
                job.pop("priorityHold", None)
                job["productPriorityClaim"] = priority["productPriority"]
            check_coverage()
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
            activation = secrets.token_hex(32)
            state.setdefault("activations", {})[address] = activation
            job.update(state="running", attempts=job["attempts"] + 1, lease=secrets.token_hex(32),
                       activationId=activation,
                       until=now + config.get("timeout", grant.get("leaseSeconds", 600)) + (10 if config else 0),
                       executor=actor, generation=state["generation"],
                       mode="provider" if command == "run" else "manual")
            if command == "receive":
                recovery.observe_claim(job, now, grant)
            receipt = {**{k: job[k] for k in ("id", "to", "message", "lease", "until")}, "assignment": assignment,
                       **({"verification": job["verification"]} if "verification" in job else {})}
            if command == "receive":
                receipt.update(activation=activation, checkpoint=latest_context(state, actor))
            return receipt
        return None
    require(command in ("ack", "fail"), "unknown command")
    job = jobs[p["id"]]
    live_claim(job, p["lease"], worker=actor)
    if "activation" in p or "context" in p:
        require(job["mode"] == "manual" and actor == job["to"] and job.get("activationId")
                and p.get("activation") == job["activationId"], "current actor activation required")
    if "context" in p:
        require(command == "ack" and isinstance(p["context"], dict), "acknowledged actor context must be an object")
    require(job["evidence"] == evidence, "assignment evidence changed")
    assignment = assignments.current(home, suite, grant, job, "Assigned", "In Progress", "Ready for Review")
    if command != "fail":
        current_document_owners(assignment["scope"])
    disposition = "blocked" if command == "fail" else p.get("disposition", "responded")
    require(disposition in ("responded", "needs-clarification", "submitted", "blocked")
            and (job["mode"] == "manual" or disposition in ("responded", "blocked")), "invalid worker disposition")
    if disposition == "submitted":
        confirmed_work(job, p["lease"], "In Progress", "Ready for Review")
        require(not any(v["assignment"] == job["id"] and v["state"] == "prepared"
                        for v in state.get("sourceEffects", {}).values()), "reconcile pending file effects first")
        if "verification" in job:
            run = state.get("verificationRuns", {}).get(job["id"])
            require(run and run["execution"] == job["assignment"]["execution"], "controlled test execution is missing")
    if disposition == "needs-clarification":
        scope = assignment["scope"]
        assignments.validate_scope(scope, assignment["plan"], actor, operators)
        require(assignments.nonempty(p.get("result")), "clarification question required")
        item = dict(id=job["id"], item=assignment["item"], assignment=assignment["sha256"],
                    revision=assignment["revision"], owner=scope["owner"], question=p["result"])
        require(not pending_clarifications(item["item"]), "a clarification is already pending")
        state.setdefault("clarifications", {})[item["assignment"]] = item
        job["reason"] = "worker requested clarification"
    if disposition == "blocked":
        recovery.worker_block(state, job, "worker requested reconciliation", now, grant)
    elif disposition in ("responded", "submitted"):
        recovery.close_worker(state, job, now, disposition)
    result = {"id": job["id"], "state": disposition}
    if "context" in p:
        previous = latest_context(state, actor)
        checkpoint = dict(address=actor, activation=job["activationId"], generation=job["generation"],
                          assignment=assignment["sha256"], execution=assignment["execution"],
                          revision=previous["revision"] + 1 if previous else 1,
                          previous=previous["sha256"] if previous else "", context=p["context"])
        checkpoint["sha256"] = digest(encode(checkpoint))
        state.setdefault("agentContexts", {}).setdefault(actor, []).append(checkpoint)
        result["checkpointSha256"] = checkpoint["sha256"]
    job.update(state=disposition, result=p["result"])
    return result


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
