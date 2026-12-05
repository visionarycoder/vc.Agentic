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


def verify(home, suite, grant, gate="ready"):
    report = evidence(home, suite, grant)
    decision = read(home / "pm.json")
    require(gate in ("ready", "planned") and decision["gate"] in (gate, "planned"),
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
    result = subprocess.run(["dotnet", str(validator), "--delivery", gate, str(scope), str(delivery)],
                            capture_output=True, cwd=home, timeout=30)
    require(result.returncode == 0, f"Governance rejected {gate} delivery evidence")
    return sha256(json.dumps(decision, sort_keys=True).encode()).hexdigest()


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
