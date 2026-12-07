"""Authorize and observe source effects using exact approved construction inputs."""
import json
import re

import assignments
from files import record_effect, replace, revision, target
from host import digest, encode, require


KINDS = frozenset(("implementation", "contract", "service", "verification", "operations"))
ROOTS = {
    "verification": ("tests/",),
    "operations": ("infra/", ".infra/", "deploy/", ".github/workflows/"),
}


def named(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value)


def hash_value(value):
    return assignments.matches(assignments.DIGEST, value)


def principal(grant, actor):
    return grant.get("principals", {}).get(actor, actor)


def review_increment(suite, grant, state, actor, request, decision):
    component = assignments.architect_component(actor)
    require(component and request.keys() == {"id", "path", "sha256"} and named(request["id"]),
            "component architect and exact Surface Area review required")
    require(request["path"] == grant.get("surfaceArea", "surface.md"), "review the registered Surface Area")
    require(hash_value(request["sha256"]) and revision(target(suite, request["path"])) == request["sha256"],
            "Surface Area review input changed")
    review = dict(request, actor=actor, decision=decision, generation=state["generation"])
    state.setdefault("incrementReviews", {}).setdefault(request["id"], {})[component] = review
    return review


def start_increment(suite, state, request, decision):
    require(request.keys() == {"id"} and named(request["id"]), "expected increment")
    reviews = state.get("incrementReviews", {}).get(request["id"])
    require(reviews and all(review["decision"] == decision and review["generation"] == state["generation"]
                            and revision(target(suite, review["path"])) == review["sha256"]
                            for review in reviews.values()), "current Surface Area review required")
    require(len({(r["path"], r["sha256"]) for r in reviews.values()}) == 1,
            "increment reviews must resolve the same Surface Area revision")
    started = dict(id=request["id"], reviews=dict(reviews))
    state.setdefault("startedIncrements", {})[request["id"]] = started
    return started


def plan_for(home, sha256):
    require(hash_value(sha256), "invalid construction plan digest")
    path = target(home, "construction/" + sha256 + ".json")
    require(path.is_file(), "missing construction plan")
    raw = path.read_bytes()
    require(digest(raw) == sha256, "changed construction plan")
    plan = json.loads(raw)
    require(isinstance(plan, dict), "invalid construction plan")
    return plan


def check_inputs(suite, plan):
    require(isinstance(plan["inputs"], dict) and plan["surface"] in plan["inputs"],
            "Surface Area must be a pinned plan input")
    for name, expected in plan["inputs"].items():
        require(hash_value(expected) and revision(target(suite, name)) == expected,
                "construction plan input changed: " + name)


def check_start(suite, grant, state, plan, decision):
    started = state.get("startedIncrements", {}).get(plan["increment"])
    review = started and started["reviews"].get(plan["component"])
    require(review and review["decision"] == decision and review["generation"] == state["generation"]
            and review["actor"] in grant["operators"]
            and review["path"] == plan["surface"] and review["sha256"] == plan["inputs"].get(plan["surface"])
            and revision(target(suite, review["path"])) == review["sha256"],
            "current Surface Area review and increment start required")
    members = grant.get("increments", {}).get(plan["increment"])
    require(members is None or plan["item"] in members, "work is outside the approved increment")


def check_paths(suite, plan):
    paths = plan["paths"]
    require(isinstance(paths, dict) and paths and len({p.casefold() for p in paths}) == len(paths),
            "expected distinct approved paths")
    roots = ROOTS.get(plan["kind"], ("src/",))
    for name, spec in paths.items():
        require(name.startswith(roots) and not name.casefold().endswith(".md") and name not in plan["inputs"]
                and isinstance(spec, dict) and spec.keys() == {"op", "sha256"}
                and spec["op"] in ("create", "replace", "delete")
                and (spec["sha256"] is None if spec["op"] == "create" else hash_value(spec["sha256"])),
                "plan path, operation or baseline is outside the work discipline")
        target(suite, name)


def check_baseline(suite, plan):
    for name, spec in plan["paths"].items():
        require(revision(target(suite, name)) == spec["sha256"], "construction baseline changed: " + name)


def check_reuse(plan):
    reuse = plan["reuse"]
    require(isinstance(reuse, dict) and reuse.keys() == {"decision", "suitable", "rationale"}
            and reuse["decision"] in ("reuse", "extend", "consolidate", "simplify", "create")
            and isinstance(reuse["suitable"], list)
            and all(assignments.matches(assignments.REFERENCE, item) for item in reuse["suitable"])
            and assignments.nonempty(reuse["rationale"]), "record the reuse disposition")
    require(not reuse["suitable"] or reuse["decision"] != "create",
            "reuse or extend the available capability instead of duplicating it")


def check_test_scope(grant, state, plan):
    ids = plan["verifies"]
    require(isinstance(ids, list) and ids and all(assignments.nonempty(k) for k in ids) and len(set(ids)) == len(ids),
            "independent test plan must name the construction assignments under test")
    who = principal(grant, plan["worker"])
    for item in ids:
        workers = {principal(grant, j["to"]) for j in state["jobs"].values()
                   if j.get("item") == item and j.get("construction", {}).get("kind") in ("implementation", "contract", "service", "operations")}
        workers.update(principal(grant, approval["worker"]) for approval in state.get("constructionApprovals", {}).values()
                       if approval["item"] == item and approval.get("kind") in KINDS - {"verification"}
                       and approval["generation"] == state["generation"])
        workers.update(v["principal"] for v in state.get("sourceEffects", {}).values()
                       if v.get("item") == item and v["kind"] != "verification")
        require(workers and who not in workers, "production contributor cannot write independent tests")


