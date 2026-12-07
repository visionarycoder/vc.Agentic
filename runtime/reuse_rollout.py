"""Govern suite-local IFX availability, guidance and per-consumer migration."""
import json
import re

import assignments
from clone_review import clone_architect
from construction import hash_value
from delivery import execute
from files import revision, target
from host import digest, encode, require
from provenance import independent


DECISION_PREFIX = "duplicate-decision/"
TICKET_PREFIX = "reuse-ticket/"


def receipt(kind, record):
    sha256 = digest(encode(record))
    return dict(record, sha256=sha256, reference=f"{kind}/{sha256}@1")


def historical_decision(state, reference):
    decision = next((item for item in state.get("duplicateDecisions", {}).values()
                     if item["reference"] == reference), None)
    require(decision and decision["actor"] == "agent/sa" and decision["outcome"] == "approved",
            "resolve the exact approved SA reuse decision")
    return decision


def completion(home, suite, grant, state, item, expected_revision, expected_digest):
    require(assignments.matches(assignments.COMPONENT, item) and type(expected_revision) is int
            and expected_revision > 0 and hash_value(expected_digest), "expected exact completed work revision and digest")
    record = execute(home, suite, grant, "read", {"address": "work/" + item})["result"]
    require(record and record["Revision"] == expected_revision and record["Sha256"] == expected_digest,
            "work completion is missing or changed")
    entry = json.loads(record["Content"])
    change, control = entry["Change"], entry["Control"]
    require(change["Item"] == item and change["Kind"] == "implementation" and change["Target"] == "Completed",
            "complete the authorized implementation work first")
    results = control["Receipts"]
    candidate = state.get("candidates", {}).get(results.get("candidate"))
    verification = state.get("verificationApprovals", {}).get(results.get("independentVerification"))
    require(candidate and verification and candidate["item"] == item
            and verification["candidate"] == candidate["reference"]
            and verification["approval"] == results.get("approvals")
            and control["Generation"] == f"pm@{candidate['generation']}"
            and verification["generation"] == candidate["generation"], "independent work acceptance is missing")
    run = state.get("verificationRuns", {}).get(verification["id"])
    require(run and run["exitCode"] == 0 and run["candidate"] == candidate["reference"]
            and run["sha256"] == candidate["sha256"] and run["resultSha256"] == verification["resultSha256"]
            and revision(target(home, "verification/" + verification["id"] + ".log")) == run["outputSha256"],
            "independent work verification is missing or changed")
    history = execute(home, suite, grant, "history", {"address": "work/" + item})["result"]
    assigned = next((json.loads(v["Content"]) for v in history if v["Revision"] == entry["AssignedRevision"]), None)
    require(assigned and assigned["Change"]["Target"] == "Assigned"
            and assigned["Change"]["Execution"] == change["Execution"]
            and assigned["Control"]["Worker"] == control["Worker"], "approved work assignment is missing")
    effects = {effect["path"]: effect["sha256"] for effect in state.get("sourceEffects", {}).values()
               if effect.get("item") == item and effect["execution"] == change["Execution"]
               and effect["state"] == "applied"}
    require(effects, "authorized work effects are missing")
    return dict(candidate=candidate, verification=verification["reference"],
                scope=assigned["Control"]["Assignment"], dependencies=change["Dependencies"], effects=effects)


def check_effect(suite, path, expected):
    require(revision(target(suite, path)) == expected, "authorized work effect changed: " + path)


