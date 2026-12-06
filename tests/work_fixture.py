"""Stage synthetic protected work records for the runtime exercises."""
from hashlib import sha256
from pathlib import Path
import shutil

from test_harness_qualification import digest, write


class WorkFixture:
    def __init__(self, home, call, suite, launch):
        self.home = Path(home)
        self.call = call
        self.suite = suite
        self.launch = launch
        self.items = {}
        self.evidence = self.home / "evidence"
        self.evidence.mkdir()

    def initialize(self):
        self.call("delivery", "scribe", command="init")
        write(self.home / "handoff.json", dict(suiteId=self.suite, launch=self.launch, expectedGeneration=0))
        self.call("delivery", "scribe", command="activate")

    def register(self, item, worker, message, *, purpose=None, markdown=None, component=None, dependencies=None,
                 owner="agent/pm", preserve=None):
        scope = dict(owner=owner, outcome=message, preserve=preserve or {},
                     messageSha256=sha256(message.encode()).hexdigest(),
                     planSha256=sha256(("plan " + message).encode()).hexdigest(), inputs={}, markdown=markdown or {})
        if component is not None:
            scope["component"] = component
        self.items[item] = dict(revision=0, worker=worker, purpose=purpose, scope=scope,
                                dependencies=dependencies or {}, execution=1, kind="planning" if purpose else "implementation")
        self.advance(item, "Requested")
        self.advance(item, "Defined")

    def assign(self, item, *args, **options):
        if item not in self.items:
            self.register(item, *args, **options)
        if self.items[item]["state"] == "Defined":
            self.advance(item, "Assigned")

    def reassign(self, item):
        self.advance(item, "Blocked")
        self.items[item]["execution"] += 1
        self.advance(item, "Defined")
        self.advance(item, "Assigned")

    def advance(self, item, target, *, confirmation=None, resolution=None, **options):
        work = self.items[item]
        revision = work["revision"]
        worker = "agent/" + work["worker"]
        execution = f"{item}-{work['execution']}"
        actor = worker if target in ("In Progress", "Ready for Review") else "agent/pm"
        request = dict(Item=item, Kind=work["kind"], Target=target, Expected=revision,
                       RequestId=f"{item}/{revision + 1}", Actor=actor, Execution=execution,
                       Generation="pm@1", Dependencies=work["dependencies"])
        keys = ("observation request scope criteria owners assignment reviewerList dependencies plan authority "
                "design planned publication reason revocation resolution reconciliation candidate diff lineage")
        receipts = {key: key + "@1" for key in keys.split()}
        receipts["generation"] = request["Generation"]
        if confirmation is not None:
            receipts["confirmation"] = confirmation
        if resolution is not None:
            receipts["resolution"] = resolution
        digests = {}
        for name in ("scope.json", "delivery.json"):
            shutil.copyfile(self.home / name, self.evidence / name)
            digests[name] = digest(self.evidence / name)
        request_hash = write(self.home / "request.json", request)
        write(self.home / "control.json", dict(Suite=self.suite, Launch=self.launch, Generation="pm@1",
              Manager="agent/pm", Item=item, Kind=work["kind"], Worker=worker, Execution=execution,
              RequestHash=request_hash, Held=False, Receipts=receipts, Digests=digests,
              PlanningPurpose=work["purpose"], Assignment=work["scope"] if target == "Assigned" else None))
        result = self.call("delivery", "scribe", command="advance", **options)
        if not any(options.values()):
            work.update(revision=result["result"]["Revision"], state=target)
        return result

    def start(self, worker, job):
        scope = job["assignment"]["scope"]
        confirmation = self.call("confirm-assignment", worker, id=job["id"], lease=job["lease"],
                                 assignment=job["assignment"]["sha256"], understanding=scope["outcome"],
                                 outcome=scope["outcome"], preserve=list(scope["preserve"]))
        self.advance(job["assignment"]["item"], "In Progress", confirmation=confirmation["receipt"])
        return job
