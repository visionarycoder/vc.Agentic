"""Verify Scribe's optional encoding and historical receipts."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))

from lingua_notifications import prepare_encoder
from scribe_notifications import read_notification, record_notification


def receipt(item, target, request_id):
    content = json.dumps({
        "Change": {"Item": item, "Target": target, "Kind": "implementation"},
        "Control": {"Manager": "agent/pm", "Worker": "agent/developer"},
        "Notify": "Worker",
    })
    return {"Address": f"work/{item}", "Revision": 1, "RequestId": request_id,
            "Content": content, "Sha256": sha256(content.encode()).hexdigest()}


class NotificationTests(unittest.TestCase):
    def test_plain_mode_keeps_old_receipts_and_needs_no_lingua_package(self):
        state = {}
        original = receipt("work-1", "Assigned", "transition/first")
        record_notification(state, original)
        old = read_notification(state, "agent/developer", {"requestId": original["RequestId"]})
        with patch.dict(sys.modules, {"yaml": None}):
            encoder = prepare_encoder({"mode": "plain"})
            record_notification(state, original, encoder)
            following = receipt("work-1", "Ready for Review", "transition/second")
            record_notification(state, following, encoder)

        self.assertEqual(read_notification(state, "agent/developer", {"requestId": original["RequestId"]}), old)
        decoded = read_notification(state, "agent/developer", {"requestId": following["RequestId"]})
        self.assertEqual(decoded["message"], "Work item work-1 changed to Ready for Review.")
        self.assertEqual(decoded["sha256"], following["Sha256"])
        self.assertIsNone(read_notification(state, "agent/po", {"requestId": following["RequestId"]}))

    def test_lingua_mode_verifies_exact_export_and_uses_its_tokens(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            lexical = root / "lexicons" / "wire" / "v1.yaml"
            lexical.parent.mkdir(parents=True)
            mappings = list(zip(
                ("work.task", "state.active", "state.inreview", "state.approved", "state.complete", "state.blocked"),
                ("wta", "ac", "rev", "sap", "sco", "sbl"),
            ))
            lexical.write_text(json.dumps({
                "profile": "wire", "ontology": "Ont.Software.v1",
                "mappings": [{"concept": concept, "token": token} for concept, token in mappings],
            }), encoding="utf-8")
            revision = "1" * 40
            manifest = root / "export-manifest.json"
            manifest.write_text(json.dumps({
                "schemaVersion": 1, "language": "Lingua.v1", "sourceRevision": revision, "profiles": ["wire"],
                "files": {"lexicons/wire/v1.yaml": sha256(lexical.read_bytes()).hexdigest()},
            }), encoding="utf-8")
            configuration = {"mode": "lingua", "spec": str(root), "revision": revision,
                             "manifestSha256": sha256(manifest.read_bytes()).hexdigest(),
                             "aliases": {"agent/scribe": "scribe", "agent/developer": "dev"}}

            with patch.dict(sys.modules, {"yaml": SimpleNamespace(safe_load=json.loads)}):
                encoder = prepare_encoder(configuration)
                state = {}
                review = receipt("work-1", "Ready for Review", "transition/review")
                record_notification(state, review, encoder)
                note = read_notification(state, "agent/developer", {"requestId": review["RequestId"]})
                self.assertEqual(note["message"], "Lingua.v1 @dev<<scribe:Decl wta#work-1 -> rev")
                self.assertEqual(encoder({"Item": "work-1", "Target": "Assigned"}, "agent/developer"),
                                 "Work item work-1 changed to Assigned.")
                lexical.write_text("changed", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "lexicon digest mismatch"):
                    prepare_encoder(configuration)


if __name__ == "__main__":
    unittest.main()