def publish(home, suite, grant, state, request):
    require(request.keys() == {"decision", "item", "revision", "sha256", "path", "capability"}
            and isinstance(request["capability"], str)
            and re.fullmatch(rf"surface/ifx/{assignments.COMPONENT}@[1-9][0-9]*", request["capability"])
            and isinstance(request["path"], str) and request["path"].startswith("src/ifx/"),
            "expected an exact suite-local IFX capability and completed producer")
    decision = historical_decision(state, request["decision"])
    finished = completion(home, suite, grant, state, request["item"], request["revision"], request["sha256"])
    require(state.get("reuseExtractions", {}).get(request["item"]) == decision["reference"]
            and finished["scope"].get("component") == assignments.architect_component(clone_architect(grant))
            and finished["scope"]["inputs"].get(decision["reference"]) == digest(encode(decision)),
            "IFX producer assignment does not bind the approved SA decision")
    artifact = finished["effects"].get(request["path"])
    require(hash_value(artifact), "capability must be an applied IFX producer artifact")
    check_effect(suite, request["path"], artifact)
    address, _, version = request["capability"].rpartition("@")
    data = receipt("reuse-publication", dict(decision=decision["reference"], item=request["item"],
                   revision=request["revision"], workSha256=request["sha256"], capability=request["capability"],
                   address=address, version=int(version), path=request["path"], artifactSha256=artifact,
                   candidate=finished["candidate"]["reference"], verification=finished["verification"]))
    publications = state.setdefault("reusePublications", {})
    surface = state.setdefault("reuseSurface", {})
    by_decision = state.setdefault("reusePublicationByDecision", {})
    prior = publications.get(surface.get(address))
    original = publications.get(by_decision.get(decision["reference"]))
    if data["reference"] in publications:
        require(prior == data == original, "superseded IFX capability publication")
        return data
    require((original is None or original["address"] == address)
            and data["version"] == (prior["version"] + 1 if prior else 1), "IFX Surface Area revision conflict")
    publications[data["reference"]] = data
    surface[address] = by_decision[decision["reference"]] = data["reference"]
    return data


def publication(home, suite, grant, state, reference):
    published = state.get("reusePublications", {}).get(reference)
    require(published and state.get("reuseSurface", {}).get(published["address"]) == reference
            and state.get("reusePublicationByDecision", {}).get(published["decision"]) == reference,
            "current IFX Surface Area publication required")
    finished = completion(home, suite, grant, state, published["item"], published["revision"], published["workSha256"])
    require(finished["candidate"]["reference"] == published["candidate"]
            and finished["verification"] == published["verification"]
            and finished["effects"].get(published["path"]) == published["artifactSha256"],
            "IFX availability differs from its verified producer")
    check_effect(suite, published["path"], published["artifactSha256"])
    return published, finished["candidate"]


def read_surface(home, suite, grant, state, request):
    require(request.keys() == {"address"}, "expected the authoritative IFX Surface Area address")
    reference = state.get("reuseSurface", {}).get(request["address"])
    published, _ = publication(home, suite, grant, state, reference)
    observed = state.get("reuseAvailability", {}).get(reference)
    return dict(published, availability=observed["reference"] if observed else None)


def observe_publication(home, suite, grant, actor, state, request):
    require(request.keys() == {"publication"} and actor == "agent/observer",
            "independent observer and IFX publication required")
    published, candidate = publication(home, suite, grant, state, request["publication"])
    independent(grant, candidate, actor, "agent/scribe")
    result = receipt("reuse-availability", dict(publication=published["reference"], surface=published["capability"],
                     artifactSha256=published["artifactSha256"], observer=actor))
    observations = state.setdefault("reuseAvailability", {})
    require(observations.setdefault(published["reference"], result) == result, "IFX availability observation changed")
    return result


def guide(home, suite, grant, actor, state, request):
    require(actor == "agent/sa" and request.keys() == {"publication", "availability", "guidance"}
            and assignments.nonempty(request["guidance"]), "SA guidance requires independently observed IFX availability")
    published, candidate = publication(home, suite, grant, state, request["publication"])
    observed = state.get("reuseAvailability", {}).get(published["reference"])
    require(observed and observed["reference"] == request["availability"], "independently observed IFX availability required")
    independent(grant, candidate, actor, observed["observer"], "agent/scribe")
    decision = historical_decision(state, published["decision"])
    recipients = ["agent/aa/" + component for component in decision["components"]]
    require(all(recipient in grant["operators"] for recipient in recipients), "register the exact approved consumer AAs")
    item = receipt("reuse-guidance", dict(request, actor=actor, decision=decision["reference"],
                   components=decision["components"], recipients=recipients))
    by_publication = state.setdefault("reuseGuidanceByPublication", {})
    require(by_publication.setdefault(published["reference"], item["reference"]) == item["reference"],
            "SA migration guidance is already recorded")
    state.setdefault("reuseGuidance", {})[item["reference"]] = item
    return item


