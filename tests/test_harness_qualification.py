import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / ".agents/skills"
          / "harness-qualification/scripts/qualify.py")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes(json.dumps(value).encode("utf-8"))
    return digest(path)


class HarnessQualificationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.receipts = self.root / "independent records"
        self.receipts.mkdir()
        self.baseline = self.root / "baseline.json"
        self.report = self.root / "report.json"
        self.policy = self.root / "templates/agent-context/recovery-policy.json"
        self.policy.parent.mkdir(parents=True)
        write(self.policy, {
            "schemaVersion": 1, "workerHeartbeatSeconds": 60, "missedHeartbeatThreshold": 3,
            "firstNudgeSeconds": 180, "secondNudgeSeconds": 300, "workerRecoverySeconds": 600,
            "maxWorkerRecoveryAttempts": 3, "pmHeartbeatSeconds": 30, "pmRecoverySeconds": 120,
            "auditorHeartbeatSeconds": 30, "maxSupervisorRecoveryAttempts": 3,
        })
        self.guide = self.root / "docs/ONBOARDING.md"
        self.guide.parent.mkdir()
        self.cases = [dict(id=f"Q{i:02}", action=f"Exercise {i}", expected=f"Result {i}",
                           receiptSha256="") for i in range(1, 26)]
        rows = ["## Exercise the configured harness", "", "| ID | Action | Expected observation |",
                "| --- | --- | --- |"] + [
            "| {id} | {action} | {expected} |".format(**case) for case in self.cases]
        self.guide.write_bytes(("\n".join(rows) + "\n").encode("utf-8"))
        self.source = dict(suite="example", run="run-1", harnessRevision="h1", governanceRevision="g1",
                           policySha256=digest(self.policy), onboardingSha256=digest(self.guide),
                           contributors=["builder"], observer="runner", testArchitect="ta", auditor="auditor")
        write(self.baseline, self.source)

    def invoke(self, command="check", *, valid=False):
        args = [sys.executable, "-B", str(SCRIPT), command, "--governance", str(self.root),
                "--baseline", str(self.baseline), "--report", str(self.report)]
        if command == "check":
            args.extend(["--receipts", str(self.receipts)])
        result = subprocess.run(args, capture_output=True, text=True, timeout=20)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, valid, result.stdout + result.stderr)

    def record(self, **first_case):
        baseline_hash = digest(self.baseline)
        for case in self.cases:
            key = case["id"]
            data = self.receipts / f"{key}.evidence"
            data.write_bytes(f"Independent observation {key}\r\n".encode())
            receipt = dict(id=key, baselineSha256=baseline_hash, observer=self.source["observer"], candidateRevision=self.source["harnessRevision"],
                           executionId=f"execution-{key}", timestamp="2026-12-03T01:23:45Z",
                           observed=f"Observed {key}", outcome="passed", evidenceSha256=digest(data))
            if key == "Q01":
                receipt.update(first_case)
            case["receiptSha256"] = write(self.receipts / f"{key}.json", receipt)
        self.approve(self.cases)

    def approve(self, cases):
        report_hash = write(self.report, dict(baselineSha256=digest(self.baseline), cases=cases))
        for role in ("testArchitect", "auditor"):
            write(self.receipts / f"{role}.json",
                  dict(actor=self.source[role], reportSha256=report_hash, decision="approved"))

    def test_prepare_includes_continuation_after_a_blank_line(self):
        with self.guide.open("ab") as stream:
            stream.write(b"\n| Q26 | Exercise continuation | Result 26 |\n")
        self.source["onboardingSha256"] = digest(self.guide)
        write(self.baseline, self.source)
        self.invoke("prepare", valid=True)
        draft = json.loads(self.report.read_bytes())
        self.assertEqual([case["id"] for case in draft["cases"]], [case["id"] for case in self.cases] + ["Q26"])

    def test_prepare_has_all_cases_but_cannot_pass_without_evidence(self):
        self.invoke("prepare", valid=True)
        draft = json.loads(self.report.read_bytes())
        self.assertEqual(draft["cases"], self.cases)
        self.assertEqual(draft["baselineSha256"], digest(self.baseline))
        self.invoke()

    def test_complete_evidence_is_bound_to_exact_files_and_run(self):
        self.record()
        self.invoke(valid=True)
        for path in [self.guide, self.policy, self.report, self.receipts / "Q01.json",
                     self.receipts / "Q25.evidence"]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                path.write_bytes(data + b" ")
                self.invoke()
                path.write_bytes(data)
        write(self.baseline, dict(self.source, run="run-2"))
        self.invoke()

    def test_approvals_cannot_mask_missing_duplicate_or_rewritten_cases(self):
        self.record()
        for cases in [self.cases[:-1], self.cases + [self.cases[0]],
                      [dict(self.cases[0], expected="Changed")] + self.cases[1:]]:
            with self.subTest(count=len(cases)):
                self.approve(cases)
                self.invoke()

    def test_approvals_cannot_mask_invalid_observations(self):
        for change in [dict(observer="builder"), dict(outcome="failed"), dict(observed=""),
                       dict(candidateRevision=""), dict(candidateRevision="wrong-build"),
                       dict(baselineSha256="0" * 64), dict(timestamp="no timestamp"), dict(id="Q02")]:
            with self.subTest(change=change):
                self.record(**change)
                self.invoke()

    def test_repeated_evidence_cannot_cover_two_different_exercises(self):
        self.record()
        first = self.receipts / "Q01.evidence"
        first.write_bytes((self.receipts / "Q02.evidence").read_bytes())
        path = self.receipts / "Q01.json"
        receipt = dict(json.loads(path.read_bytes()), evidenceSha256=digest(first))
        self.cases[0]["receiptSha256"] = write(path, receipt)
        self.approve(self.cases)
        self.invoke()

    def test_reject_invalid_policy_even_when_pinned(self):
        policy = json.loads(self.policy.read_bytes())
        for change in [dict(schemaVersion=True), dict(workerHeartbeatSeconds=61),
                       dict(firstNudgeSeconds=300), dict(secondNudgeSeconds=600),
                       dict(pmRecoverySeconds=30), dict(maxSupervisorRecoveryAttempts=0),
                       dict(maxWorkerRecoveryAttempts=1.5)]:
            with self.subTest(change=change):
                write(self.policy, dict(policy, **change))
                write(self.baseline, dict(self.source, policySha256=digest(self.policy)))
                self.invoke("prepare")
                self.assertFalse(self.report.exists())

    def test_reject_incomplete_or_duplicate_onboarding_rows(self):
        guide = self.guide.read_bytes()
        for altered in [guide.replace(b"Q24", b"Q25"), guide.split(b"| Q25")[0],
                        guide.replace(b"| --- | --- | --- |", b"| Q01 | Hidden | Case |")]:
            with self.subTest(row_count=altered.count(b"| Q")):
                self.guide.write_bytes(altered)
                write(self.baseline, dict(self.source, onboardingSha256=digest(self.guide)))
                self.invoke("prepare")
                self.assertFalse(self.report.exists())

    def test_reviewers_must_be_independent_even_when_hashes_match(self):
        for actor in ["BUILDER", "runner", "ta"]:
            with self.subTest(auditor=actor):
                write(self.baseline, dict(self.source, auditor=actor))
                self.record()
                write(self.receipts / "auditor.json",
                      dict(actor=actor, reportSha256=digest(self.report), decision="approved"))
                self.invoke()

    def test_both_decisions_are_required(self):
        self.record()
        for role in ["testArchitect", "auditor"]:
            path = self.receipts / f"{role}.json"
            data = path.read_bytes()
            with self.subTest(role=role):
                path.unlink()
                self.invoke()
                write(path, dict(json.loads(data), decision="rejected"))
                self.invoke()
                path.write_bytes(data)
