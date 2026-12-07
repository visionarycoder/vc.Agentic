"""Resolve independent clone findings and the authorities that dispose of them."""
import json
from pathlib import Path
import sys

import assignments
from construction import hash_value, named, principal
from files import revision, target
from host import digest, encode, require
from provenance import candidate, independent
from scan_duplicates import source_lines


COVERAGE = {"production", "tests", "infrastructure", "generated"}


def duplicate_analyzer():
    return [sys.executable, str(Path(__file__).with_name("scan_duplicates.py").resolve())]


def analyzer_fingerprint(command):
    expected = duplicate_analyzer()
    require(command == expected, "use the packaged duplicate analyzer")
    analyzer = Path(expected[1]).resolve()
    bundle = analyzer.parent
    sources = sorted(bundle.glob("*.py"))
    require(analyzer in sources and all(path.resolve().parent == bundle for path in sources),
            "missing or invalid packaged duplicate analyzer")
    scripts = Path(__file__).resolve().parents[1] / ".agents/skills/harness-qualification/scripts"
    checker = scripts / "qualify.py"
    helpers = sorted(scripts.glob("*.py"))
    require(checker in helpers and all(path.resolve().parent == scripts for path in helpers),
            "missing or invalid qualification helper")
    interpreter = revision(Path(expected[0]).resolve())
    modules = {path.name: revision(path) for path in sources}
    qualification = {path.name: revision(path) for path in helpers}
    require(interpreter and all(modules.values()) and all(qualification.values()),
            "missing duplicate analyzer executable or module")
    return digest(encode(dict(command=expected, interpreter=interpreter, modules=modules, qualification=qualification)))


def parse_report(raw, suite):
    def unique(keys):
        result = dict(keys)
        require(len(result) == len(keys), "duplicate field in analyzer report")
        return result

    report = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(report, dict) and report.keys() == {
        "schemaVersion", "complete", "coverage", "limitations", "scannedFiles", "skippedFiles", "findings"
    } and type(report["schemaVersion"]) is int and report["schemaVersion"] == 1 and report["complete"] is True,
            "complete duplicate analyzer report required")
    require(isinstance(report["coverage"], list) and len(report["coverage"]) == len(COVERAGE)
            and all(name in report["coverage"] for name in COVERAGE)
            and isinstance(report["limitations"], list) and all(assignments.nonempty(x) for x in report["limitations"])
            and type(report["scannedFiles"]) is int and report["scannedFiles"] >= 0
            and isinstance(report["skippedFiles"], dict)
            and all(assignments.nonempty(reason) and target(suite, path).is_file()
                    for path, reason in report["skippedFiles"].items()), "missing or invalid analyzer coverage")
    findings = report["findings"]
    require(isinstance(findings, dict) and (not findings or report["scannedFiles"] > 0),
            "invalid duplicate finding inventory")
    source_ends = {}
    for key, locations in findings.items():
        require(hash_value(key) and isinstance(locations, list) and len(locations) >= 2,
                "duplicate finding requires two distinct source occurrences")
        observed = set()
        for source in locations:
            require(isinstance(source, dict) and source.keys() == {"path", "line", "endLine"}
                    and type(source["line"]) is int and type(source["endLine"]) is int
                    and 1 <= source["line"] <= source["endLine"],
                    "invalid duplicate source occurrence")
            name = source["path"]
            if name not in source_ends:
                path = target(suite, name)
                rows = source_lines(path.read_bytes()) if path.is_file() else None
                require(rows, "duplicate occurrence outside the frozen source")
                source_ends[name] = rows[-1][0]
            require(source["endLine"] <= source_ends[name], "duplicate occurrence outside the frozen source")
            observed.add((source["path"], source["line"], source["endLine"]))
        require(len(observed) == len(locations), "duplicate occurrence repeated")
    return report


def capture(home, suite, grant, actor, state, request, decision):
    require(request.keys() == {"id"} and named(request["id"]) and actor == "agent/observer",
            "independent observer and exact duplicate run ID required")
    run = state.get("verificationRuns", {}).get(request["id"])
    job = state["jobs"].get(request["id"])
    require(run and job and job.get("verification") and job["state"] == "submitted" and job["evidence"] == decision
            and job["generation"] == state["generation"] and run["execution"] == job["assignment"]["execution"]
            and run["exitCode"] == 0 and run["observer"] == actor and run.get("analyzerSha256"),
            "resolve a submitted successful independent duplicate run")
    tool = analyzer_fingerprint(run["command"])
    require(run["analyzerSha256"] == tool, "duplicate analyzer changed")
    item = candidate(suite, state, run["candidate"], decision)
    require(run["sha256"] == item["sha256"], "duplicate run belongs to different candidate bytes")
    independent(grant, item, job["to"], actor, "agent/ta")
    artifact = target(home, "verification/" + request["id"] + ".log")
    raw = artifact.read_bytes()
    require(digest(raw) == run["outputSha256"], "duplicate report is missing or changed")
    report = parse_report(raw, suite)
    scan = dict(report, candidate=item["reference"], candidateSha256=item["sha256"],
                comparisonSha256=item["sha256"], toolSha256=tool, command=run["command"], id=request["id"],
                execution=run["execution"], resultSha256=run["resultSha256"], reportSha256=run["outputSha256"],
                observer=actor, analyzer=job["to"], generation=state["generation"], decision=decision)
    reference = "duplicate-scan/" + digest(encode(scan)) + "@1"
    scan["reference"] = reference
    scans = state.setdefault("duplicateScans", {})
    current = state.setdefault("currentDuplicateScans", {})
    if reference in scans:
        require(scans[reference] == scan and current[scan["candidate"]] == reference, "superseded duplicate scan")
    else:
        scans[reference] = scan
        current[scan["candidate"]] = reference
    return scan


