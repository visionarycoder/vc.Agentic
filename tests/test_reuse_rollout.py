"""Exercise authority boundaries and current evidence for a reuse rollout."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))

from host import digest, encode
import reuse_rollout


class ReuseRolloutTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.home = root / "host"
        self.suite = root / "suite"
        self.home.mkdir()
        (self.home / "verification").mkdir()
        self.suite.mkdir()
        self.decision = dict(reference="duplicate-decision/approved@1", actor="agent/sa", outcome="approved",
                             components=["manager/orders", "engine/transfers"])
        roles = ("sa", "aa/ifx", "aa/manager/orders", "aa/engine/transfers", "observer", "scribe", "pm")
        self.grant = dict(operators={"agent/" + role: role for role in roles})
        self.state = dict(duplicateDecisions={"proposal@1": self.decision}, candidates={}, verificationApprovals={},
                          verificationRuns={}, sourceEffects={})
        self.records = {}
        self.history = {}
        adapter = patch("reuse_rollout.execute", side_effect=self.journal)
        adapter.start()
        self.addCleanup(adapter.stop)
        source = self.completed("ifx-work", "ifx", {self.decision["reference"]: digest(encode(self.decision))},
                                {}, "src/ifx/Formatter.cs")
        self.publish = dict(decision=self.decision["reference"], item="ifx-work", revision=source["Revision"],
                            sha256=source["Sha256"], path="src/ifx/Formatter.cs", capability="surface/ifx/formatter@1")

    def journal(self, home, suite, grant, action, request):
        if action == "read":
            return {"result": self.records.get(request["address"])}
        self.assertEqual(action, "history")
        return {"result": self.history[request["address"]]}

    def work(self, address, data, revision):
        content = encode(data)
        return dict(Address=address, Revision=revision, Sha256=digest(content), Content=content)

    def completed(self, item, component, inputs, dependencies, path):
        address = "work/" + item
        scope = dict(component=component, inputs=inputs)
        self.check(item, scope, dependencies)
        artifact = self.suite / path
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_bytes(b"verified implementation\n")
        worker = "agent/dev/" + component
        candidate = dict(reference=f"candidate/{item}@1", item=item, sha256=digest(item),
                         contributors=[worker], generation=1)
        self.state["candidates"][candidate["reference"]] = candidate
        verification = dict(id=item, reference=f"verification/{item}@1", approval=f"review/{item}@1",
                            candidate=candidate["reference"], generation=1, resultSha256=digest(item + " result"))
        self.state["verificationApprovals"][verification["reference"]] = verification
        log = b"Independent passed test run"
        (self.home / "verification" / (item + ".log")).write_bytes(log)
        self.state["verificationRuns"][item] = dict(exitCode=0, candidate=candidate["reference"],
                                                  sha256=candidate["sha256"], outputSha256=digest(log),
                                                  resultSha256=verification["resultSha256"])
        execution = item + "-execution"
        self.state["sourceEffects"][item] = dict(item=item, execution=execution, state="applied", path=path,
                                                 sha256=digest(artifact.read_bytes()))
        change = dict(Item=item, Kind="implementation", Target="Completed", Execution=execution, Dependencies=dependencies)
        control = dict(Worker=worker, Generation="pm@1", Receipts={
            "candidate": candidate["reference"], "independentVerification": verification["reference"],
            "approvals": verification["approval"]
        })
        result = self.work(address, dict(Change=change, Control=control, AssignedRevision=3), 7)
        assigned = self.work(address, dict(Change=dict(change, Target="Assigned"),
                                           Control=dict(control, Assignment=scope)), 3)
        self.records[address] = result
        self.history[address] = [assigned, result]
        return result

    def check(self, item, scope, dependencies):
        reuse_rollout.check_assignment(self.home, self.suite, self.grant, self.state,
                                       dict(item=item, scope=scope, dependencies=dependencies, kind="implementation"))

    def call(self, method, **request):
        return method(self.home, self.suite, self.grant, self.state, request)

    def authorized(self, method, actor, **request):
        return method(self.home, self.suite, self.grant, actor, self.state, request)

    def available(self):
        entry = self.call(reuse_rollout.publish, **self.publish)
        observation = self.authorized(reuse_rollout.observe_publication, "agent/observer", publication=entry["reference"])
        guidance = self.authorized(reuse_rollout.guide, "agent/sa", publication=entry["reference"],
                                   availability=observation["reference"], guidance="Migrate both approved callers.")
        return entry, guidance

    def test_no_guidance_before_verified_completion_and_observed_surface(self):
        source = self.records["work/ifx-work"]
        incomplete = dict(Revision=6, Sha256="b" * 64, Content=source["Content"])
        with self.assertRaisesRegex(ValueError, "completion is missing or changed"):
            self.call(reuse_rollout.publish, **dict(self.publish, revision=incomplete["Revision"],
                                                   sha256=incomplete["Sha256"]))
        content = self.history["work/ifx-work"][0]["Content"]
        self.records["work/ifx-work"] = self.work("work/ifx-work", json.loads(content), 3)
        current = self.records["work/ifx-work"]
        with self.assertRaisesRegex(ValueError, "complete the authorized implementation"):
            self.call(reuse_rollout.publish, **dict(self.publish, revision=current["Revision"], sha256=current["Sha256"]))
        self.records["work/ifx-work"] = source
        (self.suite / "surface.md").write_text("Available", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "current IFX Surface Area publication"):
            self.authorized(reuse_rollout.guide, "agent/sa", publication="fake", availability="fake",
                            guidance="Premature rollout")
        entry = self.call(reuse_rollout.publish, **self.publish)
        self.assertEqual(self.call(reuse_rollout.publish, **self.publish), entry)
        with self.assertRaisesRegex(ValueError, "independently observed IFX availability"):
            self.authorized(reuse_rollout.guide, "agent/sa", publication=entry["reference"], availability="fake",
                            guidance="Premature rollout")
        with self.assertRaisesRegex(ValueError, "independent observer"):
            self.authorized(reuse_rollout.observe_publication, "agent/sa", publication=entry["reference"])
        self.assertIsNone(self.call(reuse_rollout.read_surface, address=entry["address"])["availability"])
        _, guidance = self.available()
        self.assertEqual(guidance["recipients"], ["agent/aa/manager/orders", "agent/aa/engine/transfers"])
        self.assertEqual(self.call(reuse_rollout.read_surface, address=entry["address"])["availability"],
                         guidance["availability"])

    def test_dispatch_uses_exact_sa_and_consumer_scope(self):
        _, guidance = self.available()
        with self.assertRaisesRegex(ValueError, "consumer is outside"):
            self.authorized(reuse_rollout.issue, "agent/pm", guidance=guidance["reference"],
                            component="manager/other", item="bad-consumer")
        first = self.authorized(reuse_rollout.issue, "agent/pm", guidance=guidance["reference"],
                                component="manager/orders", item="orders-migration")
        args = dict(component="manager/orders", inputs={first["reference"]: first["sha256"]})
        with self.assertRaisesRegex(ValueError, "approved migration tickets govern"):
            self.check("unauthorized", dict(component="manager/other", inputs={}), {"ifx-work": 7})
        with self.assertRaisesRegex(ValueError, "assignment differs"):
            self.check("orders-migration", dict(args, component="manager/other"), {"ifx-work": 7})
        with self.assertRaisesRegex(ValueError, "assignment differs"):
            self.check("orders-migration", dict(args, inputs={first["reference"]: "b" * 64}), {"ifx-work": 7})
        with self.assertRaisesRegex(ValueError, "assignment differs"):
            self.check("orders-migration", args, {"ifx-work": 6})
        self.check("orders-migration", args, {"ifx-work": 7})
        (self.suite / self.publish["path"]).write_bytes(b"provider changed")
        with self.assertRaisesRegex(ValueError, "authorized work effect changed"):
            self.check("orders-migration", args, {"ifx-work": 7})

    def test_reconciliation_requires_each_current_independently_observed_migration(self):
        _, guidance = self.available()
        inventory = {"ifx-work": self.publish["sha256"]}
        self.assertEqual(self.call(reuse_rollout.increment_rollouts, other="a" * 64), {})
        with self.assertRaisesRegex(ValueError, "Scribe rollout reconciliation required"):
            self.call(reuse_rollout.increment_rollouts, **inventory)
        tickets = [self.authorized(reuse_rollout.issue, "agent/pm", guidance=guidance["reference"],
                                   component=component, item=f"consumer-{index}")
                   for index, component in enumerate(guidance["components"])]
        for ticket in tickets:
            with self.assertRaisesRegex(ValueError, "independent migration required"):
                self.call(reuse_rollout.close, guidance=guidance["reference"])
            completed = self.completed(ticket["item"], ticket["component"], {ticket["reference"]: ticket["sha256"]},
                                       {"ifx-work": 7}, f"src/{ticket['item']}/Caller.cs")
            with self.assertRaisesRegex(ValueError, "independent observer"):
                self.authorized(reuse_rollout.record_migration, "agent/pm", ticket=ticket["reference"],
                                revision=completed["Revision"], sha256=completed["Sha256"])
            self.authorized(reuse_rollout.record_migration, "agent/observer", ticket=ticket["reference"],
                            revision=completed["Revision"], sha256=completed["Sha256"])
        result = self.call(reuse_rollout.close, guidance=guidance["reference"])
        self.assertEqual(self.call(reuse_rollout.increment_rollouts, **inventory),
                         {"ifx-work": result["reference"]})
        self.assertEqual(set(result["outcomes"]), set(guidance["components"]))
        self.assertEqual(self.call(reuse_rollout.close, guidance=guidance["reference"]), result)
        self.check("ordinary-later", dict(component="manager/orders", inputs={}), {"ifx-work": 7})
        (self.suite / "src" / "consumer-0" / "Caller.cs").write_bytes(b"changed caller")
        with self.assertRaisesRegex(ValueError, "authorized work effect changed"):
            self.call(reuse_rollout.close, guidance=guidance["reference"])
        with self.assertRaisesRegex(ValueError, "authorized work effect changed"):
            self.call(reuse_rollout.increment_rollouts, **inventory)
        with self.assertRaisesRegex(ValueError, "authorized work effect changed"):
            self.check("ordinary-stale", dict(component="manager/orders", inputs={}), {"ifx-work": 7})


if __name__ == "__main__":
    unittest.main()
