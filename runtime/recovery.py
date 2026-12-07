"""Bounded recovery bookkeeping inside the protected host transaction."""

from pathlib import Path
import time

from assignments import REFERENCE, matches, nonempty
from qualify import checker, require


ACTIVATION_REASONS = ("activation deadline missed", "activation failed")


def policy(grant):
    if "governance" in grant:
        return checker["load_policy"](Path(grant["governance"]) / "templates/agent-context/recovery-policy.json")
    return {"workerRecoverySeconds": grant.get("leaseSeconds", 600), "maxWorkerRecoveryAttempts": 3}


def arm(job, now, grant):
    adopted = policy(grant)
    duration = adopted["workerRecoverySeconds"]
    job["activation"] = dict(timer(now, duration), maxAttempts=min(
        grant.get("retries", adopted["maxWorkerRecoveryAttempts"]), adopted["maxWorkerRecoveryAttempts"]))


def timer(now, duration):
    clock = time.monotonic()
    return dict(opened=now, due=now + duration, monotonic=clock, monotonicDue=clock + duration)


def due(deadline, now):
    clock = time.monotonic()
    return not (deadline["opened"] <= now < deadline["due"]
                and deadline["monotonic"] <= clock < deadline["monotonicDue"])


def activation_due(job, now, grant):
    if job["state"] != "queued" or "assignment" not in job:
        return False
    if "activation" not in job:
        arm(job, job["created"] / 1_000_000_000, grant)
    return due(job["activation"], now)


def worker_incident(state, item):
    return next((record for record in state.get("workerRecovery", {}).values()
                 if record["item"] == item and "closed" not in record), None)


def worker_block(state, job, reason, now, grant):
    job.update(state="blocked", reason=reason)
    item = job["item"]
    incident = worker_incident(state, item)
    if incident is None:
        binding = job["assignment"]
        activation = job.get("activation")
        if activation:
            maximum = activation["maxAttempts"]
        else:
            adopted = policy(grant)["maxWorkerRecoveryAttempts"]
            maximum = min(grant.get("retries", adopted), adopted)
        incident = dict(item=item, job=job["id"], owner=job.get("owner"), binding=binding, maxAttempts=maximum,
                        priorAttempts=0 if activation else max(0, job["attempts"] - 1), attempts=[], opened=now)
        state.setdefault("workerRecovery", {})[binding["sha256"]] = incident
    if incident["attempts"] and incident["binding"] == job["assignment"]:
        incident["attempts"][-1].setdefault("failure", reason)
    incident["lastFailure"] = reason
    incident["exhausted"] = len(incident["attempts"]) + incident["priorAttempts"] >= incident["maxAttempts"]
    return incident


def worker_capacity(incident):
    require(len(incident["attempts"]) + incident["priorAttempts"] < incident["maxAttempts"], "recovery exhausted")


def reserve_worker(incident, job, binding, now):
    worker_capacity(incident)
    previous = incident["binding"]
    require(binding["revision"] > previous["revision"] and binding["execution"] != previous["execution"],
            "reconcile and reassign in the journal")
    incident["attempts"].append(dict(assignment=binding["sha256"], reserved=now))
    incident.update(job=job["id"], binding=binding)


def close_worker(state, job, now, outcome):
    incident = worker_incident(state, job["item"])
    if incident and incident["binding"] == job["assignment"]:
        incident.update(closed=now, outcome=outcome)


def scan(state, now, grant, *, check_operations=False):
    misses, checks = [], []
    if state["state"] == "running":
        for job in state["jobs"].values():
            if activation_due(job, now, grant):
                worker_block(state, job, ACTIVATION_REASONS[0], now, grant)
                misses.append(job["id"])
            operation = job.get("longOperation")
            if check_operations and job["state"] == "running" and operation and "observedDue" not in operation:
                if due(operation, now):
                    operation["observedDue"] = now
                    checks.append(job["id"])
    return dict(activationMisses=misses, operationChecks=checks)


def wake_failed(state, payload, now, grant):
    require(set(payload) == {"id", "assignment", "evidence"} and matches(REFERENCE, payload["evidence"]),
            "provide the exact activation and observed failure")
    job = state["jobs"][payload["id"]]
    require(job.get("assignment", {}).get("sha256") == payload["assignment"], "activation assignment changed")
    old = job.get("activation", {}).get("failure")
    if old is not None:
        require(old == payload["evidence"], "activation failure evidence changed")
    else:
        require(state["state"] == "running" and job["state"] == "queued" and job.get("activation"),
                "no pending activation")
        worker_block(state, job, ACTIVATION_REASONS[1], now, grant)
        job["activation"]["failure"] = payload["evidence"]
    return {"id": job["id"], "state": job["state"]}


