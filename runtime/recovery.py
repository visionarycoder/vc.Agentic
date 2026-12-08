"""Bounded recovery bookkeeping inside the protected host transaction."""

from pathlib import Path
import time

from assignments import REFERENCE, matches, nonempty
from qualify import checker, require


ACTIVATION_REASONS = ("activation deadline missed", "activation failed")
LEASE_EXPIRED = "expired lease, reconcile effects"
RESPONSE_EXPIRED = "worker recovery deadline missed"
TIMING_REASONS = (*ACTIVATION_REASONS, LEASE_EXPIRED, RESPONSE_EXPIRED)


class CoverageExpired(ValueError):
    """The auditor's existing heartbeat window elapsed before a supervisor tick."""


def policy(grant):
    if "governance" in grant:
        return checker["load_policy"](Path(grant["governance"]) / "templates/agent-context/recovery-policy.json")
    return dict(workerRecoverySeconds=600, firstNudgeSeconds=180, secondNudgeSeconds=300,
                pmRecoverySeconds=120, maxWorkerRecoveryAttempts=3)


def missed_heartbeats(pulses, adopted):
    observed = time.monotonic()
    limits = {"agent/pm": adopted["pmRecoverySeconds"],
              "agent/auditor": adopted["auditorHeartbeatSeconds"] * adopted["missedHeartbeatThreshold"]}
    return [role for role, limit in limits.items() if role not in pulses or not 0 <= observed - pulses[role] < limit]


def suspend_oversight(state, targets, hold, adopted, active):
    observe_outage(state, targets, adopted["maxSupervisorRecoveryAttempts"])
    state.update(state="paused", hold=hold)
    for job in active:
        job.update(state="blocked", reason="oversight interrupted, reconcile and reassign")


def require_coverage(state, active, pulses, grant):
    if state["state"] != "running" or "governance" not in grant:
        return
    adopted = policy(grant)
    auditor = "agent/auditor"
    if auditor in missed_heartbeats(pulses, adopted):
        suspend_oversight(state, [auditor], {"missing": [auditor], "coverageExpired": True}, adopted, active)
        _, incident = open_outage(state, auditor)
        incident["coverageExpired"] = True
        raise CoverageExpired("auditor coverage expired, reconcile oversight")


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


def response_clock(now, intervals):
    return [timer(now, interval) for interval in intervals]


def observe_claim(job, now, grant):
    adopted = policy(grant)
    intervals = [adopted[k] for k in ("firstNudgeSeconds", "secondNudgeSeconds", "workerRecoverySeconds")]
    initial = response_clock(now, intervals)
    job["response"] = dict(intervals=intervals, heartbeat=initial, progress=initial, nudges=[])


def heartbeat(job, now, grant):
    if "response" not in job:
        observe_claim(job, now, grant)
    response = job["response"]
    response["heartbeat"] = response_clock(now, response["intervals"])
    return {"id": job["id"], "observed": now}


def response_due(job, stage, now):
    response = job.get("response")
    if response is None:
        return False
    operation = job.get("longOperation")
    progress_due = due(response["progress"][stage], now) and (operation is None or due(operation, now))
    return due(response["heartbeat"][stage], now) or progress_due


def expired(job, now):
    return job["until"] <= now or response_due(job, 2, now)


def scan(state, now, grant, *, check_operations=False):
    misses, checks, expirations, nudges = [], [], [], []
    for job in state["jobs"].values():
        running = state["state"] == "running"
        if running and activation_due(job, now, grant):
            worker_block(state, job, ACTIVATION_REASONS[0], now, grant)
            misses.append(job["id"])
        if job["state"] != "running":
            continue
        if expired(job, now):
            if job.get("assignment"):
                reason = LEASE_EXPIRED if job["until"] <= now else RESPONSE_EXPIRED
                worker_block(state, job, reason, now, grant)
            else:
                job.update(state="blocked", reason=LEASE_EXPIRED)
            expirations.append(job["id"])
            continue
        if not running or not check_operations:
            continue
        operation = job.get("longOperation")
        if operation and "observedDue" not in operation and due(operation, now):
            operation["observedDue"] = now
            checks.append(job["id"])
        for stage in (1, 0):
            if response_due(job, stage, now):
                history = job["response"]["nudges"]
                if not history or history[-1]["number"] < stage + 1:
                    notice = dict(id=job["id"], assignment=job["assignment"]["sha256"], number=stage + 1, issued=now)
                    history.append(notice)
                    nudges.append(notice)
                break
    return dict(activationMisses=misses, operationChecks=checks, expired=expirations, nudges=nudges)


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