def current_scan(home, suite, grant, state, reference, decision):
    scan = state.get("duplicateScans", {}).get(reference)
    require(scan and state.get("currentDuplicateScans", {}).get(scan["candidate"]) == reference
            and scan["generation"] == state["generation"] and scan["decision"] == decision,
            "current independent duplicate scan required")
    item = candidate(suite, state, scan["candidate"], decision)
    require(scan["candidateSha256"] == scan["comparisonSha256"] == item["sha256"],
            "duplicate scan differs from the frozen comparison")
    independent(grant, item, scan["analyzer"], scan["observer"], "agent/ta")
    require(scan["toolSha256"] == analyzer_fingerprint(scan["command"]), "duplicate analyzer changed")
    require(revision(target(home, "verification/" + scan["id"] + ".log")) == scan["reportSha256"],
            "duplicate report is missing or changed")
    return scan, item


def clone_architect(grant):
    actor = grant.get("cloneArchitect", "agent/aa/ifx")
    require(assignments.architect_component(actor) and actor in grant["operators"],
            "register the exact suite-local IFX AA")
    return actor


def components(value):
    return (isinstance(value, list) and bool(value)
            and all(assignments.matches(assignments.COMPONENT, x) for x in value) and len(set(value)) == len(value))


def review(home, suite, grant, actor, state, request, decision):
    common = {"scan", "finding", "outcome", "rationale"}
    outcomes = {"dismissed": set(), "local": {"component", "work"}, "proposed": {"components"}}
    outcome = request.get("outcome")
    require(outcome in outcomes and request.keys() == common | outcomes[outcome]
            and assignments.nonempty(request["rationale"]), "expected exact finding and reasoned IFX disposition")
    require(actor == clone_architect(grant), "requires the suite-local IFX AA")
    scan, item = current_scan(home, suite, grant, state, request["scan"], decision)
    independent(grant, item, actor, scan["observer"], scan["analyzer"])
    require(request["finding"] in scan["findings"], "finding is outside the independent scan")
    if outcome == "proposed":
        require(components(request["components"]), "name the affected proposal components")
    if outcome == "local":
        require(assignments.matches(assignments.COMPONENT, request["component"])
                and "agent/aa/" + request["component"] in grant["operators"]
                and assignments.matches(assignments.REFERENCE, request["work"]),
                "local disposition requires its component AA and corrective work")
    entry = dict(request, actor=actor)
    reference = ("duplicate-proposal/" if outcome == "proposed" else "duplicate-review/") + digest(encode(entry)) + "@1"
    entry["reference"] = reference
    reviews = state.setdefault("duplicateReviews", {}).setdefault(scan["reference"], {})
    require(reviews.setdefault(request["finding"], entry) == entry, "duplicate finding already decided")
    if outcome == "proposed":
        state.setdefault("duplicateProposals", {})[reference] = dict(scan=scan["reference"], finding=request["finding"])
    return entry


def decide(home, suite, grant, actor, state, request, decision):
    require(actor == "agent/sa", "requires SA")
    outcome = request.get("outcome")
    fields = {"proposal", "outcome", "rationale"}
    extra = {"components", "dependencies", "migration", "design"}
    require(outcome in ("approved", "rejected") and request.keys() == fields | (extra if outcome == "approved" else set())
            and assignments.nonempty(request["rationale"]), "expected exact proposal and reasoned SA decision")
    pointer = state.get("duplicateProposals", {}).get(request["proposal"])
    require(pointer, "missing IFX AA proposal")
    scan, item = current_scan(home, suite, grant, state, pointer["scan"], decision)
    proposal = state["duplicateReviews"][pointer["scan"]][pointer["finding"]]
    require(proposal["reference"] == request["proposal"] and proposal["actor"] == clone_architect(grant),
            "proposal does not match the IFX disposition")
    independent(grant, item, actor, proposal["actor"], scan["observer"], scan["analyzer"])
    if outcome == "approved":
        require(components(request["components"]) and set(request["components"]) <= set(proposal["components"])
                and isinstance(request["dependencies"], list)
                and all(assignments.matches(assignments.REFERENCE, x) for x in request["dependencies"])
                and assignments.nonempty(request["migration"]) and assignments.nonempty(request["design"]),
                "SA decision must record affected proposal scope, dependencies, migration and design disposition")
    entry = dict(request, actor=actor, scan=pointer["scan"], finding=pointer["finding"])
    entry["reference"] = "duplicate-decision/" + digest(encode(entry)) + "@1"
    saved = state.setdefault("duplicateDecisions", {}).setdefault(request["proposal"], entry)
    require(saved == entry, "duplicate proposal already decided")
    return saved


def resolved(home, suite, grant, state, reference, candidate_reference, decision):
    scan, item = current_scan(home, suite, grant, state, reference, decision)
    require(scan["candidate"] == candidate_reference, "duplicate scan belongs to another candidate")
    reviews = state.get("duplicateReviews", {}).get(scan["reference"], {})
    require(reviews.keys() == scan["findings"].keys(), "resolve every independent duplicate finding")
    confirmed = set()
    for key, review_record in reviews.items():
        require(review_record["actor"] == clone_architect(grant), "duplicate review authority changed")
        if review_record["outcome"] == "proposed":
            decision_record = state.get("duplicateDecisions", {}).get(review_record["reference"])
            require(decision_record and decision_record["actor"] == "agent/sa", "SA duplicate proposal decision required")
            independent(grant, item, review_record["actor"], decision_record["actor"], scan["observer"], scan["analyzer"])
            confirmed.add(key)
        elif review_record["outcome"] == "local":
            confirmed.add(key)
    if confirmed:
        from debt import resolved_findings
        resolved_findings(home, state, item, required=confirmed)
    return scan
