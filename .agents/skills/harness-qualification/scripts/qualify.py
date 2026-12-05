"""Prepare or reconcile a suite's independently observed qualification evidence."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_record(path, fields):
    data = path.read_bytes()
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_object)
    require(isinstance(obj, dict) and set(obj) == set(fields.split()),
            f"{path} requires exactly these fields: {fields}")
    return obj, sha256(data).hexdigest()


def text(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def load_policy(path: Path) -> dict:
    policy, _ = read_policy(path)
    return policy


def read_policy(path):
    policy, digest = read_record(
        path, "schemaVersion workerHeartbeatSeconds missedHeartbeatThreshold "
        "firstNudgeSeconds secondNudgeSeconds workerRecoverySeconds maxWorkerRecoveryAttempts "
        "pmHeartbeatSeconds pmRecoverySeconds auditorHeartbeatSeconds maxSupervisorRecoveryAttempts")
    require(all(type(v) is int and v > 0 for v in policy.values())
            and policy["schemaVersion"] == 1, "Expected recovery policy v1 with positive integers")
    missed = policy["workerHeartbeatSeconds"] * policy["missedHeartbeatThreshold"]
    require(missed <= policy["firstNudgeSeconds"] < policy["secondNudgeSeconds"]
            < policy["workerRecoverySeconds"], "Invalid worker recovery timing")
    require(policy["pmHeartbeatSeconds"] < policy["pmRecoverySeconds"], "Invalid PM recovery timing")
    return policy, digest


def cases_from(onboarding):
    lines = onboarding.decode("utf-8-sig").splitlines()
    header = "| ID | Action | Expected observation |"
    require(lines.count(header) == 1, "Expected one qualification table")
    index = lines.index(header)
    require(index + 1 < len(lines) and re.fullmatch(r"\|(?: *:?-{3,}:? *\|){3}", lines[index + 1]),
            "Missing qualification table separator")
    rows = []
    for position, line in enumerate(lines[index + 2:], start=index + 2):
        if not line.strip() and position + 1 < len(lines) and lines[position + 1].startswith("| Q"):
            continue
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        require(len(cells) == 3 and all(cells) and cells[0] == f"Q{len(rows) + 1:02d}",
                "Missing, duplicate, malformed or out-of-order qualification case")
        rows.append(dict(id=cells[0], action=cells[1], expected=cells[2], receiptSha256=""))
    require(len(rows) >= 25, "Qualification requires at least Q01 through Q25")
    return rows


def prepare(args):
    baseline, digest = read_record(
        args.baseline, "suite run harnessRevision governanceRevision policySha256 onboardingSha256 "
        "contributors observer testArchitect auditor")
    contributors = baseline["contributors"]
    require(isinstance(contributors, list) and contributors
            and all(text(v) for k, v in baseline.items() if k != "contributors")
            and all(text(v) for v in contributors), "Invalid baseline values or contributors")
    actors = contributors + [baseline[k] for k in ("observer", "testArchitect", "auditor")]
    require(len({a.casefold() for a in actors}) == len(actors),
            "Contributors, observer, TA and auditor must have distinct identities")
    onboarding = (args.governance / "docs/ONBOARDING.md").read_bytes()
    _, policy_hash = read_policy(args.policy or args.governance / "templates/agent-context/recovery-policy.json")
    require(policy_hash == baseline["policySha256"]
            and sha256(onboarding).hexdigest() == baseline["onboardingSha256"],
            "Adopted policy or onboarding differs from the trusted baseline")
    return baseline, dict(baselineSha256=digest, cases=cases_from(onboarding))


def observation(folder, key, baseline, expected):
    receipt, receipt_hash = read_record(
        folder / f"{key}.json",
        "id baselineSha256 observer executionId timestamp candidateRevision observed outcome evidenceSha256")
    require(all(text(v) for v in receipt.values()) and receipt["id"] == key
            and receipt["observer"] == baseline["observer"]
            and receipt["candidateRevision"] == baseline["harnessRevision"]
            and receipt["baselineSha256"] == expected["baselineSha256"]
            and receipt["outcome"] in ("passed", "failed"), f"{key} has invalid observation or outcome")
    stamp = receipt["timestamp"]
    require(re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", stamp)
            and datetime.fromisoformat(stamp.replace("Z", "+00:00")).tzinfo is not None,
            f"{key} requires a timestamp with time zone")
    evidence = (folder / f"{key}.evidence").read_bytes()
    require(evidence.strip() and sha256(evidence).hexdigest() == receipt["evidenceSha256"],
            f"{key} evidence is empty or changed")
    return receipt, receipt_hash, evidence


def reconcile(folder, baseline, expected):
    seen = set()
    cases = []
    for case in expected["cases"]:
        key = case["id"]
        receipt, receipt_hash, _ = observation(folder, key, baseline, expected)
        require(receipt["outcome"] == "passed" and receipt["evidenceSha256"] not in seen,
                f"{key} failed or reuses evidence")
        seen.add(receipt["evidenceSha256"])
        cases.append({**case, "receiptSha256": receipt_hash})
    return {**expected, "cases": cases}


def check(args, baseline, expected):
    report, digest = read_record(args.report, "baselineSha256 cases")
    require(report == reconcile(args.receipts, baseline, expected),
            "Report differs from the adopted cases or external receipts")
    for role in ("testArchitect", "auditor"):
        decision, _ = read_record(args.receipts / f"{role}.json", "actor reportSha256 decision")
        require(decision == dict(actor=baseline[role], reportSha256=digest, decision="approved"),
                f"Missing independent {role} approval of this report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check"))
    for name in ("governance", "baseline", "report"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--receipts", type=Path)
    args = parser.parse_args()
    try:
        baseline, expected = prepare(args)
        if args.action == "prepare":
            require(args.report.suffix.lower() == ".json", "Specify a new JSON report")
            with args.report.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(expected, indent=2, ensure_ascii=False) + "\n")
            print("Prepared an unverified report. Run the exercises in the suite.")
        else:
            require(args.receipts is not None, "check requires --receipts")
            check(args, baseline, expected)
            print("Evidence is consistent. The suite must authenticate sources and decide readiness.")
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Blocked: {error}\n")


if __name__ == "__main__":
    main()
