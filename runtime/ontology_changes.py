"""Route changes to published ontology entries through the protected work queue."""
import json
import re

from files import revision, target
from host import digest, require


ENTRY = r"ontology/[a-z0-9]+(?:-[a-z0-9]+)*/[a-z0-9]+(?:-[a-z0-9]+)*"
REFERENCE = re.compile(rf"({ENTRY})@([1-9][0-9]*)")
HIDDEN = re.compile(
    r"<!--[\s\S]*?(?:-->|\Z)|^[ ]{0,3}(?P<fence>\x60{3,}|~{3,})[^\n]*\n"
    r"[\s\S]*?(?:^[ ]{0,3}(?P=fence)[\x60~]*[ \t]*(?:\n|\Z)|\Z)", re.M)
COMMANDS = ("request-ontology-change", "route-ontology-change", "dispose-ontology-change", "ontology-changes")


def is_ontology(path):
    return path == "docs/business/ontology.md" or bool(re.fullmatch(
        r"docs/business/ontologies/[a-z0-9]+(?:-[a-z0-9]+)*\.md", path))


def entries(content):
    """Index exact entry bytes using the published standalone ontology format."""
    metadata_end = content.find("\n---\n")
    require(content.startswith("---\n") and metadata_end > 4 and "\r" not in content,
            "expected an LF ontology document with front matter")
    body = content[metadata_end + 5:]
    visible = HIDDEN.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), body)
    headings = list(re.finditer(r"^## ([^\n]+)\n", visible, re.M))
    found = {}
    for index, heading in enumerate(headings):
        address = heading[1]
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        block = body[heading.start():end]
        revisions = re.findall(r"^Revision: ([1-9][0-9]*)$", visible[heading.start():end], re.M)
        require(re.fullmatch(ENTRY, address) and address not in found and len(revisions) == 1
                and block.endswith("\n") and not block.endswith("\n\n"), "invalid ontology entry")
        found[address] = (int(revisions[0]), digest(block))
    require(found, "missing ontology entries")
    return found


def current(suite, state, path):
    proposal_id = state.get("publications", {}).get(path)
    proposal = state["proposals"].get(proposal_id, {})
    require(proposal.get("owner") == "agent/po" and proposal.get("path") == path
            and proposal.get("published") == digest(proposal["content"])
            and revision(target(suite, path)) == proposal["published"],
            "current PO ontology publication required")
    return proposal


def require_approved_domain(home, path, entry):
    from qualify import read

    domain = entry.split("/")[1]
    scope = read(target(home, "scope.json"))
    baseline = read(target(home, "delivery.json"))
    require(any(domain in outcome.get("ontologyDomains", []) for outcome in scope["outcomes"].values()
                if outcome.get("disposition") == "required")
            and any(document["path"] == path and domain in document["ontologyDomains"]
                    for document in baseline.get("ontologies", [])),
            "new ontology domains require separately approved scope and initial publication")


def request(home, suite, grant, actor, state, payload):
    from assignments import REFERENCE as SOURCE_REFERENCE, matches, nonempty

    require(actor == "agent/sa", "requires SA")
    fields = {"id", "path", "expected", "entry", "source", "wording", "reason"}
    operation = payload.get("operation", "revise")
    require(fields <= payload.keys() <= fields | {"operation"}
            and all(nonempty(payload[key]) for key in payload) and matches(SOURCE_REFERENCE, payload["source"])
            and re.fullmatch(ENTRY, payload["entry"]) and operation in ("add", "revise"),
            "expected an addressed ontology change with source revision")
    path = payload["path"]
    require(is_ontology(path) and grant["documents"].get(path) == "agent/po", "unregistered ontology")
    cases = state.setdefault("ontologyChanges", {})
    original = {**payload, "requester": actor}
    if operation == "revise":
        original.pop("operation", None)
    if payload["id"] in cases:
        item = cases[payload["id"]]
        require(all(item[key] == value for key, value in original.items()), "ontology request ID reused")
        return item
    publication = current(suite, state, path)
    entry = entries(publication["content"]).get(payload["entry"])
    require(publication["published"] == payload["expected"], "stale ontology request")
    item = dict(original)
    if operation == "add":
        require(entry is None, "ontology entry already exists")
        require_approved_domain(home, path, payload["entry"])
    else:
        require(entry is not None, "ontology revision request requires an existing entry")
        item.update(before=f"{payload['entry']}@{entry[0]}", entrySha256=entry[1])
    cases[payload["id"]] = item
    return item


def route(grant, state, actor, payload, assignment):
    require(actor == "agent/pm", "requires PM")
    require(set(payload) == {"id", "job"}, "expected request and follow-up work")
    item = state.get("ontologyChanges", {})[payload["id"]]
    job = state["jobs"][payload["job"]]
    require("decision" not in item and job["to"] == "agent/po"
            and job["state"] in ("queued", "running") and assignment["purpose"] == "discovery"
            and grant["planning"][job["item"]]["to"] == "agent/po"
            and "update" in assignment["scope"]["markdown"].get(item["path"], []),
            "requires registered PO follow-up work with update scope")
    route = dict(job=job["id"], assignment=job["assignment"]["sha256"])
    prior = item.get("route")
    if prior and prior != route:
        old = state["jobs"][prior["job"]]
        require(old["state"] not in ("queued", "running") or old["assignment"]["sha256"] != prior["assignment"],
                "ontology request already routed to active work")
        item.setdefault("priorRoutes", []).append(prior)
    item["route"] = route
    return item


