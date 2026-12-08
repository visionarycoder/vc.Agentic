"""Bind the existing harness checker and delivery validator to protected suite records."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess

checker = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                             ".agents/skills/harness-qualification/scripts/qualify.py"))
require = checker["require"]


class OntologyPrerequisitePending(ValueError):
    """The assignment needs a current published ontology and approved scope."""


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=checker["unique_object"])


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def context(home, suite, grant):
    folder = home / "qualification"
    args = argparse.Namespace(governance=Path(grant["governance"]), policy=None,
                              baseline=folder / "baseline.json", report=folder / "report.json",
                              receipts=folder / "receipts")
    require(args.governance.is_absolute() and not args.governance.resolve().is_relative_to(suite), "Use the protected Governance installation")
    baseline, expected = checker["prepare"](args)
    revision = read(suite / "framework-lock.json")["repositories"]["governance"]["revision"]
    require(baseline["suite"] == grant["suiteId"] == read(suite / "framework.json")["suiteId"]
            and baseline["governanceRevision"] == revision
            and baseline["harnessRevision"] == grant["harnessRevision"],
            "Qualification does not match the active suite, harness and Governance revision")
    return args, baseline, expected


def evidence(home, suite, grant, prepare=False):
    args, baseline, expected = context(home, suite, grant)
    if prepare:
        with args.report.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(expected, indent=2, ensure_ascii=False) + "\n")
    else:
        checker["check"](args, baseline, expected)
    return {"cases": len(expected["cases"]), "reportSha256": digest(args.report)}


def verify(home, suite, grant, gate="ready", publications=None, *, continuation=None):
    report = evidence(home, suite, grant)
    decision = read(home / "pm.json")
    require(gate in ("ready", "design", "planned") and decision["gate"] in
            (("planned",) if gate == "planned" else ("ready", "planned")),
            "PM has not approved the requested gate")
    scope, delivery = home / "scope.json", home / "delivery.json"
    validator = Path(grant["validator"])
    require(validator.is_absolute() and not validator.resolve().is_relative_to(suite), "Use the protected validator")
    paths = dict(grant=home / "grant.json", lock=suite / "framework-lock.json",
                 configuration=suite / "framework.json", delivery=delivery, validator=validator)
    expected = {key + "Sha256": digest(path) for key, path in paths.items()}
    require(decision == dict(actor="agent/pm", decision="approved", gate=decision["gate"],
                             reportSha256=report["reportSha256"], **expected),
            "Missing or stale PM decision")
    baseline = read(scope)
    require(baseline["suite"] == grant["suiteId"] and baseline["launch"] == grant["launch"]
            and read(home / "grant.json") == grant, "Launch or grant mismatch")
    observed = sha256(json.dumps(decision, sort_keys=True).encode()).hexdigest()
    command = ["dotnet", str(validator), "--delivery", gate, str(scope), str(delivery)]
    if gate != "ready":
        command.append(str(suite))
    result = subprocess.run(command, capture_output=True, cwd=home, timeout=30)
    if result.returncode == 1 and gate != "ready":
        prerequisite = result
        if gate == "planned":
            command[3] = "design"
            prerequisite = subprocess.run(command, capture_output=True, cwd=home, timeout=30)
        if prerequisite.returncode == 1:
            if gate != "planned" or continuation is None:
                raise OntologyPrerequisitePending(prerequisite.stderr.decode(errors="replace").strip())
            assignment, state, prior_decision = continuation()
            require(observed == prior_decision, "continuation requires the existing PM assignment decision")
            from ontology_continuation import planned_effect
            planned_effect(home, suite, grant, validator, assignment, state)
            return observed
    require(result.returncode == 0, f"Governance rejected {gate} delivery evidence")
    if gate != "ready":
        documents = read(delivery).get("ontologies", [])
        if not documents or not all(confirmed_ontology(doc, suite, grant, publications or {}) for doc in documents):
            raise OntologyPrerequisitePending("Missing current Product Owner approval and Scribe publication for the ontology")
    return observed


def confirmed_ontology(document, suite, grant, publications):
    proposal = publications.get(document["publication"], {})
    relative = document["path"]
    destination = suite / relative
    return (grant["documents"].get(relative) == "agent/po" and proposal.get("owner") == "agent/po"
            and proposal.get("path") == relative and proposal.get("published") == document["sha256"]
            and destination.resolve() == destination)


if __name__ == "__main__":
    from host import authenticate, execute

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check"))
    parser.add_argument("--suite", type=Path, required=True)
    args = parser.parse_args()
    try:
        home = Path(os.environ["VC_RUNTIME_HOME"]).resolve()
        suite = args.suite.resolve()
        grant, actor = authenticate(home, suite)
        execute("status", home, suite, grant, actor, {})
        if args.action == "prepare":
            require(actor in ("agent/ceo", "agent/ta"), "CEO or TA required for preparation")
        print(json.dumps(dict(action=args.action, **evidence(home, suite, grant, args.action == "prepare"))))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}))
        raise SystemExit(1)
