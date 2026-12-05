"""Collect protected observations without manufacturing results or approvals."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from host import authenticate, execute
from qualify import checker, context, digest, read, require


def observe(folder, case, baseline, expected):
    key = case["id"]
    for suffix in (".json", ".log", ".review", ".evidence"):
        path = folder / (key + suffix)
        require(path.resolve() == path, "Indirect exercise input")
    result = read(folder / (key + ".json"))
    review = read(folder / (key + ".review"))
    trace = folder / (key + ".log")
    evidence = folder / (key + ".evidence")
    require(result["task"] == dict(id=key, baselineSha256=expected["baselineSha256"],
            action=case["action"], expected=case["expected"]) and
            review["executionId"] == result["executionId"] and review["logSha256"] == result["logSha256"]
            == digest(trace), "Exercise or observer binding mismatch")
    require(review["outcome"] == "failed" or (result["completed"] is True and
            trace.read_bytes().strip()), "An incomplete exercise cannot pass")
    require(review["evidenceSha256"] == digest(evidence) != result["logSha256"],
            "Supply separate independent evidence")
    require(checker["text"](review["observed"]), "Describe the independently observed effect")
    return dict(observed=review["observed"] + " [trace " + result["logSha256"] + "]",
                id=key, baselineSha256=expected["baselineSha256"], observer=baseline["observer"],
                candidateRevision=baseline["harnessRevision"], **{k: review[k] for k in
                ("executionId", "timestamp", "outcome", "evidenceSha256")})


def inspect(action, home, suite, source=None):
    grant, actor = authenticate(home, suite)
    status = execute("status", home, suite, grant, actor, {})
    args, baseline, expected = context(home, suite, grant)
    ids = [case["id"] for case in expected["cases"]]
    require(len(ids) >= 53, "The deployed baseline must cover at least Q01 through Q53")
    require(args.receipts.resolve() == args.receipts and args.report.resolve() == args.report
            and args.baseline.resolve() == args.baseline, "Use direct protected evidence paths")
    for field, address in (("observer", "agent/observer"), ("testArchitect", "agent/ta"), ("auditor", "agent/auditor")):
        require(baseline[field] == address and address in grant["operators"], f"Missing independent {field} mapping")
    for key in ("validator", "delivery"):
        path = Path(grant[key])
        require(path.is_absolute() and path.is_file() and not path.resolve().is_relative_to(suite),
                f"Expected protected {key} deployment")
    if action == "preflight":
        return dict(run=baseline["run"], baselineSha256=expected["baselineSha256"], cases=len(ids),
                    state=status["state"], missing=[key for key in ids if any(
                        not (args.receipts / (key + suffix)).is_file() for suffix in (".json", ".evidence"))])
    require(status["state"] == "stopped", "Stop the target before collecting or freezing evidence")
    draft = read(args.report)
    if action in ("capture", "observe"):
        require(actor == baseline["observer"] and draft == expected, "Observer and fresh draft required")
        folder = args.report.parent / "incoming"
        if action == "observe" and source is None:
            results = [inspect(action, home, suite, folder / (name + ".review")) for name in ids]
            failed = [r["id"] for r in results if r["outcome"] == "failed"]
            return dict(reviewed=len(results), failed=failed)
        extension = ".review" if action == "observe" else ".json"
        require(source and source.stem in ids and source.resolve() == folder / (source.stem + extension),
                "Supply one protected incoming case record")
        key = source.stem
        evidence_path = folder / (key + ".evidence")
        require(evidence_path.resolve() == evidence_path, "Indirect evidence path")
        with tempfile.TemporaryDirectory(dir=args.report.parent) as tmp:
            if action == "observe":
                review = observe(folder, expected["cases"][ids.index(key)], baseline, expected)
                folder = Path(tmp)
                (folder / (key + ".json")).write_bytes(json.dumps(review, sort_keys=True).encode())
                (folder / (key + ".evidence")).write_bytes(evidence_path.read_bytes())
            receipt, receipt_hash, evidence = checker["observation"](folder, key, baseline, expected)
            data = (folder / (key + ".json")).read_bytes()
            require(sha256(data).hexdigest() == receipt_hash, "Receipt changed during capture")
        args.receipts.mkdir(exist_ok=True)
        for suffix, content in ((".evidence", evidence), (".json", data)):
            destination = args.receipts / (key + suffix)
            require(destination.resolve() == destination, "Indirect receipt path")
            try:
                with destination.open("xb") as stream:
                    stream.write(content)
            except FileExistsError:
                require(destination.read_bytes() == content, "Conflicting observation, preserve this run")
        return dict(id=key, outcome=receipt["outcome"], receiptSha256=receipt_hash)
    require(action == "freeze" and actor == baseline["testArchitect"], "TA required to freeze")
    report = checker["reconcile"](args.receipts, baseline, expected)
    if draft != report:
        require(draft == expected, "Changed draft or mismatched frozen report")
        with tempfile.NamedTemporaryFile(dir=args.report.parent, delete=False) as stream:
            stream.write((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode())
        os.replace(stream.name, args.report)
    return dict(cases=len(ids), reportSha256=digest(args.report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preflight", "capture", "observe", "freeze"))
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.action, Path(os.environ["VC_RUNTIME_HOME"]), args.suite.resolve(), args.input)))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}))
        raise SystemExit(1)
