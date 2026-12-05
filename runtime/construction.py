"""Authorize planned source and test effects against the executing assignment."""
import re

from files import record_effect, replace, revision, target
from host import digest, encode, require


def named(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value)


def hash_value(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def principal(grant, actor):
    return grant.get("principals", {}).get(actor, actor)


def plan_for(grant, key):
    plan = grant.get("construction", {}).get(key)
    fields = {"owner", "worker", "kind", "inputs", "surface", "answers", "paths"}
    require(named(key) and isinstance(plan, dict), "missing construction plan")
    extra = {"source": set(), "test": {"verifies"}, "service": {"contracts", "publication"}}
    kind = plan.get("kind")
    require(kind in extra and plan.keys() == fields | extra[kind], "invalid construction plan")
    return plan


def check_inputs(suite, plan):
    require(isinstance(plan["inputs"], dict) and plan["surface"] in plan["inputs"],
            "Surface Area must be a pinned plan input")
    for name, expected in plan["inputs"].items():
        require(hash_value(expected) and revision(target(suite, name)) == expected,
                "construction plan input changed: " + name)


def check_test_scope(grant, state, plan):
    ids = plan["verifies"]
    require(isinstance(ids, list) and ids and all(named(k) for k in ids) and len(set(ids)) == len(ids),
            "independent test plan must name the construction assignments under test")
    who = principal(grant, plan["worker"])
    for key in ids:
        source = plan_for(grant, key)
        require(source["kind"] in ("source", "service") and principal(grant, source["worker"]) != who,
                "production contributor cannot write independent tests")
    require(all(v["assignment"] not in ids or v["principal"] != who
                for v in state.get("sourceEffects", {}).values()),
            "production contributor cannot write independent tests")


def check_contracts(home, suite, grant, plan):
    if plan["kind"] != "service":
        return
    from delivery import execute
    contracts = plan["contracts"]
    require(isinstance(contracts, dict) and contracts and
            all(named(key) and type(rev) is int and rev > 0 for key, rev in contracts.items()),
            "service plans must name exact contract revisions")
    notice = execute(home, suite, grant, "contract-publication", {"dependencies": contracts})["result"]
    require(notice["Reference"] == plan["publication"], "service contract publication changed")


def approve(home, suite, grant, actor, state, request, decision):
    require(request.keys() == {"id", "planSha256"}, "expected assignment and plan digest")
    key = request["id"]
    plan = plan_for(grant, key)
    source = plan["kind"] != "test"
    require(actor == plan["owner"] and plan["worker"] in grant["agents"]
            and ((source and re.fullmatch(r"agent/aa(?:/[a-z0-9.-]+)?", actor))
                 or (plan["kind"] == "test" and actor == "agent/ta"))
            and principal(grant, actor) != principal(grant, plan["worker"]),
            "responsible architect and separate worker required")
    require(isinstance(plan["answers"], list) and len(plan["answers"]) == 5
            and all(isinstance(x, str) and x.strip() for x in plan["answers"]),
            "approved plan must answer all five construction questions")
    paths = plan["paths"]
    require(isinstance(paths, dict) and paths and len({p.casefold() for p in paths}) == len(paths),
            "expected distinct approved paths")
    expected_root = "src/" if source else "tests/"
    for name, spec in paths.items():
        require(name.startswith(expected_root) and not name.casefold().endswith(".md") and name not in plan["inputs"]
                and isinstance(spec, dict) and spec.keys() == {"op", "sha256"}
                and spec["op"] in ("create", "replace", "delete")
                and (spec["sha256"] is None if spec["op"] == "create" else hash_value(spec["sha256"])),
                "source and independent test plans require separate file scopes")
        require(revision(target(suite, name)) == spec["sha256"], "construction baseline changed: " + name)
    if not source:
        check_test_scope(grant, state, plan)
    check_contracts(home, suite, grant, plan)
    check_inputs(suite, plan)
    actual = digest(encode(plan))
    require(request["planSha256"] == actual, "construction plan digest mismatch")
    approval = dict(sha256=actual, actor=actor, decision=decision)
    require(state.setdefault("constructionApprovals", {}).setdefault(key, approval) == approval,
            "construction approval changed, use a new assignment")
    return approval


def authorize_assignment(home, suite, grant, state, key, actor, decision):
    plan = plan_for(grant, key)
    approval = state.get("constructionApprovals", {}).get(key)
    require(approval and approval["decision"] == decision and approval["sha256"] == digest(encode(plan))
            and plan["worker"] == actor, "missing or stale construction approval")
    check_inputs(suite, plan)
    if plan["kind"] == "test":
        check_test_scope(grant, state, plan)
    check_contracts(home, suite, grant, plan)
    for other in state["jobs"].values():
        if other["id"] != key and other.get("construction") and other["state"] != "completed":
            overlap = {p.casefold() for p in plan["paths"]} & {p.casefold() for p in other["construction"]["paths"]}
            require(not overlap, "another assignment owns an approved path")
    return plan


def live_assignment(job, actor, lease, state, decision, now):
    require(job["to"] == actor and job.get("executor") == actor and job.get("lease") == lease
            and job.get("generation") == state["generation"] and job["state"] == "running"
            and job["until"] > now and job["evidence"] == decision, "inactive lease")


def reconcile(suite, state, assignment):
    for effect in state.get("sourceEffects", {}).values():
        if effect["assignment"] != assignment or effect["state"] != "prepared":
            continue
        current = revision(target(suite, effect["path"]))
        require(current in (effect["expected"], effect["sha256"]), "file has an unrecognized effect")
        effect["state"] = "applied" if current == effect["sha256"] else "cancelled"
        if effect["state"] == "applied":
            record_effect(state, effect)


def write(home, suite, grant, actor, state, request, decision, now, prepare):
    require(request.keys() == {"id", "assignment", "lease", "path", "content"} and named(request["id"]),
            "expected write ID, assignment, lease, path, and content")
    job = state["jobs"][request["assignment"]]
    live_assignment(job, actor, request["lease"], state, decision, now)
    plan = authorize_assignment(home, suite, grant, state, request["assignment"], actor, decision)
    require(job.get("construction") == plan and request["path"] in plan["paths"], "unapproved source path")
    who = principal(grant, actor)
    effects = state.setdefault("sourceEffects", {})
    path = target(suite, request["path"])
    spec = plan["paths"][request["path"]]
    content = request["content"]
    require((content is None if spec["op"] == "delete" else isinstance(content, str)),
            "content does not match approved operation")
    data = content.encode() if content is not None else None
    result = digest(data) if data is not None else None
    key = request["id"]
    event = dict(actor=actor, principal=who, owner=plan["owner"], assignment=job["id"], kind=plan["kind"],
                 path=request["path"], request=digest(encode(request)), expected=spec["sha256"], sha256=result)
    previous = effects.get(key)
    if previous is not None:
        require({k: previous[k] for k in event} == event, "write ID reused")
        require(previous["state"] != "cancelled", "cancelled effect requires a new write ID")
    else:
        require(prepare and all(v["path"].casefold() != event["path"].casefold() or
                    v["state"] == "cancelled" or
                    (v["state"] == "applied" and v["assignment"] != job["id"]) for v in effects.values()),
                "path already changed by this assignment or has an unresolved write")
        require(path.parent.is_dir() and revision(path) == event["expected"], "source revision changed")
        previous = effects[key] = dict(event, state="prepared")
    if not prepare:
        current = revision(path)
        if current != result:
            require(previous["state"] == "prepared" and current == event["expected"], "source revision changed")
            replace(path, data)
        require(revision(path) == result, "source read-back failed")
        previous["state"] = "applied"
        record_effect(state, previous)
    return {k: previous[k] for k in ("path", "sha256", "state")}
