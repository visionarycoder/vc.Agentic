import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / ".agents/skills"
          / "harness-qualification/scripts/recovery.py")


class HarnessRecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.policy = Path(temp.name) / "policy.json"
        self.defaults = {
            "schemaVersion": 1, "workerHeartbeatSeconds": 60, "missedHeartbeatThreshold": 3,
            "firstNudgeSeconds": 180, "secondNudgeSeconds": 300, "workerRecoverySeconds": 600,
            "maxWorkerRecoveryAttempts": 3, "pmHeartbeatSeconds": 30, "pmRecoverySeconds": 120,
            "auditorHeartbeatSeconds": 30, "maxSupervisorRecoveryAttempts": 3,
        }
        self.policy.write_text(json.dumps(self.defaults), encoding="utf-8")

    def expect(self, action, role, silence, *flags):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--policy", str(self.policy),
             "--role", role, "--silence", str(silence), *flags],
            capture_output=True, text=True, timeout=20)
        self.assertNotIn("Traceback", result.stderr)
        if action is None:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout.strip(), "")
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), action)

    def test_worker_thresholds_and_overdue_progress(self):
        for seconds, action in [(179, "wait"), (180, "nudge-1"), (299, "nudge-1"),
                                (300, "nudge-2"), (599, "nudge-2"), (600, "recover-worker")]:
            with self.subTest(seconds=seconds):
                self.expect(action, "worker", seconds)
        self.expect("recover-worker", "worker", 0, "--overdue", "600")
        self.expect("nudge-2", "worker", 300, "--overdue", "180")

    def test_sent_nudges_are_not_repeated(self):
        self.expect("wait", "worker", 180, "--last-action", "nudge-1")
        self.expect("nudge-2", "worker", 300, "--last-action", "nudge-1")
        self.expect("wait", "worker", 300, "--last-action", "nudge-2")
        self.expect("recover-worker", "worker", 600, "--last-action", "nudge-2")

    def test_registered_waits_and_long_operations(self):
        self.expect("wait", "worker", 600, "--overdue", "900", "--parked")
        self.expect("wait", "worker", 0, "--overdue", "600", "--long-operation")
        self.expect("recover-worker", "worker", 600, "--long-operation")

    def test_sleep_uses_demand_instead_of_heartbeat(self):
        self.expect("wait", "worker", 3600, "--sleeping", "quiet")
        self.expect("request-activation", "worker", 3600, "--sleeping", "eligible")
        self.expect("escalate-pm", "worker", 0, "--sleeping", "overdue")

    def test_sleep_cannot_hide_an_incident_or_suspend_oversight(self):
        for role in ("pm", "auditor"):
            self.expect(None, role, 300, "--sleeping", "quiet")
        for flags in [("--overdue", "1"), ("--failed-attempts", "1"),
                      ("--last-action", "nudge-1"), ("--parked",), ("--long-operation",)]:
            with self.subTest(flags=flags):
                self.expect(None, "worker", 900, "--sleeping", "quiet", *flags)

    def test_independent_monitors_and_recovery_limits(self):
        self.expect("wait", "pm", 119)
        self.expect("request-pm-recovery", "pm", 0, "--overdue", "120")
        self.expect("wait", "auditor", 89)
        for role, seconds, action in [("worker", 600, "recover-worker"),
                                      ("pm", 120, "request-pm-recovery"),
                                      ("auditor", 90, "request-auditor-recovery")]:
            with self.subTest(role=role):
                self.expect(action, role, seconds, "--failed-attempts", "2")
                escalation = "escalate-owner" if role == "worker" else "escalate-ceo"
                self.expect(escalation, role, seconds, "--failed-attempts", "3")
                self.expect(escalation, role, 0, "--failed-attempts", "3")

    def test_overrides_do_not_change_unrelated_recovery_limits(self):
        policy = dict(self.defaults, maxWorkerRecoveryAttempts=1, auditorHeartbeatSeconds=45)
        self.policy.write_text(json.dumps(policy), encoding="utf-8")
        self.expect("escalate-owner", "worker", 600, "--failed-attempts", "1")
        self.expect("wait", "auditor", 134)
        self.expect("request-auditor-recovery", "auditor", 135, "--failed-attempts", "1")

    def test_invalid_arguments_and_policy_are_rejected(self):
        self.expect(None, "worker", -1)
        self.expect(None, "worker", 0, "--overdue", "-1")
        self.expect(None, "worker", 0, "--failed-attempts", "-1")
        self.expect(None, "pm", 120, "--parked")
        self.expect(None, "pm", 120, "--last-action", "nudge-1")
        self.expect(None, "auditor", 90, "--long-operation")
        self.policy.write_text("{", encoding="utf-8")
        self.expect(None, "worker", 600)
