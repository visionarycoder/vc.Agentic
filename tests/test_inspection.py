"""Exercise protected capture and freeze against a disposable 53-case baseline."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import test_harness_qualification as fixture

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import host
import inspection
import qualify


class Inspection(unittest.TestCase):
    def setUp(self):
        f = fixture.HarnessQualificationTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        home, suite = f.root.resolve() / "home", f.root.resolve() / "suite"
        home.mkdir(mode=0o700)
        suite.mkdir()
        self.home, self.suite = home, suite
        folder = home / "qualification"
        folder.mkdir()
        f.baseline = folder / "baseline.json"
        f.receipts = folder / "incoming"
        f.receipts.mkdir()
        with f.guide.open("ab") as guide:
            for i in range(26, 54):
                guide.write(f"| Q{i} | Exercise {i} | Result {i} |\n".encode())
        f.source.update(observer="agent/observer", testArchitect="agent/ta", auditor="agent/auditor",
                        onboardingSha256=fixture.digest(f.guide))
        fixture.write(f.baseline, f.source)
        self.grant = dict(suiteId="example", launch="launch@1", root=str(suite), governance=str(f.root.resolve()),
                          authorityHome=str(f.root.resolve() / "authority"),
                          harnessRevision="h1", validator=str(home / "validator"), delivery=str(home / "delivery"),
                          operators={"agent/" + k: host.digest(k) for k in ("ceo", "ta", "auditor", "observer")})
        for name in ("validator", "delivery"):
            (home / name).touch()
        fixture.write(home / "grant.json", self.grant)
        fixture.write(suite / "framework.json", dict(suiteId="example"))
        fixture.write(suite / "framework-lock.json", {"repositories": {"governance": {"revision": "g1"}}})
        host.execute("init", home, suite, self.grant, "agent/ceo", {})
        qualify.evidence(home, suite, self.grant, prepare=True)
        f.cases = qualify.read(folder / "report.json")["cases"]
        self.f = f

    def call(self, action, actor, case=None):
        with patch.dict(os.environ, VC_RUNTIME_TOKEN=actor):
            return inspection.inspect(action, self.home, self.suite, self.f.receipts / (case + ".json") if case else None)

    def test_capture_requires_observer_and_freeze_requires_independent_decisions(self):
        self.f.record()
        self.assertEqual(len(self.call("preflight", "ta")["missing"]), 53)
        with self.assertRaises(ValueError):
            self.call("capture", "ta", "Q01")
        with self.assertRaises((OSError, ValueError)):
            self.call("freeze", "ta")
        first = self.call("capture", "observer", "Q01")
        for case in self.f.cases:
            self.call("capture", "observer", case["id"])
        self.assertEqual(self.call("preflight", "ta")["missing"], [])
        self.assertEqual(first["receiptSha256"], self.f.cases[0]["receiptSha256"])
        with self.assertRaises(ValueError):
            self.call("freeze", "observer")
        frozen = self.call("freeze", "ta")
        self.assertEqual(self.call("freeze", "ta"), frozen)
        with self.assertRaises((ValueError, OSError)):
            qualify.evidence(self.home, self.suite, self.grant)
        with self.assertRaises(ValueError):
            self.call("capture", "observer", "Q01")

    def test_failed_capture_cannot_be_overwritten_or_frozen(self):
        self.f.record(outcome="failed")
        for case in self.f.cases:
            self.call("capture", "observer", case["id"])
        self.f.record()
        with self.assertRaises(ValueError):
            self.call("capture", "observer", "Q01")
        with self.assertRaises(ValueError):
            self.call("freeze", "ta")

    def test_exercise_to_observer(self):
        import exercise
        from hashlib import sha256
        from json import loads
        import subprocess
        folder = self.f.receipts
        report = folder.parent / "report.json"
        def driver(args, **kw):
            return subprocess.CompletedProcess(args, 0, loads(kw["input"])["task"]["id"].encode())
        with patch.dict(os.environ, {}, clear=True), patch.object(subprocess, "run", side_effect=driver) as proc:
            for _ in range(2):
                self.assertEqual(exercise.run(report, folder, ["fixture"])["exercised"], 53)
            self.assertEqual(proc.call_count, 53)
        for case in self.f.cases:
            key = case["id"]
            result = qualify.read(folder / (key + ".json"))
            evidence = folder / (key + ".evidence")
            evidence.write_bytes(("independent fixture " + key).encode())
            review = folder / (key + ".review")
            fixture.write(review, dict(executionId=result["executionId"], logSha256=result["logSha256"],
                evidenceSha256=sha256(evidence.read_bytes()).hexdigest(), observed="fixture",
                outcome="passed", timestamp="2026-12-04T18:00:00Z"))
            if key == "Q01":
                with patch.dict(os.environ, VC_RUNTIME_TOKEN="ta"), self.assertRaises(ValueError):
                    inspection.inspect("observe", self.home, self.suite, review)
                (folder / "Q01.log").write_bytes(b"changed")
                with patch.dict(os.environ, VC_RUNTIME_TOKEN="observer"), self.assertRaises(ValueError):
                    inspection.inspect("observe", self.home, self.suite, review)
                (folder / "Q01.log").write_bytes(b"Q01")
        with patch.dict(os.environ, VC_RUNTIME_TOKEN="observer"):
            for _ in range(2):
                self.assertEqual(inspection.inspect("observe", self.home, self.suite), dict(reviewed=53, failed=[]))
        self.assertEqual(self.call("freeze", "ta")["cases"], 53)
        with self.assertRaises(OSError):
            qualify.evidence(self.home, self.suite, self.grant)

    def test_failed_driver_is_not_replayed(self):
        import exercise
        folder = self.f.receipts
        with patch.dict(os.environ, {}, clear=True):
            for _ in range(2):
                with self.assertRaises((ValueError, FileExistsError)):
                    exercise.run(folder.parent / "report.json", folder, [sys.executable, "-c", "exit(2)"])
        self.assertFalse(qualify.read(folder / "Q01.json")["completed"])
        self.assertFalse((folder / "Q02.started").exists())
