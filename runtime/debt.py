"""Keep independently observed debt and exact deferrals on the protected closure path."""
import json
from construction import hash_value, named, principal
from files import revision, target
from host import digest, encode, require
from provenance import accepted, candidate
from qualify import read


def scan(home, suite, grant, state, request, decision):
    require(request.keys() == {"candidate", "sha256"} and hash_value(request["sha256"]),
            "expected candidate and exact duplicate scan digest")
    item = candidate(suite, state, request["candidate"], decision)
    require(principal(grant, "agent/auditor") not in item["contributors"], "independent audit required")
    path = target(home, "debt/" + request["sha256"] + ".json")
    require(revision(path) == request["sha256"], "missing or changed debt scan")
    report = read(path)
    require(report.keys() == {"candidate", "findings"} and report["candidate"] == item["reference"]
            and isinstance(report["findings"], dict), "debt scan belongs to another candidate")
    for key, finding in report["findings"].items():
        require(named(key) and finding.keys() == {"priority", "state", "evidence"}
                and finding["priority"] in ("P0", "P1", "P2", "P3")
                and finding["state"] in ("open", "resolved", "backlog")
                and (finding["state"] != "backlog" or finding["priority"] == "P3")
                and hash_value(finding["evidence"])
                and revision(target(home, "debt/" + finding["evidence"])) == finding["evidence"],
                "debt finding requires priority, disposition and preserved evidence")
    audit = dict(sha256=request["sha256"], findings=report["findings"], generation=state["generation"])
    prior = state.setdefault("debtAudits", {}).setdefault(item["reference"], audit)
    require(audit == prior, "candidate scan already recorded")
    return {"sha256": audit["sha256"]}


def justify(suite, grant, state, request, decision):
    require(request.keys() == {"candidate", "finding", "risk", "owner", "followUp", "dueIncrement", "rationale"}
            and all(isinstance(value, str) and value.strip() for value in request.values()),
            "a deferral requires an exact finding, owner, risk, follow-up, due increment and rationale")
    item = candidate(suite, state, request["candidate"], decision)
    audit = state["debtAudits"][item["reference"]]
    finding = audit["findings"][request["finding"]]
    require(finding["priority"] in ("P1", "P2") and finding["state"] == "open",
            "only an open P1 or P2 may be deferred")
    require(request["owner"] in grant["operators"], "assign the follow-up to a registered owner")
    data = dict(request, auditSha256=audit["sha256"])
    key = digest(encode(data))
    state.setdefault("debtJustifications", {})[key] = data
    return {"sha256": key}


def defer(suite, grant, state, request, decision):
    require(request.keys() == {"sha256"}, "expected the architect's exact justification digest")
    data = state["debtJustifications"][request["sha256"]]
    candidate(suite, state, data["candidate"], decision)
    require(principal(grant, "agent/ceo") != principal(grant, "agent/sa"),
            "architecture rationale and CEO deferral require separate authorities")
    item = state.setdefault("debtDeferrals", {}).setdefault(data["candidate"], {})
    require(item.setdefault(data["finding"], request["sha256"]) == request["sha256"], "deferral already decided")
    return {"sha256": request["sha256"]}


def resolved_findings(home, state, item, *, required=None, sha256=None):
    audit = state.get("debtAudits", {}).get(item["reference"])
    require(audit and (sha256 is None or audit["sha256"] == sha256)
            and audit["generation"] == item["generation"]
            and revision(target(home, "debt/" + audit["sha256"] + ".json")) == audit["sha256"],
            "missing or stale independent debt scan")
    findings = audit["findings"]
    if required is not None:
        require(all(key in findings and findings[key]["priority"] in ("P0", "P1") for key in required),
                "confirmed duplication requires tracked P0 or P1 debt")
    deferrals = state.get("debtDeferrals", {}).get(item["reference"], {})
    for key in findings if required is None else sorted(required):
        finding = findings[key]
        require(revision(target(home, "debt/" + finding["evidence"])) == finding["evidence"],
                "debt finding evidence changed: " + key)
        require(finding["state"] == "resolved" or
                (finding["priority"] in ("P1", "P2") and key in deferrals) or
                (finding["state"] == "backlog" and finding["priority"] == "P3"),
                "unresolved " + finding["priority"] + " debt: " + key)
    return deferrals


def approval(home, suite, grant, state, request, decision):
    require(request.keys() == {"id", "candidate", "independentVerification", "approvals", "scanSha256"}
            and named(request["id"]), "expected item, candidate, verification, approval and debt scan")
    item = candidate(suite, state, request["candidate"], decision)
    accepted(home, suite, state, item["item"], request, decision)
    from clone_review import resolved
    scan_ref = state.get("currentDuplicateScans", {}).get(item["reference"])
    resolved(home, suite, grant, state, scan_ref, item["reference"], decision)
    deferrals = resolved_findings(home, state, item, sha256=request["scanSha256"])
    from delivery import execute
    items = grant.get("increments", {}).get(request["id"])
    require(isinstance(items, list) and item["item"] in items and all(named(key) for key in items)
            and len(set(items)) == len(items), "increment closure requires the approved work inventory")
    completions = {}
    for key in items:
        record = execute(home, suite, grant, "read", {"address": "work/" + key})["result"]
        require(record, "missing work completion: " + key)
        entry = json.loads(record["Content"])
        require(entry["Change"]["Target"] == "Completed", "finish the Scribe work lifecycle: " + key)
        if key == item["item"]:
            require(entry["Control"]["Receipts"]["candidate"] == item["reference"],
                    "Scribe completion does not match candidate")
        completions[key] = record["Sha256"]
    receipt = dict(request, generation=state["generation"], duplicateScan=scan_ref,
                   deferrals=deferrals, completions=completions)
    from reuse_rollout import increment_rollouts
    rollouts = increment_rollouts(home, suite, grant, state, completions)
    if rollouts:
        receipt["reuseRollouts"] = rollouts
    return receipt


def request_closure(home, suite, grant, state, request, decision):
    receipt = approval(home, suite, grant, state, request, decision)
    key = digest(encode(receipt))
    state.setdefault("closureRequests", {}).setdefault(key, request)
    return {"sha256": key}


def close(home, suite, grant, state, request, decision):
    require(request.keys() == {"sha256"}, "expected PM closure request digest")
    approved = state["closureRequests"][request["sha256"]]
    receipt = approval(home, suite, grant, state, approved, decision)
    require(digest(encode(receipt)) == request["sha256"], "PM closure decision is stale")
    require(state.setdefault("incrementClosures", {}).setdefault(approved["id"], receipt) == receipt,
            "conflicting increment closure")
    return receipt