def resolve_guidance(home, suite, grant, state, reference):
    recorded = state.get("reuseGuidance", {}).get(reference)
    require(recorded, "current SA migration guidance required")
    published, _ = publication(home, suite, grant, state, recorded["publication"])
    current = state.get("reuseGuidanceByPublication", {}).get(published["reference"])
    observed = state.get("reuseAvailability", {}).get(published["reference"])
    decision = historical_decision(state, published["decision"])
    require(current == reference and observed and observed["reference"] == recorded["availability"]
            and recorded["components"] == decision["components"], "superseded SA migration guidance")
    return recorded, published


def issue(home, suite, grant, actor, state, request):
    require(actor == "agent/pm" and request.keys() == {"guidance", "component", "item"}
            and assignments.matches(assignments.COMPONENT, request["item"]), "PM, exact guidance and work item required")
    guidance, published = resolve_guidance(home, suite, grant, state, request["guidance"])
    require(request["component"] in guidance["components"] and request["item"] != published["item"],
            "consumer is outside the approved SA migration scope")
    item = receipt("reuse-ticket", dict(request, publication=published["reference"], decision=guidance["decision"],
                   producer=published["item"], producerRevision=published["revision"]))
    by_item = state.setdefault("reuseTicketByItem", {})
    by_guidance = state.setdefault("reuseTicketsByGuidance", {}).setdefault(guidance["reference"], {})
    require(by_item.get(request["item"], item["reference"]) == item["reference"]
            and by_guidance.get(request["component"], item["reference"]) == item["reference"],
            "reuse migration ticket already binds this work item or component")
    if request["item"] not in by_item:
        current = execute(home, suite, grant, "read", {"address": "work/" + request["item"]})["result"]
        require(request["item"] not in state.get("reuseExtractions", {})
                and (not current or json.loads(current["Content"])["Change"]["Target"] in ("Requested", "Defined")),
                "migration ticket requires an unassigned work item")
    by_item[request["item"]] = by_guidance[request["component"]] = item["reference"]
    state.setdefault("reuseTickets", {})[item["reference"]] = item
    return item


def check_ticket(scope, dependencies, ticket):
    require(scope.get("component") == ticket["component"]
            and scope["inputs"].get(ticket["reference"]) == ticket["sha256"]
            and dependencies.get(ticket["producer"]) == ticket["producerRevision"],
            "migration assignment differs from its approved ticket and IFX prerequisite")


def check_assignment(home, suite, grant, state, assignment):
    scope, item = assignment["scope"], assignment["item"]
    extractions = state.get("reuseExtractions", {})
    decisions = [key for key in scope["inputs"] if key.startswith(DECISION_PREFIX)]
    if assignment["kind"] == "implementation" and (decisions or item in extractions):
        require(len(decisions) == 1 and scope.get("component") == assignments.architect_component(clone_architect(grant)),
                "IFX extraction requires its scoped SA decision")
        decision = historical_decision(state, decisions[0])
        require(scope["inputs"][decision["reference"]] == digest(encode(decision)),
                "IFX assignment evidence differs from the exact SA decision")
        require(state.setdefault("reuseExtractions", {}).setdefault(item, decision["reference"]) == decision["reference"],
                "IFX extraction already binds a different SA decision")
    dependencies = assignment.get("dependencies", {})
    related = set(dependencies) & extractions.keys()
    ticket_ref = state.get("reuseTicketByItem", {}).get(item)
    attached = {key for key in scope["inputs"] if key.startswith(TICKET_PREFIX)}
    if ticket_ref:
        ticket = state["reuseTickets"][ticket_ref]
        resolve_guidance(home, suite, grant, state, ticket["guidance"])
        require(assignment["kind"] == "implementation" and attached == {ticket_ref},
                "expected the current approved migration ticket")
        check_ticket(scope, dependencies, ticket)
        related.discard(ticket["producer"])
    else:
        require(not attached, "unregistered reuse migration ticket")
    for producer in related:
        _, published = current_rollout(home, suite, grant, state, producer,
                                       "approved migration tickets govern dependent work until rollout reconciliation")
        require(published["revision"] == dependencies[producer], "dependency differs from the rollout producer revision")


