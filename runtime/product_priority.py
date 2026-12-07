"""Preserve an authenticated Product Owner order in PM dispatch records."""

import json

from assignments import nonempty
from construction import named
from delivery import execute
from host import digest, encode, require


def inventory(grant):
    mapping = grant.get("outcomeWork", {})
    require(isinstance(mapping, dict) and all(
        named(outcome) and isinstance(items, list) and items and all(nonempty(item) for item in items)
        for outcome, items in mapping.items()), "invalid product outcome work inventory")
    work = [item for items in mapping.values() for item in items]
    require(len(work) == len(set(work)), "work must have one ranked product outcome")
    return mapping


def order(grant, state, request, evidence):
    mapping = inventory(grant)
    require(mapping and request.keys() == {"expected", "outcomes", "rationale"}
            and type(request["expected"]) is int and request["expected"] >= 0
            and isinstance(request["outcomes"], list) and all(named(item) for item in request["outcomes"])
            and len(request["outcomes"]) == len(mapping) and set(request["outcomes"]) == set(mapping)
            and nonempty(request["rationale"]), "rank the complete approved outcome inventory")
    input_digest = digest(encode(dict(request=request, mapping=mapping, evidence=evidence)))
    current = state.get("productPriority")
    if current and current["request"] == input_digest:
        return current
    revision = current["revision"] if current else 0
    require(request["expected"] == revision, "stale product priority revision")
    result = dict(reference=f"product-priority/{input_digest}@{revision + 1}", revision=revision + 1,
                  outcomes=request["outcomes"], rationale=request["rationale"], actor="agent/po",
                  request=input_digest, evidence=evidence, inventorySha256=digest(encode(mapping)))
    state["productPriority"] = result
    state.setdefault("productPriorityHistory", {})[result["reference"]] = result
    scores = {item: len(result["outcomes"]) - rank for rank, name in enumerate(result["outcomes"])
              for item in mapping[name]}
    for job in state["jobs"].values():
        if job["state"] == "queued" and job.get("item") in scores:
            job["priority"] = scores[job["item"]]
    return result


def context(grant, state, item, evidence):
    mapping = inventory(grant)
    selected = next((outcome for outcome, work in mapping.items() if item in work), None)
    if selected is None:
        return None
    order = state.get("productPriority")
    require(order and order["evidence"] == evidence and order["inventorySha256"] == digest(encode(mapping)),
            "current Product Owner priority order required")
    position = order["outcomes"].index(selected)
    earlier = [item for outcome in order["outcomes"][:position] for item in mapping[outcome]]
    return order["reference"], selected, len(order["outcomes"]) - position, earlier


def assess(home, suite, grant, state, earlier, evidence):
    rows = execute(home, suite, grant, "assess", {"items": earlier})["result"] if earlier else []
    require([row["item"] for row in rows] == earlier, "priority assessment differs from the approved order")
    bypassed = []
    for row in rows:
        require(row["revision"] is not None, "register higher-ranked work before deferring it")
        scheduled = any(job.get("item") == row["item"] and job["state"] in ("queued", "running")
                        and job["evidence"] == evidence and job.get("assignment", {}).get("revision") == row["revision"]
                        for job in state["jobs"].values())
        require(not row["dependenciesReady"] and (row["reason"] != "State: Assigned" or scheduled),
                "schedule higher-ranked eligible work first")
        if not scheduled and row["reason"] not in ("State: Accepted", "State: Completed"):
            bypassed.append(dict(item=row["item"], revision=row["revision"], reason=row["reason"]))
    return bypassed


def select(home, suite, grant, state, request, evidence):
    require(request.keys() == {"item", "revision", "order"} and nonempty(request["item"])
            and type(request["revision"]) is int and request["revision"] > 0,
            "select the exact defined product work revision")
    item = request["item"]
    ctx = context(grant, state, item, evidence)
    require(ctx and request["order"] == ctx[0], "selection needs the current Product Owner order")
    row, = execute(home, suite, grant, "assess", {"items": [item]})["result"]
    require(row["revision"] == request["revision"] and row["dependenciesReady"],
            "selected product work must be eligible at its defined revision")
    order, outcome, _, earlier = ctx
    record = dict(item=item, revision=row["revision"], order=order, outcome=outcome, evidence=evidence,
                  actor="agent/pm", assessments=assess(home, suite, grant, state, earlier, evidence))
    reference = f"product-selection/{digest(encode(record))}@1"
    result = dict(reference=reference, **record)
    state.setdefault("productSelections", {})[reference] = result
    return result


def recorded_receipt(home, suite, grant, item, revision):
    result = execute(home, suite, grant, "read", {"address": "work/" + item})["result"]
    if not result or result["Revision"] != revision:
        return None
    entry = json.loads(result["Content"])
    if entry["Change"]["Target"] == "Assigned":
        return entry["Control"]["Receipts"].get("productSelection")
    return None


def assign(home, suite, grant, state, request, control, evidence):
    item = request["Item"]
    if not any(item in work for work in inventory(grant).values()):
        return
    revision = request["Expected"]
    receipt = control["Receipts"].get("productSelection")
    selection = state.get("productSelections", {}).get(receipt)
    require(selection and selection["item"] == item and selection["revision"] == revision and
            selection["evidence"] == evidence, "authenticated product selection receipt required")
    # The journal handles exact transition replay. Verify that it used the same receipt.
    if recorded_receipt(home, suite, grant, item, revision + 1) == receipt:
        return
    order, _, _, earlier = context(grant, state, item, evidence)
    require(selection["order"] == order, "product order changed, record a new selection")
    require(selection["assessments"] == assess(home, suite, grant, state, earlier, evidence),
            "higher-ranked work changed, record a new selection")


def dispatch(home, suite, grant, state, request, assignment, evidence):
    item = assignment["item"]
    ctx = context(grant, state, item, evidence)
    if ctx is None:
        return {}
    order, outcome, priority, earlier = ctx
    require(request.get("priority", priority) == priority, "PM cannot override Product Owner priority")
    receipt = recorded_receipt(home, suite, grant, item, assignment["revision"])
    selection = state.get("productSelections", {}).get(receipt)
    require(selection and selection["item"] == item and selection["revision"] == assignment["revision"] - 1
            and selection["evidence"] == evidence, "assignment must bind the protected product selection")
    assessments = assess(home, suite, grant, state, earlier, evidence)
    return dict(priority=priority, productPriority=dict(order=order, outcome=outcome, selection=receipt,
                                                        assessments=assessments))
