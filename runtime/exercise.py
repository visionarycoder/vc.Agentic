"""Run the adopted exercises on a disposable target outside the operator account."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import uuid

from qualify import digest, read, require


def run(report, output, driver=None, timeout=300):
    require(not any(name.startswith("VC_RUNTIME_") for name in os.environ),
            "Run outside the protected host without runtime credentials")
    draft = read(report)
    cases = draft["cases"]
    require(len(cases) >= 53 and all(c["id"] == f"Q{i:02d}" and not c["receiptSha256"]
            and c["action"] and c["expected"] for i, c in enumerate(cases, 1)), "Incomplete or frozen draft")
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(output.resolve() == output, "Use a direct output directory")
    for case in cases:
        key = case["id"]
        path = output / (key + ".json")
        evidence = path.with_suffix(".log")
        task = dict(id=key, baselineSha256=draft["baselineSha256"], action=case["action"],
                    expected=case["expected"])
        require(not path.is_symlink() and not evidence.is_symlink(), "Indirect trace")
        if path.exists():
            result = read(path)
            require(result["task"] == task and result["logSha256"] == digest(evidence)
                    and result["completed"] is True, f"{key}: reconcile the prior run")
            continue
        require(not evidence.exists(), "Reconcile existing trace before executing")
        execution = uuid.uuid4().hex
        # Reserve before any effect. An interruption requires reconciliation, never blind replay.
        with path.with_suffix(".started").open("x") as marker:
            marker.write(execution)
        request = dict(task=task, executionId=execution)
        if driver:
            try:
                proc = subprocess.run(driver, input=json.dumps(request).encode(), capture_output=True, timeout=timeout)
                data = proc.stdout if not proc.returncode else proc.stdout + proc.stderr
                completed = proc.returncode == 0 and bool(data.strip())
            except subprocess.TimeoutExpired as exc:
                data, completed = exc.stdout or b"", False
        else:
            print(f"{key} [{execution}]\n{case['action']}\n{case['expected']}", flush=True)
            data = Path(input("Path to actual execution trace: ")).read_bytes()
            completed = bool(data.strip())
        with evidence.open("xb") as stream:
            stream.write(data)
        with path.open("x", encoding="utf-8") as stream:
            json.dump(dict(**request, completed=completed, logSha256=digest(evidence),
                           finished=datetime.now(timezone.utc).isoformat()), stream)
        require(completed, f"{key}: exercise failed, timed out or produced no trace")
    return dict(exercised=len(cases), baselineSha256=draft["baselineSha256"], review="pending")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--driver", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        require(args.timeout > 0 and args.driver != [], "Provide a timeout and a driver command")
        print(json.dumps(run(args.report, args.output.absolute(), args.driver, args.timeout)))
    except (EOFError, OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Blocked: {error}\n")