def check_independence(grant, state, plan):
    if plan["kind"] == "verification":
        check_test_scope(grant, state, plan)
    else:
        worker = principal(grant, plan["worker"])
        require(not any(v["state"] != "cancelled" and worker == v["principal"] and plan["item"] in v.get("verifies", ())
                        for v in state.get("sourceEffects", {}).values()),
                "independent test contributor cannot implement the same work")


def approve(home, suite, grant, actor, state, request, decision):
    require(request.keys() == {"id", "plan", "planSha256"} and assignments.matches(assignments.REFERENCE, request["plan"]),
            "expected work item, plan reference and exact digest")
    plan = plan_for(home, request["planSha256"])
    fields = {"item", "plan", "component", "worker", "kind", "increment", "inputs", "surface", "answers", "reuse", "paths"}
    fields.update({"migration"} & plan.keys())
    kind = plan["kind"]
    require(kind in KINDS and plan.keys() == fields | ({"verifies"} if kind == "verification" else set())
            and plan["item"] == request["id"] and plan["plan"] == request["plan"]
            and assignments.matches(assignments.COMPONENT, plan["component"]) and named(plan["increment"]),
            "plan identity, component or work kind differs")
    expected = "agent/aa/" + plan["component"]
    if kind == "verification":
        expected = "agent/ta"
    elif kind == "operations" and not plan["component"].startswith("infrastructure/"):
        expected = "agent/devops-architect"
    require(actor == expected and plan["worker"] in grant["agents"]
            and principal(grant, actor) != principal(grant, plan["worker"]),
            "responsible architect and separate worker required")
    require(isinstance(plan["answers"], list) and len(plan["answers"]) == 5
            and all(assignments.nonempty(x) for x in plan["answers"]),
            "approved plan must answer all five construction questions")
    check_inputs(suite, plan)
    check_start(suite, grant, state, plan, decision)
    check_reuse(plan)
    check_paths(suite, plan)
    from migrations import validate_plan
    validate_plan(plan)
    check_baseline(suite, plan)
    check_independence(grant, state, plan)
    approval = dict(sha256=request["planSha256"], actor=actor, item=plan["item"], plan=plan["plan"],
                    worker=plan["worker"], kind=kind, decision=decision, generation=state["generation"])
    state.setdefault("constructionApprovals", {})[approval["sha256"]] = approval
    return approval


def authorize_assignment(home, suite, grant, state, assignment, decision, *, baseline=False):
    if assignment["kind"] not in KINDS:
        return None
    scope = assignment["scope"]
    sha256 = scope["planSha256"]
    approval = state.get("constructionApprovals", {}).get(sha256)
    require(approval and approval["decision"] == decision and approval["generation"] == state["generation"]
            and approval["actor"] in grant["operators"], "missing or stale construction approval")
    plan = plan_for(home, sha256)
    require(all(plan[key] == assignment[key] for key in ("item", "plan", "worker", "kind"))
            and plan["component"] == scope.get("component"), "construction plan differs from the journal assignment")
    check_inputs(suite, plan)
    check_start(suite, grant, state, plan, decision)
    check_independence(grant, state, plan)
    if baseline:
        check_baseline(suite, plan)
        for job in state["jobs"].values():
            if job.get("item") == plan["item"] or job["state"] not in ("queued", "running"):
                continue
            overlap = {p.casefold() for p in plan["paths"]} & {p.casefold() for p in job.get("construction", {}).get("paths", {})}
            require(not overlap, "another assignment owns an approved path")
    return plan


def reconcile(suite, state, assignment):
    for effect in state.get("sourceEffects", {}).values():
        if effect["assignment"] != assignment or effect["state"] != "prepared":
            continue
        current = revision(target(suite, effect["path"]))
        require(current in (effect["expected"], effect["sha256"]), "file has an unrecognized effect")
        effect["state"] = "applied" if current == effect["sha256"] else "cancelled"
        if effect["state"] == "applied":
            record_effect(state, effect)


def write(suite, grant, actor, state, job, plan, request, prepare):
    require(request.keys() == {"id", "assignment", "lease", "path", "content"} and named(request["id"]),
            "expected write ID, assignment, lease, path, and content")
    require(job.get("construction") == plan and plan and request["path"] in plan["paths"], "unapproved source path")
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
    event = dict(actor=actor, principal=who, owner=state["constructionApprovals"][job["planSha256"]]["actor"],
                 item=job["item"], assignment=job["id"], execution=job["assignment"]["execution"], kind=plan["kind"],
                 verifies=plan.get("verifies", []),
                 path=request["path"], request=digest(encode(request)), expected=spec["sha256"], sha256=result)
    previous = effects.get(key)
    if previous is not None:
        require({k: previous[k] for k in event} == event, "write ID reused")
        require(previous["state"] != "cancelled", "cancelled effect requires a new write ID")
    else:
        require(prepare and all(v["path"].casefold() != event["path"].casefold() or
                    v["state"] == "cancelled" or
                    (v["state"] == "applied" and v["execution"] != event["execution"]) for v in effects.values()),
                "path already changed by this execution or has an unresolved write")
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
