"""Exercise the duplicate evidence and independent disposition boundaries."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))

import clone_review
import debt
from host import apply, digest, encode
import provenance


class DuplicateReviewTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.home = self.root / "host"
        self.suite = self.root / "suite"
        self.home.mkdir()
        (self.home / "verification").mkdir()
        self.suite.mkdir()
        (self.suite / "src").mkdir()
        (self.suite / "src/one.cs").write_bytes(b"line1\nline2\nline3\nline4\n")
        (self.suite / "surface.md").write_bytes(b"# Fixture Surface Area\n")
        subprocess.run(["git", "-C", self.suite, "init", "-q"], check=True, capture_output=True)
        self.tool = self.root / "analyzer.py"
        self.tool.write_bytes(b"# packaged analyzer fixture\n")
        self.command = [sys.executable, str(self.tool)]
        analyzer = patch("clone_review.duplicate_analyzer", return_value=self.command)
        analyzer.start()
        self.addCleanup(analyzer.stop)
        roles = ("developer", "test-developer", "observer", "aa/ifx", "po", "sa", "ea", "ta", "auditor", "ceo")
        self.grant = dict(operators={"agent/" + key: key for key in roles},
                          agents={"agent/developer": None, "agent/test-developer": None})
        self.decision = "current-qualification"
        self.freeze_candidate(b"line1\nline2\nline3\nline4\n")

    def freeze_candidate(self, content):
        item, execution, path = "orders", "orders-execution", "src/two.cs"
        baseline = provenance.snapshot(self.suite)
        baseline.pop(path, None)
        plan = dict(kind="implementation", surface="surface.md", inputs={"surface.md": baseline["surface.md"]},
                    paths={path: {"op": "create", "sha256": None}})
        plan_digest = digest(encode(plan))
        job = dict(id=item, item=item, to="agent/developer", construction=plan, planSha256=plan_digest,
                   state="running", evidence=self.decision, baseline=baseline, baselineSequence=0,
                   generation=1, assignment=dict(execution=execution))
        (self.suite / path).write_bytes(content)
        effect = dict(assignment=item, item=item, execution=execution, principal="agent/developer",
                      path=path, sha256=digest(content), state="applied", sequence=1)
        self.state = dict(generation=1, jobs={item: job}, proposals={}, sourceEffects={"create-source": effect},
                          constructionApprovals={plan_digest: dict(actor="agent/aa/ifx")})
        candidate = provenance.freeze(self.suite, self.grant, self.state, {"id": item}, self.decision)
        self.reference = candidate["reference"]
        job["state"] = "submitted"

    def report(self, findings=None, **overrides):
        return dict(schemaVersion=1, complete=True, coverage=["production", "tests", "infrastructure", "generated"],
                    limitations=[], scannedFiles=2, skippedFiles={}, findings=findings or {}) | overrides

    def prepare(self, key, report, *, submitted=True, exit_code=0):
        plan = dict(id=key, candidate=self.reference, worker="agent/test-developer", command=self.command)
        provenance.design(self.suite, self.grant, self.state, plan, self.decision)
        spec = provenance.verification_assignment(self.suite, self.grant, self.state,
                                                   key, plan["worker"], self.reference, self.decision)
        self.state["jobs"][key] = dict(id=key, to=plan["worker"], executor=plan["worker"], evidence=self.decision,
                                       generation=1, state="running", until=10, verification=spec,
                                       assignment=dict(execution="execution-" + key))
        artifact = self.home / "verification" / (key + ".log")
        raw = encode(report).encode()
        artifact.write_bytes(raw)
        observed = dict(provenance.task(self.suite, self.grant, "agent/observer", self.state, {"id": key},
                                        self.decision, 0), exitCode=exit_code, outputSha256=digest(raw))
        run = provenance.observe(self.home, self.suite, self.grant, self.state, observed, self.decision, 0)
        if submitted:
            self.state["jobs"][key]["state"] = "submitted"
        return run, artifact

    def call(self, operation, actor, **request):
        return operation(self.home, self.suite, self.grant, actor, self.state, request, self.decision)

    def resolve(self, scan):
        return clone_review.resolved(self.home, self.suite, self.grant, self.state, scan, self.reference, self.decision)

    def test_independent_successful_empty_scan_clears_gate_without_approving_functional_tests(self):
        run, _ = self.prepare("empty", self.report(), submitted=False)
        with self.assertRaisesRegex(ValueError, "submitted successful independent duplicate run"):
            self.call(clone_review.capture, "agent/observer", id="empty")
        self.state["jobs"]["empty"]["state"] = "submitted"
        with self.assertRaisesRegex(ValueError, "independent observer"):
            self.call(clone_review.capture, "agent/developer", id="empty")
        scan = self.call(clone_review.capture, "agent/observer", id="empty")
        self.assertEqual(self.call(clone_review.capture, "agent/observer", id="empty"), scan)
        self.assertEqual(self.resolve(scan["reference"]), scan)
        with self.assertRaisesRegex(ValueError, "cannot establish functional verification"):
            provenance.approve(self.home, self.suite, self.grant, self.state,
                               dict(id="empty", resultSha256=run["resultSha256"]), self.decision)

    def test_complete_report_and_exact_immutable_owner_and_sa_decisions_required(self):
        separate, shared = "1" * 64, "2" * 64
        matches = [{"path": "src/one.cs", "line": 1, "endLine": 4}, {"path": "src/two.cs", "line": 1, "endLine": 4}]
        self.prepare("matches", self.report({separate: matches, shared: matches}))
        scan = self.call(clone_review.capture, "agent/observer", id="matches")["reference"]
        with self.assertRaisesRegex(ValueError, "resolve every"):
            self.resolve(scan)
        dismissal = dict(scan=scan, finding=separate, outcome="dismissed", rationale="Distinct business rules")
        with self.assertRaisesRegex(ValueError, "suite-local IFX AA"):
            self.call(clone_review.review, "agent/sa", **dismissal)
        self.call(clone_review.review, "agent/aa/ifx", **dismissal)
        with self.assertRaisesRegex(ValueError, "already decided"):
            self.call(clone_review.review, "agent/aa/ifx", **dict(dismissal, rationale="Unapproved revision"))
        proposal = self.call(clone_review.review, "agent/aa/ifx", scan=scan, finding=shared, outcome="proposed",
                             rationale="Shared formatting responsibility", components=["engine/one", "engine/two"])
        with self.assertRaisesRegex(ValueError, "SA duplicate proposal decision required"):
            self.resolve(scan)
        decision = dict(proposal=proposal["reference"], outcome="approved", rationale="Shared format",
                        components=["engine/one", "engine/two"], dependencies=[], migration="Migrate specified callers",
                        design="Existing design allows shared IFX utility")
        with self.assertRaisesRegex(ValueError, "requires SA"):
            self.call(clone_review.decide, "agent/aa/ifx", **decision)
        with self.assertRaisesRegex(ValueError, "affected proposal scope"):
            self.call(clone_review.decide, "agent/sa", **dict(decision, components=["engine/other"]))
        accepted = self.call(clone_review.decide, "agent/sa", **decision)
        self.assertEqual(self.call(clone_review.decide, "agent/sa", **decision), accepted)
        with self.assertRaisesRegex(ValueError, "already decided"):
            self.call(clone_review.decide, "agent/sa", proposal=proposal["reference"], outcome="rejected", rationale="Changed")
        with self.assertRaisesRegex(ValueError, "independent debt scan"):
            self.resolve(scan)

        debt_folder = self.home / "debt"
        debt_folder.mkdir()
        evidence = b"Independent unresolved duplication finding."
        evidence_digest = digest(evidence)
        (debt_folder / evidence_digest).write_bytes(evidence)
        audit = encode(dict(candidate=self.reference, findings={shared: dict(priority="P1", state="open", evidence=evidence_digest)})).encode()
        (debt_folder / (digest(audit) + ".json")).write_bytes(audit)
        debt.scan(self.home, self.suite, self.grant, self.state, dict(candidate=self.reference, sha256=digest(audit)), self.decision)
        with self.assertRaisesRegex(ValueError, "unresolved P1 debt"):
            self.resolve(scan)

    def test_drift_and_supersession_invalidate_protected_scan(self):
        _, artifact = self.prepare("initial", self.report())
        first = self.call(clone_review.capture, "agent/observer", id="initial")["reference"]
        old_log = artifact.read_bytes()
        artifact.write_bytes(old_log + b" ")
        with self.assertRaisesRegex(ValueError, "report is missing or changed"):
            self.resolve(first)
        artifact.write_bytes(old_log)
        source = self.suite / "src" / "one.cs"
        old_source = source.read_bytes()
        source.write_bytes(old_source + b"different\n")
        with self.assertRaisesRegex(ValueError, "superseded candidate bytes"):
            self.resolve(first)
        source.write_bytes(old_source)
        self.prepare("fresh", self.report())
        second = self.call(clone_review.capture, "agent/observer", id="fresh")["reference"]
        with self.assertRaisesRegex(ValueError, "current independent duplicate scan"):
            self.resolve(first)
        with self.assertRaisesRegex(ValueError, "superseded duplicate scan"):
            self.call(clone_review.capture, "agent/observer", id="initial")
        self.assertEqual(self.resolve(second)["reference"], second)
        self.tool.write_bytes(b"# different analyzer\n")
        with self.assertRaisesRegex(ValueError, "analyzer changed"):
            self.resolve(second)

    def test_analyzer_records_imported_sources_and_interpreter(self):
        dependency = self.root / "rules.py"
        dependency.write_text("MINIMUM_LINES = 4\n", encoding="utf-8")
        interpreter = self.root / "python.exe"
        interpreter.write_bytes(b"first interpreter")
        self.command[0] = str(interpreter)
        original = clone_review.analyzer_fingerprint(self.command)
        dependency.write_text("MINIMUM_LINES = 5\n", encoding="utf-8")
        modified = clone_review.analyzer_fingerprint(self.command)
        self.assertNotEqual(modified, original)
        interpreter.write_bytes(b"second interpreter")
        self.assertNotEqual(clone_review.analyzer_fingerprint(self.command), modified)

    def test_increment_closure_rechecks_requested_scan(self):
        self.grant["increments"] = {"increment": ["orders"]}
        self.prepare("close-first", self.report())
        first = self.call(clone_review.capture, "agent/observer", id="close-first")["reference"]
        folder = self.home / "debt"
        folder.mkdir()
        audit = encode(dict(candidate=self.reference, findings={})).encode()
        scan_sha = digest(audit)
        (folder / (scan_sha + ".json")).write_bytes(audit)
        debt.scan(self.home, self.suite, self.grant, self.state,
                  dict(candidate=self.reference, sha256=scan_sha), self.decision)
        completion = dict(Change=dict(Target="Completed"), Control=dict(Receipts=dict(candidate=self.reference)))
        journal = {"result": dict(Content=encode(completion), Sha256="1" * 64)}
        request = dict(id="increment", candidate=self.reference, independentVerification="verification@1",
                       approvals="approvals@1", scanSha256=scan_sha)
        with patch("debt.accepted"), patch("delivery.execute", return_value=journal):
            original = debt.request_closure(self.home, self.suite, self.grant, self.state, request, self.decision)
            self.prepare("close-second", self.report())
            second = self.call(clone_review.capture, "agent/observer", id="close-second")["reference"]
            self.assertNotEqual(first, second)
            with self.assertRaisesRegex(ValueError, "PM closure decision is stale"):
                debt.close(self.home, self.suite, self.grant, self.state, original, self.decision)
            self.assertNotIn("incrementClosures", self.state)
            current = debt.request_closure(self.home, self.suite, self.grant, self.state, request, self.decision)
            receipt = debt.close(self.home, self.suite, self.grant, self.state, current, self.decision)
            self.assertEqual(receipt["duplicateScan"], second)
            self.assertEqual(self.state["incrementClosures"], {"increment": receipt})

    def test_failed_or_incomplete_run_cannot_record_evidence(self):
        self.prepare("failed", self.report(), exit_code=1)
        with self.assertRaisesRegex(ValueError, "submitted successful independent duplicate run"):
            self.call(clone_review.capture, "agent/observer", id="failed")
        self.prepare("incomplete", self.report(complete=False))
        with self.assertRaisesRegex(ValueError, "complete duplicate analyzer report"):
            self.call(clone_review.capture, "agent/observer", id="incomplete")
        self.prepare("missing-cover", self.report(coverage=["production"]))
        with self.assertRaisesRegex(ValueError, "invalid analyzer coverage"):
            self.call(clone_review.capture, "agent/observer", id="missing-cover")

    def test_report_uses_the_scanners_decoded_source_line_numbers(self):
        self.freeze_candidate("line1\u2028line2\u2028line3\u2028line4".encode("utf-16"))
        match = [{"path": "src/one.cs", "line": 1, "endLine": 4}, {"path": "src/two.cs", "line": 1, "endLine": 4}]
        self.prepare("decoded", self.report({"5" * 64: match}))
        scan = self.call(clone_review.capture, "agent/observer", id="decoded")
        self.assertEqual(scan["findings"]["5" * 64], match)

    def test_rejected_shared_extraction_does_not_waive_confirmed_duplicate_debt(self):
        key = "6" * 64
        match = [{"path": "src/one.cs", "line": 1, "endLine": 4}, {"path": "src/two.cs", "line": 1, "endLine": 4}]
        self.prepare("shared", self.report({key: match}))
        scan = self.call(clone_review.capture, "agent/observer", id="shared")["reference"]
        proposal = self.call(clone_review.review, "agent/aa/ifx", scan=scan, finding=key, outcome="proposed",
                             rationale="Common responsibility", components=["one", "two"])
        self.call(clone_review.decide, "agent/sa", proposal=proposal["reference"], outcome="rejected",
                  rationale="Keep corrective work in the existing components")
        with self.assertRaisesRegex(ValueError, "independent debt scan"):
            self.resolve(scan)

    def test_integration_acceptance_and_completion_require_current_scan_before_journal(self):
        self.prepare("integration-scan", self.report())
        scan = self.call(clone_review.capture, "agent/observer", id="integration-scan")
        grant = dict(self.grant, suiteId="orders", launch="launch@1")
        self.state["state"] = "running"
        evidence = self.home / "evidence"
        evidence.mkdir()
        file_digests = {}
        for name in ("scope.json", "delivery.json"):
            raw = b"{}"
            (self.home / name).write_bytes(raw)
            (evidence / name).write_bytes(raw)
            file_digests[name] = digest(raw)
        for stage in ("Accepted", "Completed"):
            change = dict(Item="increment", Kind="integration", Target=stage)
            raw = encode(change).encode()
            (self.home / "request.json").write_bytes(raw)
            control = dict(Suite="orders", Launch="launch@1", RequestHash=digest(raw), Digests=file_digests,
                           Receipts=dict(candidate=self.reference))
            (self.home / "control.json").write_text(encode(control), encoding="utf-8")
            with patch("qualify.verify", return_value=self.decision), patch("delivery.execute") as journal:
                with self.assertRaisesRegex(ValueError, "current independent duplicate scan"):
                    apply("delivery", self.home, self.suite, grant, "agent/scribe", {"command": "advance"}, self.state)
                journal.assert_not_called()
                control["Receipts"]["duplicateScan"] = scan["reference"]
                (self.home / "control.json").write_text(encode(control), encoding="utf-8")
                content = encode(dict(Change=change, Control=dict(control, Manager="agent/pm",
                                      Worker="agent/integration"), Notify="PM" if stage == "Accepted" else "Dependents"))
                request_id = "transition/increment-" + stage.lower()
                journal.return_value = {"result": dict(Address="work/increment", Revision=1 if stage == "Accepted" else 2,
                                                       RequestId=request_id, Content=content, Sha256=digest(content))}
                apply("delivery", self.home, self.suite, grant, "agent/scribe", {"command": "advance"}, self.state)
                journal.assert_called_once_with(self.home, self.suite, grant, "advance", {})
                if stage == "Completed":
                    self.assertEqual(self.state["agentNotifications"][request_id]["message"], "application/1 IC")


if __name__ == "__main__":
    unittest.main()
