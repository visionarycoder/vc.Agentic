"""Bind restart intent to reconciled requirement bytes and the active launch."""
import json

from files import revision, target
from host import digest, encode, require
from qualify import checker


def requirements(suite):
    intake = target(suite, "docs/business/intake.json")
    folder = target(suite, "docs/business/requirements")
    actual = {}
    paths = folder.rglob("*") if folder.exists() else ()
    for path in paths:
        name = path.relative_to(suite).as_posix()
        require(not path.is_symlink(), "indirect requirements path")
        if path.is_file() and path.match("*.md"):
            require(name.casefold() not in actual, "ambiguous requirements path")
            actual[name.casefold()] = dict(path=name, sha256=revision(target(suite, name)),
                                          classification="original-input")
    if not intake.exists():
        require(not actual, "reconcile requirements intake with the Product Owner")
        return None
    data = intake.read_bytes()
    index = json.loads(data, object_pairs_hook=checker["unique_object"])
    require(isinstance(index, dict) and index.keys() == {"schemaVersion", "inputs"}
            and type(index["schemaVersion"]) is int and index["schemaVersion"] == 1
            and isinstance(index["inputs"], list)
            and sorted(index["inputs"], key=lambda entry: entry["path"]) ==
            sorted(actual.values(), key=lambda entry: entry["path"]),
            "reconcile requirements intake with the Product Owner")
    return digest(data)


def plan(suite, grant, state, request):
    require(request.keys() == {"id", "requirementsSha256"} and
            isinstance(request["id"], str) and request["id"].strip(), "reboot plan ID and requirements digest required")
    require(state["state"] in ("running", "paused") and "rebootPlan" not in state,
            "reconcile the current reboot plan first")
    current = requirements(suite)
    require(current and request["requirementsSha256"] == current and
            state.get("requirementsSha256") in (None, current),
            "reboot plan requires current reconciled requirements")
    require(not any(effect["state"] == "prepared" for effect in state.get("sourceEffects", {}).values())
            and not any(item.get("prepared") and "published" not in item for item in state["proposals"].values()),
            "reconcile pending file effects before planning a reboot")
    receipt = dict(id=request["id"], suite=grant["suiteId"], launch=grant["launch"],
                   generation=state["generation"], priorState=state["state"], requirementsSha256=current,
                   incrementsSha256=digest(encode(state.get("startedIncrements", {}))),
                   running=sorted(job["id"] for job in state["jobs"].values() if job["state"] == "running"))
    reference = "reboot/" + digest(encode(receipt)) + "@1"
    plans = state.setdefault("rebootPlans", {})
    require(not any(item["id"] == request["id"] for item in plans.values()), "reboot plan ID already used")
    plans[reference] = receipt
    state.update(state="paused", rebootPlan=reference, requirementsSha256=current)
    return {"reference": reference, **receipt}


def handback(suite, state, request):
    current = requirements(suite)
    prior = state.get("requirementsSha256")
    require(prior is None or current is not None, "restore the requirements intake before handback")
    require(request.keys() <= {"rebootPlan", "requirementsSha256"}
            and request.get("rebootPlan") == state.get("rebootPlan"), "exact pending reboot plan required")
    changed = "requirementsSha256" in state and current != prior
    if changed or "requirementsSha256" in request:
        require(current is not None and request.get("requirementsSha256") == current,
                "CEO must explicitly acknowledge the current requirements digest")
    return current, changed
