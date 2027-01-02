"""Isolated host and provider exercises. Fixtures cannot qualify a live installation."""
from contextlib import closing
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

import test_harness_qualification as fixture

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import providers
import qualify


class QualificationTests(unittest.TestCase):
    def test_bind_evidence_and_pm_decision(self):
        f = fixture.HarnessQualificationTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        home, suite = f.root / "home", f.root / "suite"
        suite.mkdir()
        suite = suite.resolve()
        folder = home / "qualification"
        folder.mkdir(parents=True)
        f.baseline.rename(folder / "baseline.json")
        f.baseline = folder / "baseline.json"
        f.report = folder / "report.json"
        f.receipts.rename(folder / "receipts")
        f.receipts = folder / "receipts"
        validator = home / "GovernanceValidator.dll"
        path = "docs/business/ontology.md"
        publication = "publication/ontology@1"
        artifact_hash = "1" * 64
        grant = dict(suiteId="example", launch="launch@1", governance=str(f.root),
                     validator=str(validator), harnessRevision="h1", documents={path: "agent/po"})
        fixture.write(home / "scope.json", dict(suite="example", launch="launch@1"))
        grant_hash = fixture.write(home / "grant.json", grant)
        config_hash = fixture.write(suite / "framework.json", dict(suiteId="example"))
        lock_hash = fixture.write(suite / "framework-lock.json", {"repositories": {"governance": {"revision": "g1"}}})
        self.assertEqual(qualify.evidence(home, suite, grant, prepare=True)["cases"], 25)
        with self.assertRaises(FileExistsError):
            qualify.evidence(home, suite, grant, prepare=True)
        with self.assertRaises(OSError):
            qualify.verify(home, suite, grant)
        f.record()
        record = dict(ontologies=[dict(path=path, publication=publication, sha256=artifact_hash)])
        proposals = {publication: dict(path=path, owner="agent/po", published=artifact_hash)}
        decision = dict(actor="agent/pm", decision="approved", gate="ready", reportSha256=fixture.digest(f.report),
                        grantSha256=grant_hash, configurationSha256=config_hash, lockSha256=lock_hash,
                        deliverySha256=fixture.write(home / "delivery.json", record), validatorSha256=fixture.write(validator, {}))
        fixture.write(home / "pm.json", decision)
        with patch("qualify.subprocess.run") as run:
            run.return_value.returncode = 0
            ready = qualify.verify(home, suite, grant)
            self.assertTrue(ready)
            self.assertIn("ready", run.call_args.args[0])
            with self.assertRaises(qualify.OntologyPrerequisitePending):
                qualify.verify(home, suite, grant, "design")
            for change in (dict(owner="agent/sa"), dict(published="stale"), dict(path="docs/design/ontology.md")):
                with self.assertRaises(qualify.OntologyPrerequisitePending):
                    qualify.verify(home, suite, grant, "design", {publication: dict(proposals[publication], **change)})
            self.assertEqual(ready, qualify.verify(home, suite, grant, "design", proposals))
            self.assertEqual(run.call_args.args[0][-1], str(suite))
            with self.assertRaises(ValueError):
                qualify.verify(home, suite, grant, "planned")
            fixture.write(home / "pm.json", dict(decision, gate="planned"))
            with self.assertRaisesRegex(ValueError, "Scribe publication"):
                qualify.verify(home, suite, grant, "planned")
            self.assertNotEqual(ready, qualify.verify(home, suite, grant, "planned", proposals))
            self.assertIn("planned", run.call_args.args[0])
            run.return_value.returncode = 1
            with self.assertRaises(ValueError):
                qualify.verify(home, suite, grant)
            run.return_value.returncode = 0
            for path in (f.receipts / "auditor.json", suite / "framework.json", validator):
                data = path.read_bytes()
                path.write_bytes(b"{} " if path.name == "auditor.json" else data + b" ")
                with self.assertRaises(ValueError):
                    qualify.verify(home, suite, grant)
                path.write_bytes(data)