def register_operation(job, payload, now, grant):
    expected = {"id", "assignment", "nextCheck", "progress"}
    require(set(payload) == expected and matches(REFERENCE, payload["progress"])
            and job.get("assignment", {}).get("sha256") == payload["assignment"]
            and job["mode"] == "manual" and type(payload["nextCheck"]) in (float, int)
            and now < payload["nextCheck"] <= job["until"], "invalid long operation check")
    if "longOperation" not in job:
        delay = payload["nextCheck"] - now
        job["longOperation"] = dict(timer(now, delay), progress=payload["progress"],
                                    review=timer(now, delay + policy(grant)["pmRecoverySeconds"]))
    operation = job["longOperation"]
    require(operation["due"] == payload["nextCheck"] and operation["progress"] == payload["progress"],
            "long operation check already registered")
    return {"id": job["id"], "nextCheck": operation["due"]}


def record_operation(job, payload, now, *, observe):
    check = job.get("longOperation")
    require(set(payload) == {"id", "assignment", "evidence"} and matches(REFERENCE, payload["evidence"])
            and job["assignment"]["sha256"] == payload["assignment"] and check and due(check, now)
            and payload["evidence"] != check["progress"], "provide a current independent operation observation")
    evidence = payload["evidence"]
    if observe:
        require(check.setdefault("independentObservation", evidence) == evidence, "operation observation changed")
    else:
        require(check.get("independentObservation") == evidence, "the independent operation observation is required")
        check["observedProgress"] = evidence
    return {"id": job["id"], "evidence": evidence}


def missed_checks(state, now):
    if state["state"] != "running":
        return []
    overdue = []
    for job in state["jobs"].values():
        check = job.get("longOperation", {})
        if job["state"] == "running" and "review" in check and "observedProgress" not in check and due(check["review"], now):
            assignment = job["assignment"]["sha256"]
            key = f"pm-progress/{state['generation']}/{assignment}"
            overdue.append(dict(id=key, job=job["id"], assignment=assignment, generation=state["generation"],
                                expectedCheck=check["due"], responseDue=check["review"]["due"],
                                progress=check["progress"]))
    return overdue


def audit_progress(state, now):
    overdue = missed_checks(state, now)
    for check in overdue:
        key = check["id"]
        state.setdefault("pmProgressAlarms", {}).setdefault(key, check)
        state.setdefault("decisions", {}).setdefault(key, dict(id=key, actor="agent/auditor",
            question=f"PM missed the progress response deadline for assignment {check['job']}. Review oversight."))
    return {"overduePm": overdue}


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
    hold = state.get("hold")
    targets = hold.get("missing", []) if isinstance(hold, dict) else []
    overdue_pm = role == "agent/pm" and isinstance(hold, dict) and hold.get("overduePm")
    require(role in ("agent/pm", "agent/auditor") and nonempty(attempt_id) and (role in targets or overdue_pm),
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
        if incident["attempts"] or incident.get("coverageExpired"):
            require(matches(REFERENCE, payload.get("reconciliation")),
                    "provide independent oversight reconciliation")
            if "escalation" in incident:
                require(state.get("decisions", {}).get(incident["escalation"], {}).get("answer"),
                        "CEO decision required for exhausted oversight recovery")
        incident["reconciled"] = payload.get("reconciliation")