def register_operation(job, payload, now):
    expected = {"id", "assignment", "nextCheck", "progress"}
    require(set(payload) == expected and matches(REFERENCE, payload["progress"])
            and job.get("assignment", {}).get("sha256") == payload["assignment"]
            and job["mode"] == "manual" and type(payload["nextCheck"]) in (float, int)
            and now < payload["nextCheck"] <= job["until"], "invalid long operation check")
    operation = job.setdefault("longOperation", dict(timer(now, payload["nextCheck"] - now),
                                                     progress=payload["progress"]))
    require(operation["due"] == payload["nextCheck"] and operation["progress"] == payload["progress"],
            "long operation check already registered")
    return {"id": job["id"], "nextCheck": operation["due"]}


def open_outage(state, role):
    return next(((key, incident) for key, incident in state.get("supervisorRecovery", {}).items()
                 if incident["target"] == role and incident["generation"] == state["generation"]
                 and "reconciled" not in incident), (None, None))


def observe_outage(state, targets, maximum):
    incidents = state.setdefault("supervisorRecovery", {})
    for role in targets:
        if open_outage(state, role)[0] is None:
            base = f"{role.removeprefix('agent/')}@{state['generation']}"
            incident_id = base if base not in incidents else f"{base}/{len(incidents) + 1}"
            incidents[incident_id] = dict(target=role, generation=state["generation"], maxAttempts=maximum, attempts={})


def supervisor_attempt(state, command, payload, now):
    role = payload.get("target")
    attempt_id = payload.get("id")
    require(role in ("agent/pm", "agent/auditor") and nonempty(attempt_id)
            and role in (state["hold"].get("missing", []) if isinstance(state.get("hold"), dict) else []),
            "no observed oversight outage")
    incident_id, incident = open_outage(state, role)
    require(incident, "no unresolved oversight outage")
    attempts = incident["attempts"]
    if command == "supervisor-recovery-start":
        require(set(payload) == {"target", "id"}, "provide the recovery target and attempt ID")
        if attempt_id not in attempts:
            require(len(attempts) < incident["maxAttempts"], "supervisor recovery exhausted")
            require(all("failure" in attempt for attempt in attempts.values()), "reconcile the pending recovery attempt")
            attempts[attempt_id] = {"started": now, "number": len(attempts) + 1}
        attempt = attempts[attempt_id]
        return dict(id=attempt_id, attempt={k: attempt[k] for k in ("started", "number")},
                    attempts=attempt["number"], limit=incident["maxAttempts"], escalation=None)
    else:
        require(set(payload) == {"target", "id", "evidence"} and attempt_id in attempts
                and matches(REFERENCE, payload["evidence"]), "provide the observed failure for a recorded attempt")
        attempt = attempts[attempt_id]
        require(attempt.setdefault("failure", payload["evidence"]) == payload["evidence"],
                "supervisor failure evidence changed")
        if len(attempts) == incident["maxAttempts"] and all("failure" in v for v in attempts.values()):
            escalation = "recovery-exhausted/" + incident_id
            state.setdefault("decisions", {}).setdefault(escalation,
                dict(id=escalation, actor="agent/supervisor",
                     question=f"Bounded recovery exhausted for {role}. Review the oversight hold."))
            incident["escalation"] = escalation
    return dict(id=attempt_id, attempt=attempt, attempts=attempt["number"], limit=incident["maxAttempts"],
                escalation=incident.get("escalation") if attempt["number"] == incident["maxAttempts"] else None)


def reconcile_outage(state, payload):
    for incident in state.get("supervisorRecovery", {}).values():
        if "reconciled" in incident or incident["generation"] != state["generation"]:
            continue
        if incident["attempts"]:
            require(matches(REFERENCE, payload.get("reconciliation")),
                    "provide independent oversight reconciliation")
            if "escalation" in incident:
                require(state.get("decisions", {}).get(incident["escalation"], {}).get("answer"),
                        "CEO decision required for exhausted oversight recovery")
        incident["reconciled"] = payload.get("reconciliation")
