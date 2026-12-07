"""Authorize a configured System Design revision against authenticated design decisions."""
from construction import hash_value, principal
from files import revision, target
from host import digest, encode, require
from qualify import read


APPROVERS = {
    "ea": ("agent/ea",),
    "ceo": ("agent/ceo",),
    "dual": ("agent/ceo", "agent/ea"),
}


def mandate(grant, actor, state, request):
    require("systemDesign" in grant and actor == "agent/ceo", "requires system design CEO authority")
    require(request.keys() == {"route", "rationale"} and isinstance(request["route"], str)
            and request["route"] in APPROVERS and isinstance(request["rationale"], str)
            and request["rationale"].strip(), "record the approval route and its rationale")
    mandates = state.setdefault("systemDesignMandates", [])
    if mandates and mandates[-1]["route"] == request["route"]:
        require(mandates[-1]["rationale"] == request["rationale"], "design mandate rationale changed")
        return mandates[-1]
    record = dict(request, actor=actor, reference=f"design-mandate/ceo@{len(mandates) + 1}")
    mandates.append(record)
    return record


def basis(home, suite, grant, state):
    require("systemDesign" in grant, "configure the authoritative system design")
    path = grant["systemDesign"]
    publication = state.get("publications", {}).get(path)
    proposal = state.get("proposals", {}).get(publication, {})
    sha256 = revision(target(suite, path))
    require(sha256 and proposal.get("owner") == "agent/sa" and proposal.get("path") == path
            and proposal.get("published") == sha256, "missing current Scribe-published system design")
    mandates = state.get("systemDesignMandates", [])
    direction = mandates[-1] if mandates else dict(route="ea", reference="design-mandate/default@1")
    delivery = read(target(home, "delivery.json"))
    return dict(path=path, publication=publication, sha256=sha256, mandate=direction,
                grantSha256=digest(encode(grant)), scopeSha256=revision(target(home, "scope.json")),
                ontologySha256=digest(encode(delivery["ontologies"])))


def submit(home, suite, grant, actor, state, request):
    require(actor == "agent/pm", "requires PM system design submission")
    require(request.keys() == {"publication", "contributors"} and isinstance(request["contributors"], list)
            and all(isinstance(author, str) and author in grant["operators"] for author in request["contributors"])
            and "agent/sa" in request["contributors"] and len(set(request["contributors"])) == len(request["contributors"]),
            "record the System Design author and contributor lineage")
    observed = basis(home, suite, grant, state)
    require(request["publication"] == observed["publication"], "system design publication changed")
    contributors = sorted({principal(grant, author) for author in request["contributors"]})
    approvers = APPROVERS[observed["mandate"]["route"]]
    principals = {principal(grant, reviewer) for reviewer in approvers}
    require(set(approvers) <= grant["operators"].keys() and len(principals) == len(approvers)
            and not principals.intersection(contributors), "system design requires independent designated approvers")
    reference = f"system-design/{digest(encode(observed))}@1"
    item = dict(reference=reference, basis=observed, contributors=contributors, approvers=list(approvers))
    submissions = state.setdefault("systemDesignSubmissions", {})
    require(submissions.setdefault(reference, item) == item, "system design submission lineage changed")
    return item


def current(home, suite, grant, state, reference):
    item = state.get("systemDesignSubmissions", {}).get(reference)
    require(item and item["basis"] == basis(home, suite, grant, state), "missing or stale system design submission")
    return item


def evidence_path(home, sha256):
    return target(home, "reviews/" + sha256)


def approval(home, state, item):
    votes = state.get("systemDesignVotes", {}).get(item["reference"], {})
    if not all(reviewer in votes and votes[reviewer]["outcome"] == "accepted"
               and revision(evidence_path(home, votes[reviewer]["evidenceSha256"])) == votes[reviewer]["evidenceSha256"]
               for reviewer in item["approvers"]):
        return None
    receipt = digest(encode(dict(design=item["reference"], votes=votes)))
    return f"design-approval/{receipt}@1"


def review(home, suite, grant, actor, state, request):
    require(request.keys() == {"design", "outcome", "evidenceSha256"} and isinstance(request["design"], str)
            and request["outcome"] in ("accepted", "rejected") and hash_value(request["evidenceSha256"]),
            "record a decision on the exact design revision and review evidence")
    item = current(home, suite, grant, state, request["design"])
    require(actor in item["approvers"], "requires a designated system design approver")
    require(principal(grant, actor) not in item["contributors"], "system design contributors cannot approve")
    require(revision(evidence_path(home, request["evidenceSha256"])) == request["evidenceSha256"],
            "system design review evidence is missing or changed")
    vote = dict(request, actor=actor)
    votes = state.setdefault("systemDesignVotes", {}).setdefault(item["reference"], {})
    require(votes.setdefault(actor, vote) == vote, "system design decision is immutable")
    return dict(vote, approval=approval(home, state, item))


def require_approved(home, suite, grant, state):
    delivery = read(target(home, "delivery.json"))
    item = current(home, suite, grant, state, delivery["systemDesign"])
    receipt = approval(home, state, item)
    require(receipt and receipt == delivery["designApproval"], "resolve all current system design approvals")