def decision(state, actor, request_id, job, disposition, rationale, **publication):
    from assignments import nonempty

    require(actor == "agent/po" and nonempty(rationale), "requires PO disposition and rationale")
    item = state.get("ontologyChanges", {})[request_id]
    require(item.get("route") == dict(job=job["id"], assignment=job["assignment"]["sha256"]),
            "ontology publication requires the routed PO assignment")
    result = dict(actor=actor, disposition=disposition, rationale=rationale, **publication)
    require(item.setdefault("decision", result) == result, "ontology decision changed")
    return item


def protect_update(home, suite, state, actor, p, job, publication):
    path = publication["path"]
    if not is_ontology(path) or path not in state.get("publications", {}):
        require("ontologyChange" not in p, "ontology change requires a current published baseline")
        return
    previous = current(suite, state, path)
    require(publication["expected"] == previous["published"], "stale ontology publication")
    before, after = entries(previous["content"]), entries(publication["content"])
    changed = {key: old for key, old in before.items() if after.get(key) != old}
    added = after.keys() - before.keys()
    require(all(key not in after or after[key][0] > old[0] for key, old in changed.items()),
            "changed ontology entries require a fresh revision")
    request_id = p.get("ontologyChange")
    if request_id is not None:
        item = state.get("ontologyChanges", {})[request_id]
        entry = item["entry"]
        if item.get("operation") == "add":
            require_approved_domain(home, path, entry)
        exact_change = (not changed and added == {entry} if item.get("operation") == "add"
                        else set(changed) == {entry} and entry in after and not added)
        require(item["path"] == path and item["expected"] == previous["published"] and exact_change,
                "ontology approval differs from the addressed change")
        publication["ontologyChange"] = request_id
        publication["ontologyRationale"] = p.get("rationale")
        decision(state, actor, request_id, job, "approved", p.get("rationale"),
                 publication=p["id"], sha256=digest(publication["content"]))
    else:
        require(not any(item["path"] == path and item["entry"] in (changed.keys() | added) and "route" in item
                        and "decision" not in item for item in state.get("ontologyChanges", {}).values()),
                "link the routed ontology change to its PO decision")
    publication["invalidated"] = {f"{key}@{old[0]}": old[1] for key, old in changed.items()}


def published(state, proposal, publication_id):
    if request_id := proposal.get("ontologyChange"):
        item = state["ontologyChanges"][request_id]
        receipt = dict(id=publication_id, sha256=proposal["published"])
        require(item.setdefault("publication", receipt) == receipt, "ontology receipt changed")
    invalidate(state, proposal.get("invalidated", {}), publication_id, proposal["job"])


def remembered_inputs(assignment):
    requested = {key: value for key, value in assignment["scope"]["inputs"].items() if key.startswith("ontology/")}
    require(all(REFERENCE.fullmatch(ref) for ref in requested), "invalid ontology input reference")
    return requested


def remember(job, assignment):
    inputs = remembered_inputs(assignment)
    if inputs:
        job["ontologyInputs"] = inputs
    else:
        job.pop("ontologyInputs", None)
    if assignment.get("dependencies"):
        job["ontologyDependencies"] = sorted(assignment["dependencies"])
    else:
        job.pop("ontologyDependencies", None)
    job.pop("ontologyInvalidation", None)


def invalidate(state, changed, publication, publishing_job):
    if not changed:
        return
    latest = {}
    for job in state["jobs"].values():
        if "assignment" not in job or job["id"] == publishing_job:
            continue
        item = job["item"]
        if item not in latest or job["assignment"]["revision"] > latest[item]["assignment"]["revision"]:
            latest[item] = job
    affected = {key for key, job in latest.items()
                if any(changed.get(ref) == value for ref, value in job.get("ontologyInputs", {}).items())}
    while True:
        downstream = {key for key, job in latest.items()
                      if affected.intersection(job.get("ontologyDependencies", []))}
        if downstream <= affected:
            break
        affected.update(downstream)
    held = state.setdefault("ontologyInvalidations", {})
    for key in sorted(affected):
        job = latest[key]
        execution = job["assignment"]["execution"]
        held.setdefault(key, {}).setdefault(execution, dict(publication=publication, state=job["state"]))
        job.update(state="blocked", reason="ontology input invalidated, reconcile and reassign",
                   ontologyInvalidation=publication)


def check_inputs(suite, grant, state, assignment):
    requested = remembered_inputs(assignment)
    if not requested:
        return
    stale = {ref for proposal in state["proposals"].values() if proposal.get("published")
             for ref in proposal.get("invalidated", {})}
    require(not stale.intersection(requested), "ontology input invalidated, reconcile and reassign")
    actual = {}
    for path in state.get("publications", {}):
        if is_ontology(path) and grant["documents"].get(path) == "agent/po":
            for entry, (number, sha256) in entries(current(suite, state, path)["content"]).items():
                reference = f"{entry}@{number}"
                require(reference not in actual, "duplicate published ontology entry")
                actual[reference] = sha256
    require(all(actual.get(reference) == expected for reference, expected in requested.items()),
            "ontology assignment inputs differ from the current published entry revisions")


def check_execution(state, request):
    stale = state.get("ontologyInvalidations", {}).get(request["Item"], {})
    if stale:
        execution = request.get("Execution")
        require(execution and execution not in stale, "ontology input invalidated, reconcile and reassign")


def check_dependencies(home, suite, grant, state, dependencies):
    from delivery import execute

    stale = state.get("ontologyInvalidations", {})
    for item in sorted(stale.keys() & dependencies.keys()):
        record = execute(home, suite, grant, "read", {"address": "work/" + item})["result"]
        require(record and record["Revision"] == dependencies[item]
                and json.loads(record["Content"])["Change"]["Execution"] not in stale[item],
                "ontology prerequisite invalidated, reconcile and complete it again")
