"""Disposable Git fixtures for portable record validation, not live runtime qualification."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.portable_records import ROOT, check, manifest_path

A = "00000000-0000-4000-8000-000000000001"
B = "00000000-0000-4000-8000-000000000002"
C = "00000000-0000-4000-8000-000000000003"
D = "00000000-0000-4000-8000-000000000004"


class PortableRecordsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        self.git("config", "core.autocrlf", "false")
        self.write("configuration.json")
        for agent in ("sa", "pm"):
            self.write("agents/" + agent + "/manifest.json", address="agent/" + agent,
                       role=agent, authorityRef="grant@1", status="registered")
        self.base = self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True).stdout

    def write(self, path, **fields):
        target = self.repo / ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(dict(schemaVersion=1, suiteId="orders", **fields), sort_keys=True) + "\n").encode()
        target.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture", "--allow-empty")
        return self.git("rev-parse", "HEAD").decode().strip()

    def event(self, rid, address="agent/sa", sequence=1, previous=None, causes=(), **overrides):
        fields = dict(eventId=rid, address=address, eventType="context", authorRef="principal@1",
                      authorizerRef="owner@1", authorityRef="grant@1", expectedRevision=sequence - 1,
                      sequence=sequence, previousDigest=previous, resultingRevision=sequence,
                      causalEventIds=list(causes), correlationId=None, payload={"value": sequence}, artifactRefs=[])
        fields.update(overrides)
        return self.write("events/" + rid + ".json", **fields)

    def test_manifest_addresses_are_portable(self):
        self.assertEqual(ROOT + "agents/sa/design/manifest.json", manifest_path("agent/sa/design"))
        for invalid in ("agent/../sa", "agent/SA", "agent/a\\b", "agent/con", "agent/%2fsa", "agent//sa", "agent/a-", "work/sa"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                manifest_path(invalid)

    def test_manifest_cannot_change_bound_identity_or_reactivate_retired_address(self):
        path = "agents/sa/manifest.json"
        manifest = dict(address="agent/sa", role="sa", authorityRef="grant@1", status="retired")
        self.write(path, **manifest)
        retired = self.commit()
        check(self.repo, "orders", retired, self.base)

        for change, reason in (({"role": "ceo"}, "bound identity"),
                               ({"authorityRef": "grant@2"}, "bound identity"),
                               ({"status": "registered"}, "reactivated a retired address")):
            with self.subTest(change=change):
                self.write(path, **(manifest | change))
                with self.assertRaisesRegex(ValueError, reason):
                    check(self.repo, "orders", self.commit(), retired)

    def test_replay_preserves_causal_order_and_competing_proposals(self):
        first = self.event(B, address="agent/pm")
        second = self.event(A, causes=[B])
        for rid in (C, D):
            self.write("proposals/" + rid + ".json", proposalId=rid, address="agent/sa",
                       authorRef="human@" + rid, expectedRevision=0, proposalType="proposal",
                       payload={"different": rid}, artifactRefs=[])
        # Keep proposals separate from accepted history.
        plan = check(self.repo, "orders", self.commit(), self.base)
        self.assertEqual([B, A], [e["eventId"] for e in plan["events"]])
        self.assertEqual([first, second], [e["sha256"] for e in plan["events"]])
        self.assertEqual([C, D], plan["proposals"])
        self.assertEqual(plan, check(self.repo, "orders", "HEAD", self.base))

    def test_local_database_and_sidecars_are_never_portable(self):
        for name in ("runtime.db", "runtime.db-wal", "runtime.db-shm"):
            path = self.repo / ".agentic" / "local" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"private")
        with self.assertRaisesRegex(ValueError, "Forbidden tracked runtime path"):
            check(self.repo, "orders", self.commit(), self.base)

    def test_immutable_record_rewrite_and_deletion_are_rejected(self):
        self.event(A)
        accepted = self.commit()
        self.event(A, payload={"modified": True})
        with self.assertRaisesRegex(ValueError, "Immutable record"):
            check(self.repo, "orders", self.commit(), accepted)
        (self.repo / ROOT / "events" / (A + ".json")).unlink()
        with self.assertRaisesRegex(ValueError, "Immutable record"):
            check(self.repo, "orders", self.commit(), accepted)

    def test_forks_and_wrong_predecessor_are_rejected(self):
        self.event(A)
        self.event(B)
        with self.assertRaisesRegex(ValueError, "fork"):
            check(self.repo, "orders", self.commit(), self.base)
        self.event(B, sequence=2, previous="0" * 64)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            check(self.repo, "orders", self.commit(), self.base)

    def test_missing_and_cyclic_causality_are_rejected(self):
        self.event(A, causes=[B])
        with self.assertRaisesRegex(ValueError, "Missing causal"):
            check(self.repo, "orders", self.commit(), self.base)
        self.event(B, address="agent/pm", causes=[A])
        with self.assertRaisesRegex(ValueError, "Causal cycle"):
            check(self.repo, "orders", self.commit(), self.base)

    def test_checkpoint_and_suite_binding(self):
        digest = self.event(A)
        self.write("checkpoints/" + B + ".json", checkpointId=B,
                   heads=[dict(address="agent/sa", eventId=A, sequence=1, sha256=digest)], artifactRefs=[])
        accepted = self.commit()
        self.assertEqual([B], check(self.repo, "orders", accepted, self.base)["checkpoints"])
        with self.assertRaisesRegex(ValueError, "Wrong schema or suite"):
            check(self.repo, "wrong", accepted)
        self.write("checkpoints/" + B + ".json", checkpointId=B,
                   heads=[dict(address="agent/sa", eventId=A, sequence=1, sha256="0" * 64)], artifactRefs=[])
        with self.assertRaisesRegex(ValueError, "Checkpoint head mismatch"):
            check(self.repo, "orders", self.commit(), self.base)

    def test_unknown_agent_and_shared_binary_are_rejected(self):
        self.event(A, address="agent/missing")
        with self.assertRaisesRegex(ValueError, "Missing registered identity"):
            check(self.repo, "orders", self.commit(), self.base)
        (self.repo / ROOT / "events" / (A + ".json")).unlink()
        (self.repo / ROOT / "runtime.sqlite").write_bytes(b"SQLite format 3\x00")
        with self.assertRaises(ValueError):
            check(self.repo, "orders", self.commit(), self.base)


if __name__ == "__main__":
    unittest.main()