class ProviderTests(unittest.TestCase):
    def test_cli_receives_only_message_and_its_credential(self):
        with patch.dict(os.environ, VC_RUNTIME_TOKEN="private", PROVIDER_SECRET="api"), patch("providers.subprocess.run") as run:
            run.return_value.returncode = 1
            for name, flag in (("codex", "exec"), ("claude", "-p"), ("gemini", "--approval-mode"), ("opencode", "run")):
                with self.assertRaises(RuntimeError):
                    providers.dispatch(dict(enabled=True, kind=name, executable=sys.executable, keyEnv="PROVIDER_SECRET"), "--input")
                args, options = run.call_args
                self.assertEqual(args[0][1], flag)
                self.assertNotIn("--input", args[0])
                self.assertEqual(options["input"], b"--input")
                self.assertNotIn("VC_RUNTIME_TOKEN", options["env"])
                self.assertIn("api", options["env"].values())

    def test_limits_and_local_protocols(self):
        requests = []

        class Local(BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                answer = {"message": {"content": "ack"}}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(answer if self.path == "/api/chat" else {"choices": [answer]}).encode())

            def log_message(self, *args):
                pass

        with HTTPServer(("127.0.0.1", 0), Local) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for kind in ("ollama", "openai", "hermes"):
                    path = "/api/chat" if kind == "ollama" else "/v1/chat/completions"
                    config = dict(kind=kind, model="test", maxTokens=4, enabled=True,
                                  url=f"http://127.0.0.1:{server.server_port}{path}")
                    self.assertEqual(providers.dispatch(config, "work"), "ack")
                    self.assertEqual(requests[-1]["messages"], [{"role": "user", "content": "work"}])
                self.assertEqual(requests[0]["options"]["num_predict"], 4)
                self.assertEqual(requests[1]["max_completion_tokens"], 4)
                self.assertEqual(requests[2]["max_tokens"], 4)
                with self.assertRaises(PermissionError):
                    providers.dispatch(dict(config, enabled=False), "work")
                with self.assertRaises(ValueError):
                    providers.dispatch(dict(config, maxCostMicros=1, inputMicrosPerToken=1, outputMicrosPerToken=1), "work")
                with self.assertRaises(ValueError):
                    providers.dispatch(dict(config, url="http://example.com"), "work")
                self.assertEqual(len(requests), 3)
            finally:
                server.shutdown()
                thread.join()


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        import host
        self.host = host
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.home, self.suite = root / "private", root / "suite"
        self.home.mkdir(mode=0o700)
        self.suite.mkdir()
        roles = ["ceo", "pm", "po", "auditor", "supervisor", "scribe", "sa", "aa/manager/orders", "aa/engine/pricing"]
        operators = {"agent/" + key: sha256(key.encode()).hexdigest() for key in roles}
        self.grant = dict(root=str(self.suite), suiteId="test", launch="launch@1", authorityHome=str(root / "authority"),
                          operators=operators, agents={"agent/" + role: None for role in roles if role in ("po", "sa") or role.startswith("aa/")},
                          planning={"design": dict(kind="architecture", to="agent/sa", message="Review interfaces"),
                                    "orders": dict(kind="architecture", to="agent/aa/manager/orders", message="Design orders"),
                                    "discovery": dict(kind="discovery", to="agent/po", message="Find terms")},
                          planningDocuments=["docs/design/system.md"],
                          documents={"test.md": "agent/po", "docs/business/ontology.md": "agent/po",
                                     "docs/design/system.md": "agent/sa", "src/other.md": "agent/sa"})
        fixture.write(self.home / "grant.json", self.grant)
        fixture.write(self.suite / "framework.json", {"suiteId": "test"})
        self.call("init")
        gate = patch("qualify.verify", return_value="test-report")
        self.verify = gate.start()
        self.addCleanup(gate.stop)
        self.call("start")
        self.verify.assert_not_called()
        self.journal = {}
        reader = patch("assignments.resolve", side_effect=self.resolve_assignment)
        reader.start()
        self.addCleanup(reader.stop)
        plans = patch("construction.authorize_assignment", return_value=None)
        plans.start()
        self.addCleanup(plans.stop)

    def call(self, action, role="ceo", **data):
        with patch.dict(os.environ, VC_RUNTIME_TOKEN=role):
            grant, actor = self.host.authenticate(self.home, self.suite)
            return self.host.execute(action, self.home, self.suite, grant, actor, data)

    @unittest.skipUnless(os.name == "nt", "Windows path case")
    def test_authority_accepts_case_variants_of_registered_directories(self):
        from authority import verify

        home = self.home.with_name(self.home.name.upper())
        suite = self.suite.with_name(self.suite.name.upper())
        self.assertNotEqual(str(home), str(self.home))
        self.assertNotEqual(str(suite), str(self.suite))
        verify(home, suite, self.grant, False)

    def test_authority_rejects_different_directories_and_launch(self):
        from authority import verify

        home = self.home.with_name("another-runtime")
        suite = self.suite.with_name("another-checkout")
        home.mkdir()
        suite.mkdir()
        for candidate_home, candidate_suite, grant in (
            (home, self.suite, self.grant),
            (self.home, suite, self.grant),
            (self.home, self.suite, dict(self.grant, launch="launch@2")),
        ):
            with self.subTest(home=candidate_home, suite=candidate_suite, launch=grant["launch"]):
                with self.assertRaisesRegex(ValueError, "different authoritative host"):
                    verify(candidate_home, candidate_suite, grant, False)

    def test_restart_reconciles_a_committed_journal_generation(self):
        (self.home / "delivery.db").touch()
        journal_generation = 1
        activations = []

        def journal(home, suite, grant, command, payload, *, expected_generation=None):
            nonlocal journal_generation
            if command == "generation":
                return {"result": journal_generation}
            self.assertEqual(command, "activate")
            self.assertEqual(expected_generation, journal_generation)
            activations.append(expected_generation)
            journal_generation += 1
            raise OSError("Lost reply after durable writer activation")

        with patch("delivery.execute", side_effect=journal):
            with self.assertRaisesRegex(OSError, "Lost reply"):
                self.call("restart")
            self.assertEqual(self.call("status")["generation"], 1)
            self.call("restart")
            self.assertEqual(self.call("status")["generation"], 2)
            self.call("pause")
            self.call("resume")
            self.assertEqual(self.call("status")["generation"], 2)
            self.assertEqual(activations, [1])

    def resolve_assignment(self, home, suite, grant, item):
        if item not in self.journal:
            raise self.host.assignments.AssignmentPending("work item has no current journal assignment")
        return self.journal[item]

    def assign(self, item, worker, message, *, revision=3, markdown=None, component=None,
               owner="agent/pm", preserve=None):
        purpose = self.grant["planning"].get(item, {}).get("kind")
        scope = dict(owner=owner, outcome=message, preserve=preserve or {},
                     messageSha256=sha256(message.encode()).hexdigest(),
                     planSha256="a" * 64, inputs={}, markdown=markdown or {})
        if component is not None:
            scope["component"] = component
        self.journal[item] = dict(item=item, revision=revision, currentRevision=revision, worker="agent/" + worker,
                                  execution=f"execution-{revision}", generation="pm@1", kind="planning" if purpose else "implementation",
                                  purpose=purpose, state="Assigned", sha256=sha256(f"{item}-{revision}".encode()).hexdigest(),
                                  plan="plan/item@1", dependencies={}, scope=scope)

    def confirm(self, role, job):
        scope = job["assignment"]["scope"]
        return self.call("confirm-assignment", role, id=job["id"], lease=job["lease"],
                         assignment=job["assignment"]["sha256"], understanding=scope["outcome"],
                         outcome=scope["outcome"], preserve=list(scope["preserve"]))

    def test_authority_and_revocation(self):
        with self.assertRaises(ValueError):
            self.call("status", "unknown")
        with self.assertRaises(ValueError):
            self.call("stop", "po")
        self.call("hold", "auditor", reason="audit")
        with self.assertRaises(ValueError):
            self.call("resume")
        self.call("release", "auditor")
        self.call("resume")
        self.call("stop")
        fixture.write(self.home / "grant.json", dict(self.grant, launch="launch@2"))
        with self.assertRaises(ValueError):
            self.call("start")

    def test_host_lifecycle_runs_before_development_qualification(self):
        self.assign("discovery", "po", "Find terms")
        self.call("stop")

        with patch("qualify.verify", side_effect=ValueError("unapproved")) as verify:
            self.assertEqual(self.call("start")["state"], "running")
            self.call("pause")
            self.assertEqual(self.call("resume")["state"], "running")
            self.assertEqual(self.call("restart")["state"], "running")
            verify.assert_not_called()

            with self.assertRaisesRegex(ValueError, "unapproved"):
                self.call("readiness")
            with self.assertRaisesRegex(ValueError, "unapproved"):
                self.call("send", "pm", id="discovery", to="agent/po", message="Find terms")

    def test_activation_deadline_survives_restart_and_fences_claim(self):
        self.assign("waiting", "po", "task")
        self.call("send", "pm", id="waiting", to="agent/po", message="task")
        timer = self.call("read", "pm", id="waiting")["activation"]
        self.call("restart")
        self.assertEqual(self.call("read", "pm", id="waiting")["activation"], timer)
        with patch("time.time", return_value=timer["due"]):
            self.assertIsNone(self.call("receive", "po"))
            self.assertEqual(self.call("recovery-scan", "pm")["activationMisses"], ["waiting"])
            self.assertEqual(self.call("recovery-scan", "pm")["activationMisses"], [])
        incident, = self.call("recovery-incidents", "pm")["workers"]
        self.assertEqual(incident["attempts"], [])
        for revision in range(4, 7):
            self.assign("waiting", "po", "task", revision=revision)
            self.call("retry", "pm", id="waiting")
            binding = self.call("read", "pm", id="waiting")["assignment"]
            report = dict(id="waiting", assignment=binding["sha256"], evidence=f"observer/activation@{revision}")
            with self.assertRaisesRegex(ValueError, "requires pm"):
                self.call("activation-failed", "po", **report)
            self.assertEqual(self.call("activation-failed", "pm", **report),
                             self.call("activation-failed", "pm", **report))
            self.call("restart")
        self.assign("waiting", "po", "task", revision=7)
        for command, data in (("retry", {"id": "waiting"}),
                              ("send", dict(id="other-id", item="waiting", to="agent/po", message="task"))):
            with self.assertRaisesRegex(ValueError, "recovery exhausted"):
                self.call(command, "pm", **data)

    def test_recovery_fences_old_leases(self):
        self.assertEqual(len(self.call("discover", "po")["intake"]), 2)
        job = dict(id="one", to="agent/po", message="task")
        self.assign("one", "po", "task")
        for _ in range(2):
            self.call("send", "pm", **job)
        self.assertEqual(self.verify.call_args.args[3], "planned")
        self.assertEqual(self.call("status")["queued"], 1)
        with self.assertRaises(ValueError):
            self.call("send", "pm", **dict(job, message="replacement"))
        lease = self.call("receive", "po")["lease"]
        self.assertIsNone(self.call("receive", "po"))
        self.call("pause")
        self.call("restart")
        self.assertEqual(self.call("status")["blocked"], 1)
        with self.assertRaisesRegex(ValueError, "reconcile and reassign"):
            self.call("retry", "pm", id="one")
        self.assign("one", "po", "task", revision=6)
        self.call("retry", "pm", id="one")
        current = self.call("receive", "po")["lease"]
        with self.assertRaises(ValueError):
            self.call("ack", "po", id="one", lease=lease, result="stale")
        self.call("ack", "po", id="one", lease=current, result="done")
        self.assertEqual(self.call("status")["responded"], 1)
        self.assertTrue(self.call("audit", "auditor")["valid"])
        with sqlite3.connect(self.home / "runtime.db") as db:
            db.execute("UPDATE events SET detail='{}' WHERE seq=1")
        db.close()
        with self.assertRaises(ValueError):
            self.call("audit", "auditor")

    def test_timeout_requires_supervised_reconciliation(self):
        self.assign("one", "po", "task")
        self.call("send", "pm", id="one", to="agent/po", message="task")
        work = self.call("receive", "po")
        with patch("host.time.time", return_value=work["until"] + 1):
            self.assertEqual(self.call("tick", "supervisor")["expired"], ["one"])
        self.assertIsNone(self.call("receive", "po"))

    def test_owner_scribe_separation_and_conflict(self):
        self.assign("document", "po", "Create test.md", markdown={"test.md": ["create"]})
        self.call("send", "pm", id="document", to="agent/po", message="Create test.md")
        claim = self.call("receive", "po")
        record = dict(id="one", path="test.md", expected=None, content="first", job=claim["id"], lease=claim["lease"])
        with self.assertRaisesRegex(ValueError, "worker confirmation"):
            self.call("propose", "po", **record)
        self.confirm("po", claim)
        self.journal["document"]["state"] = "In Progress"
        with self.assertRaises(ValueError):
            self.call("propose", "scribe", **record)
        self.call("propose", "po", **record)
        with self.assertRaises(ValueError):
            self.call("publish", "po", id="one")
        self.call("publish", "scribe", id="one")
        self.call("propose", "po", **dict(record, id="two", content="second"))
        with self.assertRaises(ValueError):
            self.call("publish", "scribe", id="two")
        self.assertEqual((self.suite / "test.md").read_text(), "first")
        (self.suite / "test.md").write_text("external change")
        with self.assertRaises(ValueError):
            self.call("publish", "scribe", id="one")

    def test_pending_work_is_bound_to_authorization(self):
        for index in (1, 2):
            self.assign(str(index), "po", "work")
            self.call("send", "pm", id=str(index), priority=index, message="work", to="agent/po")
        claim = self.call("receive", "po")
        self.assertEqual(claim["id"], "2")
        self.assertIsNone(self.call("receive", "po"))
        self.verify.return_value = "another PM decision"
        with self.assertRaises(ValueError):
            self.call("ack", "po", id="2", lease=claim["lease"], result="obsolete")

    def test_rebind_interrupt_and_independent_supervision(self):
        self.call("stop")
        next_grant = self.home / "next-grant.json"
        grant_hash = fixture.write(next_grant, dict(self.grant, governance=str(self.home)))
        with self.assertRaises(ValueError):
            self.call("rebind", sha256="bad")
        self.call("rebind", sha256=grant_hash)
        with self.assertRaises(ValueError):
            self.call("start")
        next_grant.replace(self.home / "grant.json")
        with patch.dict(qualify.checker, load_policy=lambda _: dict(pmRecoverySeconds=5, auditorHeartbeatSeconds=5,
                                                                  missedHeartbeatThreshold=2, maxSupervisorRecoveryAttempts=3)):
            with patch("host.time.monotonic", return_value=10):
                self.call("start")
                self.call("pulse", "pm")
                self.call("pulse", "auditor")
            with patch("host.time.monotonic", return_value=16):
                self.assertEqual(self.call("tick", "supervisor")["alerts"], ["agent/pm"])
        self.assertEqual(self.call("status")["state"], "paused")
        with self.assertRaises(ValueError):
            self.call("resume")
        self.call("release", "auditor")
        with patch.dict(qualify.checker, load_policy=lambda _: dict(pmRecoverySeconds=5, auditorHeartbeatSeconds=5,
                                                                  missedHeartbeatThreshold=2, maxSupervisorRecoveryAttempts=3)):
            with patch("host.time.monotonic", return_value=20):
                self.call("resume")
                self.call("pulse", "pm")
                self.call("pulse", "auditor")
            with patch("host.time.monotonic", return_value=26):
                self.assertEqual(self.call("tick", "supervisor")["alerts"], ["agent/pm"])
        old, current = self.call("recovery-incidents", "supervisor")["oversight"]
        self.assertEqual(old["generation"], current["generation"])
        self.assertIn("reconciled", old)
        request = dict(target="agent/pm", id="bounded")
        started = self.call("supervisor-recovery-start", "supervisor", **request)
        with self.assertRaisesRegex(ValueError, "pending recovery"):
            self.call("supervisor-recovery-start", "supervisor", **dict(request, id="parallel"))
        with self.assertRaisesRegex(ValueError, "requires supervisor"):
            self.call("supervisor-recovery-failed", "pm", **request, evidence="observer/failed@1")
        self.call("supervisor-recovery-failed", "supervisor", **request, evidence="observer/failed@1")
        self.assertEqual(self.call("supervisor-recovery-start", "supervisor", **request), started)
        fixture.write(self.home / "grant.json", dict(self.grant, operators={"agent/ceo": "invalid"}))
        with self.assertRaisesRegex(ValueError, "credentials"):
            self.call("status")

    def test_po_discovery_before_implementation(self):
        (self.suite / "docs/business").mkdir(parents=True)
        name = "docs/business/ontology.md"
        self.assign("discovery", "po", "Find terms", markdown={name: ["create"]})
        self.call("send", "pm", id="discovery")
        claim = self.call("receive", "po")
        self.confirm("po", claim)
        self.journal["discovery"]["state"] = "In Progress"
        self.call("propose", "po", id="draft", path=name, expected=None, content="proposal", job=claim["id"], lease=claim["lease"])
        self.assertEqual(self.verify.call_args.args[3], "ready")
        self.call("publish", "scribe", id="draft")
        self.assertEqual(self.verify.call_args.args[3], "ready")

    def test_planning_cannot_authorize_other_work(self):
        def design_ready(home, suite, grant, gate, proposals):
            if gate == "planned":
                raise ValueError("planned decision required")
            return "planning"

        self.verify.side_effect = design_ready
        for request in (dict(id="design", to="agent/sa", message="Write implementation"),
                        dict(id="design", to="agent/po", message="Review interfaces"),
                        dict(id="other", to="agent/sa", message="Review interfaces")):
            with self.assertRaises(ValueError):
                self.call("send", "pm", **request)
        path = "docs/design/system.md"
        self.assign("design", "sa", "Review interfaces", markdown={path: ["create"]})
        self.call("send", "pm", id="design")
        self.assertEqual(self.verify.call_args.args[3], "design")
        claim = self.call("receive", "sa")
        self.assertEqual(claim["message"], "Review interfaces")
        self.call("fail", "sa", id="design", lease=claim["lease"], result="interrupted")
        self.assign("design", "sa", "Review interfaces", revision=6, markdown={path: ["create"]})
        self.call("retry", "pm", id="design")
        claim = self.call("receive", "sa")
        self.confirm("sa", claim)
        self.journal["design"]["state"] = "In Progress"
        (self.suite / "docs/design").mkdir(parents=True)
        with self.assertRaises(ValueError):
            self.call("propose", "sa", id="other", path="src/other.md", expected=None, content="draft",
                      job=claim["id"], lease=claim["lease"])
        self.call("propose", "sa", id="system", path=path, expected=None, content="draft",
                  job=claim["id"], lease=claim["lease"])
        self.call("publish", "scribe", id="system")
        self.assertEqual((self.suite / path).read_text(), "draft")

    def test_design_waits_for_ontology_and_rechecks_on_claim_and_publication(self):
        def pending(home, suite, grant, gate, proposals):
            if gate == "design":
                raise qualify.OntologyPrerequisitePending("awaiting ontology")
            return "test-report"

        path = "docs/design/system.md"
        self.verify.side_effect = pending
        with self.assertRaises(qualify.OntologyPrerequisitePending):
            self.call("send", "pm", id="design")
        self.verify.side_effect = None
        self.assign("design", "sa", "Review interfaces", markdown={path: ["create"]})
        self.call("send", "pm", id="design")
        self.verify.side_effect = pending
        self.assertIsNone(self.call("receive", "sa"))
        self.assertEqual(self.call("read", "pm", id="design")["state"], "blocked")
        with self.assertRaises(qualify.OntologyPrerequisitePending):
            self.call("retry", "pm", id="design")
        self.verify.side_effect = None
        self.assign("design", "sa", "Review interfaces", revision=6, markdown={path: ["create"]})
        self.call("retry", "pm", id="design")
        claim = self.call("receive", "sa")
        self.confirm("sa", claim)
        self.journal["design"]["state"] = "In Progress"
        self.call("propose", "sa", id="draft", path=path, expected=None, content="draft", job=claim["id"], lease=claim["lease"])
        self.verify.side_effect = pending
        with self.assertRaises(qualify.OntologyPrerequisitePending):
            self.call("publish", "scribe", id="draft")

    def test_worker_confirms_approved_outcome_and_every_preservation_criterion(self):
        preserve = {"duplicate-request": dict(expected="A repeated request leaves the balance unchanged.",
                                              verification="TA replays the same request against the frozen candidate.")}
        self.assign("task", "po", "Update the description", preserve=preserve)
        send = dict(id="task", to="agent/po", message="Update the description")
        self.journal["task"]["scope"].pop("preserve")
        with self.assertRaisesRegex(ValueError, "missing approved assignment scope"):
            self.call("send", "pm", **send)
        self.assign("task", "po", "Update the description", preserve=preserve)
        self.call("send", "pm", **send)
        job = self.call("receive", "po")
        confirmation = dict(id=job["id"], lease=job["lease"], assignment=job["assignment"]["sha256"],
                            understanding="I will revise the description.", outcome=job["assignment"]["scope"]["outcome"],
                            preserve=list(preserve))
        with self.assertRaisesRegex(ValueError, "understood outcome"):
            self.call("confirm-assignment", "po", **dict(confirmation, outcome="Alter balance calculations"))
        for keys in ([], ["other"], ["duplicate-request", "duplicate-request"]):
            with self.assertRaisesRegex(ValueError, "preservation criterion"):
                self.call("confirm-assignment", "po", **dict(confirmation, preserve=keys))
        receipt = self.call("confirm-assignment", "po", **confirmation)
        self.assertEqual(self.call("confirm-assignment", "po", **confirmation), receipt)

    def test_dispatch_requires_exact_component_assignment_and_preserves_clarification(self):
        with self.assertRaisesRegex(ValueError, "no current journal assignment"):
            self.call("send", "pm", id="orders")
        self.assign("orders", "aa/engine/pricing", "Design orders", component="engine/pricing")
        with self.assertRaisesRegex(ValueError, "recipient changed"):
            self.call("send", "pm", id="orders")
        self.assign("orders", "aa/manager/orders", "Design orders", component="manager/customers")
        with self.assertRaisesRegex(ValueError, "component differs"):
            self.call("send", "pm", id="orders")
        self.assign("orders", "aa/manager/orders", "Design orders", component="manager/orders", owner="agent/sa")
        self.call("send", "pm", id="orders")
        self.assertIsNone(self.call("receive", "aa/engine/pricing"))
        job = self.call("receive", "aa/manager/orders")
        self.assertEqual(job["assignment"]["scope"]["component"], "manager/orders")
        self.call("ack", "aa/manager/orders", id=job["id"], lease=job["lease"],
                  disposition="needs-clarification", result="Which contract revision?")
        self.assertEqual(self.call("status")["needs-clarification"], 1)
        self.assertEqual(self.call("status")["responded"], 0)
        self.assertEqual(self.call("overview", "pm")["decisions"], [])
        self.assertEqual(self.call("clarifications", "aa/manager/orders"), [])
        issue, = self.call("clarifications", "sa")
        self.assertEqual((issue["assignment"], issue["question"]),
                         (job["assignment"]["sha256"], "Which contract revision?"))
        answer = dict(id="orders", assignment=issue["assignment"], answer="Use the published contract.")
        with self.assertRaisesRegex(ValueError, "assignment owner"):
            self.call("resolve-clarification", "pm", **answer)
        receipt = self.call("resolve-clarification", "sa", **answer)
        self.assertEqual(self.call("resolve-clarification", "sa", **answer), receipt)
        with self.assertRaisesRegex(ValueError, "decision changed"):
            self.call("resolve-clarification", "sa", **dict(answer, answer="Use the draft."))
        self.assign("orders", "aa/manager/orders", "Design orders", revision=8, component="manager/orders", owner="agent/sa")
        with self.assertRaisesRegex(ValueError, "clarification first"):
            self.call("retry", "pm", id="orders")
        with self.assertRaisesRegex(ValueError, "clarification first"):
            self.call("send", "pm", id="alternate", item="orders")
        self.assertFalse(self.host.assignments.valid_address("agent/aa"))
        self.assertFalse(self.host.assignments.valid_address("agent/aa/"))
        self.assertFalse(self.host.assignments.valid_address("agent/aa/manager/*"))

    def test_decision_is_advisory_and_private(self):
        self.assign("task", "po", "private prompt")
        self.call("send", "pm", id="task", to="agent/po", message="private prompt")
        claim = self.call("receive", "po")
        self.call("hold", "auditor", reason="review")
        with self.assertRaises(ValueError):
            self.call("overview", "po")
        issue = dict(id="issue", question="Resume?")
        self.call("escalate", "pm", **issue)
        with self.assertRaises(ValueError):
            self.call("escalate", "pm", id="issue", question="Replacement")
        with self.assertRaises(ValueError):
            self.call("decide", "pm", id="issue", answer="Proceed")
        self.call("decide", id="issue", answer="Proceed")
        with self.assertRaises(ValueError):
            self.call("decide", id="issue", answer="Replacement")
        view = self.call("overview")
        self.assertEqual(view["decisions"][0]["answer"], "Proceed")
        self.assertEqual(view["hold"], "review")
        self.assertNotIn(claim["lease"], json.dumps(view))
        self.assertNotIn("private prompt", json.dumps(view))
        with self.assertRaises(ValueError):
            self.call("resume")

    def test_planning_delivery_requires_the_registered_worker_and_current_evidence(self):
        def advance(worker="agent/sa", target="Assigned", current=True, purpose="architecture"):
            request = dict(Kind="planning", Item="design", Target=target)
            hashes = {k: fixture.write(self.home / k, {}) for k in ("scope.json", "delivery.json")}
            if not current:
                hashes["scope.json"] = "0" * 64
            fixture.write(self.home / "control.json", dict(Suite="test", Launch="launch@1", Manager="agent/pm",
                          Worker=worker, PlanningPurpose=purpose, Assignment=self.journal["design"]["scope"],
                          Receipts={"plan": "plan/item@1"}, RequestHash=fixture.write(self.home / "request.json", request),
                          Digests=hashes))
            return self.call("delivery", "scribe", command="advance")

        def receipt(*_, **__):
            change = json.loads((self.home / "request.json").read_text(encoding="utf-8"))
            control = json.loads((self.home / "control.json").read_text(encoding="utf-8"))
            change["Actor"] = "agent/pm"
            blocked = change["Target"] == "Blocked"
            content = json.dumps(dict(Change=change, Control=control, Notify="Owners" if blocked else "Worker"))
            return {"result": dict(Address="work/design", Revision=4 if blocked else 3,
                                   RequestId="transition/" + change["Target"].lower(),
                                   Content=content, Sha256=sha256(content.encode()).hexdigest())}

        self.assign("design", "sa", "Review interfaces")
        with patch("delivery.execute", side_effect=receipt) as bridge:
            with self.assertRaises(ValueError):
                advance(worker="agent/po")
            with self.assertRaises(ValueError):
                advance(current=False)
            with self.assertRaises(ValueError):
                advance(purpose="discovery")
            bridge.assert_not_called()
            request = {"requestId": "transition/assigned"}
            self.assertIsNone(self.call("agent-notification", "sa", **request))
            committed = advance()
            bridge.assert_called_once()
            self.assertEqual(self.verify.call_args.args[3], "design")
            notification = self.call("agent-notification", "sa", **request)
            self.assertEqual(notification["message"], "architecture/1 DA")
            self.assertEqual(notification["sha256"], committed["result"]["Sha256"])
            self.assertIsNone(self.call("agent-notification", "po", **request))
            self.assertNotIn("architecture/1 DA", committed["result"]["Content"])
            self.assertEqual(advance(), committed)
            self.assertEqual(self.call("agent-notification", "sa", **request), notification)

            bridge.side_effect = None
            bridge.return_value = {"result": dict(committed["result"], Sha256="0" * 64)}
            with self.assertRaisesRegex(ValueError, "agent notification receipt changed"):
                advance()
            self.assertEqual(self.call("agent-notification", "sa", **request), notification)
            bridge.side_effect = receipt

            with closing(sqlite3.connect(self.home / "runtime.db")) as db:
                self.assertTrue(all("architecture/1 DA" not in row[0]
                                    for row in db.execute("SELECT detail FROM events")))
            self.call("hold", "auditor", reason="review")
            with self.assertRaises(ValueError):
                advance()
            advance(target="Blocked")
            self.assertEqual(bridge.call_count, 4)