def observed_migration(home, suite, grant, state, ticket, actor, work_revision, work_digest):
    finished = completion(home, suite, grant, state, ticket["item"], work_revision, work_digest)
    check_ticket(finished["scope"], finished["dependencies"], ticket)
    independent(grant, finished["candidate"], actor, "agent/scribe")
    for path, sha256 in finished["effects"].items():
        check_effect(suite, path, sha256)
    return receipt("reuse-migration", dict(ticket=ticket["reference"], component=ticket["component"],
                   item=ticket["item"], revision=work_revision, workSha256=work_digest,
                   publication=ticket["publication"], verification=finished["verification"], observer=actor))


def record_migration(home, suite, grant, actor, state, request):
    require(actor == "agent/observer" and request.keys() == {"ticket", "revision", "sha256"},
            "independent observer and exact migration completion required")
    ticket = state.get("reuseTickets", {}).get(request["ticket"])
    require(ticket, "current migration ticket required")
    resolve_guidance(home, suite, grant, state, ticket["guidance"])
    outcome = observed_migration(home, suite, grant, state, ticket, actor, request["revision"], request["sha256"])
    outcomes = state.setdefault("reuseMigrations", {})
    require(outcomes.setdefault(ticket["reference"], outcome) == outcome, "migration outcome already recorded")
    return outcome


def check_migration_completion(home, suite, grant, state, item):
    ticket_ref = state.get("reuseTicketByItem", {}).get(item)
    if ticket_ref:
        resolve_guidance(home, suite, grant, state, state["reuseTickets"][ticket_ref]["guidance"])


def reconciled_rollout(home, suite, grant, state, guidance, published):
    tickets = state.get("reuseTicketsByGuidance", {}).get(guidance["reference"], {})
    require(tickets.keys() == set(guidance["components"]), "issue tickets for the exact approved consumer set")
    outcomes = {}
    for component, reference in tickets.items():
        outcome = state.get("reuseMigrations", {}).get(reference)
        require(outcome and outcome["component"] == component, "independent migration required for " + component)
        ticket = state["reuseTickets"][reference]
        require(ticket["guidance"] == guidance["reference"] and ticket["component"] == component
                and ticket["publication"] == published["reference"], "migration ticket does not match current guidance")
        fresh = observed_migration(home, suite, grant, state, ticket, outcome["observer"],
                                   outcome["revision"], outcome["workSha256"])
        require(fresh == outcome, "migration outcome changed")
        outcomes[component] = fresh["reference"]
    return receipt("reuse-rollout", dict(guidance=guidance["reference"], publication=published["reference"],
                   outcomes=outcomes))


def close(home, suite, grant, state, request):
    require(request.keys() == {"guidance"}, "expected SA guidance for rollout reconciliation")
    guidance, published = resolve_guidance(home, suite, grant, state, request["guidance"])
    item = reconciled_rollout(home, suite, grant, state, guidance, published)
    closed = state.setdefault("closedReuseRollouts", {})
    require(closed.setdefault(guidance["reference"], item) == item, "rollout reconciliation changed")
    return item


def current_rollout(home, suite, grant, state, producer, missing_reason):
    decision = state["reuseExtractions"][producer]
    reference = state.get("reusePublicationByDecision", {}).get(decision)
    guidance_ref = state.get("reuseGuidanceByPublication", {}).get(reference)
    saved = state.get("closedReuseRollouts", {}).get(guidance_ref)
    require(saved, missing_reason)
    guidance, published = resolve_guidance(home, suite, grant, state, guidance_ref)
    require(published["item"] == producer, "rollout belongs to a different IFX producer")
    current = reconciled_rollout(home, suite, grant, state, guidance, published)
    require(current == saved, "rollout reconciliation changed")
    return current, published


def increment_rollouts(home, suite, grant, state, completions):
    extractions = state.get("reuseExtractions", {})
    rollouts = {}
    for producer in sorted(completions.keys() & extractions.keys()):
        current, published = current_rollout(home, suite, grant, state, producer,
                                             "Scribe rollout reconciliation required for increment work: " + producer)
        require(published["workSha256"] == completions[producer],
                "rollout does not match the increment's producer completion: " + producer)
        rollouts[producer] = current["reference"]
    return rollouts
