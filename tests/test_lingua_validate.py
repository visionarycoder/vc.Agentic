"""Unit tests for the Lingua reference validator (tools/lingua_validate).

MSG-08: the validator must be deterministic, corpus-backed, and pinned.
These tests run the bundled corpus, check determinism, check the Err.v1
codes of the recorded findings, check spec pin integrity, and check the
CLI exit codes.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools" / "lingua_validate"
sys.path.insert(0, str(TOOLS_DIR))

import validate  # noqa: E402

SPEC_DIR = str(TOOLS_DIR / "spec")


class CorpusTest(unittest.TestCase):
    """The bundled corpus must pass completely."""

    def test_corpus_passes(self):
        spec = validate.Spec(SPEC_DIR)
        report = validate.run_corpus(spec)
        self.assertTrue(report["ok"],
                        "Corpus failures: "
                        + json.dumps([c["id"] for c in report["cases"]
                                      if not c["passed"]]))
        self.assertEqual(report["total"], 37)
        self.assertEqual(report["failed"], 0)

    def test_corpus_is_deterministic(self):
        spec = validate.Spec(SPEC_DIR)
        first = validate._dump(validate.run_corpus(spec))
        second = validate._dump(validate.run_corpus(spec))
        self.assertEqual(first, second)


class MessageTest(unittest.TestCase):
    """Single-message validation behavior."""

    def setUp(self):
        self.spec = validate.Spec(SPEC_DIR)

    def test_canonical_message_accepted(self):
        report = validate.validate_message(
            'Lingua.v1 @validator<<scribe#m42:Req va sp#auth '
            '[fr=".NET",cla="C#"] -> sco', "wire", self.spec)
        self.assertTrue(report["ok"], str(report["errors"]))
        self.assertEqual(report["errors"], [])

    def test_undefined_symbol_rejected_with_e100_root_cause(self):
        report = validate.validate_message(
            "Lingua.v1 @pm<<dev#m1:Decl Wkfl#auth -> ac", "wire", self.spec)
        self.assertFalse(report["ok"])
        self.assertEqual(report["errors"][0]["code"], "E100")
        # The root cause (unknown symbol) is reported inside the E100
        # envelope, consistent with the vc.Lingua reference parser.
        self.assertIn("does not define the symbol 'Wkfl'",
                      report["errors"][0]["message"])

    def test_step8_rejects_state_outside_lifecycle(self):
        report = validate.validate_message(
            "Lingua.v1 @pm<<dev#m1:Decl wta#x/at#1 -> sre", "wire", self.spec)
        self.assertFalse(report["ok"])
        self.assertEqual(report["errors"][0]["code"], "E501")

    def test_msg02_resolution_acceptance_state_accepted(self):
        # MSG-02 resolved (vc.Lingua a204820): the acceptance state
        # (Approved, sap) is now a state of the loaded taskLifecycle
        # table. The strict step-8 check accepts the canonical
        # acceptance message. This test was test_msg02_finding_
        # acceptance_state_rejected while the gap was open.
        report = validate.validate_message(
            "Lingua.v1 @pm<<reviewer#m5:Decl wo#checkout/"
            "wta#validate-auth -> sap", "wire", self.spec)
        self.assertTrue(report["ok"])

    def test_msg02_review_state_accepted(self):
        # The review state (InReview, rev) is a state of the loaded
        # taskLifecycle table since the MSG-02 resolution.
        report = validate.validate_message(
            "Lingua.v1 @dev-a<<reviewer#m12:Decl wo#checkout/"
            "wta#validate-auth -> rev", "wire", self.spec)
        self.assertTrue(report["ok"])

    def test_msg02_rejected_state_accepted(self):
        # The rejection state (Rejected, rej) is a state of the loaded
        # taskLifecycle table since the MSG-02 resolution.
        report = validate.validate_message(
            "Lingua.v1 @reviewer<<dev-a#m13:Decl wo#checkout/"
            "wta#validate-auth -> rej", "wire", self.spec)
        self.assertTrue(report["ok"])

    def test_no_context_records_warning(self):
        report = validate.validate_message(
            "Lingua.v1 @pm<<dev-a#m1:Ack #m0", "wire", self.spec)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["warnings"]), 1)
        self.assertIn("Steps 5-7", report["warnings"][0])

    def test_context_resolver_can_add_errors(self):
        def resolver(ast):
            return [{"code": "E400", "message": "context error",
                     "position": 0}]
        report = validate.validate_message(
            "Lingua.v1 @pm<<dev-a#m1:Ack #m0", "wire", self.spec,
            context_resolver=resolver)
        self.assertFalse(report["ok"])
        self.assertEqual(report["errors"][0]["code"], "E400")


class SpecPinTest(unittest.TestCase):
    """The vendored spec package must be hash-verified at load."""

    def test_tampered_spec_fails(self):
        tmp = tempfile.mkdtemp()
        try:
            spec_dir = os.path.join(tmp, "spec")
            shutil.copytree(SPEC_DIR, spec_dir)
            with open(os.path.join(spec_dir, "lexicon-wire.json"), "a",
                      encoding="utf-8") as handle:
                handle.write(" ")
            with self.assertRaises(validate.SpecIntegrityError):
                validate.Spec(spec_dir)
        finally:
            shutil.rmtree(tmp)

    def test_pin_records_repository_and_commit(self):
        spec = validate.Spec(SPEC_DIR)
        self.assertEqual(spec.repository, "vc.Lingua")
        self.assertEqual(len(spec.commit), 40)


class CliTest(unittest.TestCase):
    """The CLI exit codes and output shape."""

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(TOOLS_DIR / "__main__.py")] + list(args),
            capture_output=True, text=True, timeout=120)

    def test_valid_message_exits_zero(self):
        result = self.run_cli("--profile", "wire", "--message",
                              "Lingua.v1 @pm<<dev-a#m1:Ack #m0")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])

    def test_invalid_message_exits_one(self):
        result = self.run_cli("--profile", "wire", "--message",
                              "Lingua.vX @pm<<dev#m1:Ack #m0")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertFalse(report["ok"])

    def test_corpus_exits_zero(self):
        result = self.run_cli("--corpus")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])

    def test_tampered_spec_exits_two(self):
        tmp = tempfile.mkdtemp()
        try:
            spec_dir = os.path.join(tmp, "spec")
            shutil.copytree(SPEC_DIR, spec_dir)
            with open(os.path.join(spec_dir, "errors.json"), "a",
                      encoding="utf-8") as handle:
                handle.write(" ")
            result = self.run_cli("--spec", spec_dir, "--message",
                                  "Lingua.v1 @pm<<dev#m1:Ack #m0")
            self.assertEqual(result.returncode, 2)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()