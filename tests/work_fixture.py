"""Stage synthetic protected work records for the runtime exercises."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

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

    def stage_plan(self, item, worker, *, kind="implementation", component="fixture", increment=None,
                   surface=None, inputs=None, paths=None, reuse=None, verifies=None, answers=None, review=True, approve=True):
        grant = json.loads((self.home / "grant.json").read_bytes())
        suite = Path(grant["root"])
        if not (suite / ".git").exists():
            subprocess.run(["git", "-C", suite, "init", "-q"], check=True, capture_output=True)
        surface = surface or grant.get("surfaceArea", "surface.md")
        surface_path = suite / surface
        if not surface_path.exists():
            surface_path.parent.mkdir(parents=True, exist_ok=True)
            surface_path.write_text("# Synthetic Surface Area\n", encoding="utf-8")
        baseline = digest(surface_path)
        increment = increment or "work-" + sha256(item.encode()).hexdigest()[:20]
        reviewer = "aa/" + component
        if review:
            self.call("review-increment", reviewer, id=increment, path=surface, sha256=baseline)
            self.call("start-increment", "pm", id=increment)
        if paths is None:
            root = {"operations": "infra", "verification": "tests"}.get(kind, "src")
            name = root + "/fixture-" + sha256(item.encode()).hexdigest()[:12] + ".txt"
            (suite / root).mkdir(exist_ok=True)
            paths = {name: {"op": "create", "sha256": None}}
        body = dict(item=item, plan=f"plan/{item}@1", component=component, worker="agent/" + worker,
                    kind=kind, increment=increment, inputs={surface: baseline, **(inputs or {})},
                    surface=surface, answers=["Synthetic fixture evidence"] * 5 if answers is None else answers,
                    reuse=dict(decision="create", suitable=[], rationale="Synthetic empty baseline") if reuse is None else reuse,
                    paths=paths)
        approver = reviewer
        if kind == "verification":
            approver = "ta"
            body["verifies"] = verifies or []
        elif kind == "operations" and not component.startswith("infrastructure/"):
            approver = "devops-architect"
        folder = self.home / "construction"
        folder.mkdir(exist_ok=True)
        tmp = folder / "fixture-plan.json"
        sha256_value = write(tmp, body)
        tmp.replace(folder / (sha256_value + ".json"))
        if approve:
            self.call("approve-construction", approver, id=item, plan=body["plan"], planSha256=sha256_value)
        return dict(plan=body["plan"], planSha256=sha256_value, body=body, approver=approver)

    def register(self, item, worker, message, *, purpose=None, markdown=None, component=None, dependencies=None,
                 owner="agent/pm", preserve=None, construction=None, kind=None):
        kind = kind or ("planning" if purpose else "implementation")
        if kind not in ("planning", "integration") and construction is None:
            construction = self.stage_plan(item, worker, kind=kind, component=component or "fixture")
        if construction is not None:
            component = construction["body"]["component"]

        scope = dict(owner=owner, outcome=message, preserve=preserve or {},
                     messageSha256=sha256(message.encode()).hexdigest(),
                     planSha256=sha256(("plan " + message).encode()).hexdigest(), inputs={}, markdown=markdown or {})
        if component is not None:
            scope["component"] = component
        plan = construction["plan"] if construction else "plan@1"
        if construction:
            scope["planSha256"] = construction["planSha256"]
        self.items[item] = dict(revision=0, worker=worker, purpose=purpose, scope=scope, plan=plan,
                                dependencies=dependencies or {}, execution=1, kind=kind)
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

    def advance(self, item, target, *, confirmation=None, resolution=None, receipts=None, **options):
        work = self.items[item]
        revision = work["revision"]
        worker = "agent/" + work["worker"]
        execution = f"{item}-{work['execution']}"
        actor = worker if target in ("In Progress", "Ready for Review") else "agent/pm"
        generation = self.call("delivery", "scribe", command="generation")["result"]
        request = dict(Item=item, Kind=work["kind"], Target=target, Expected=revision,
                       RequestId=f"{item}/{revision + 1}", Actor=actor, Execution=execution,
                       Generation=f"pm@{generation}", Dependencies=work["dependencies"])
        keys = ("observation request scope criteria owners assignment reviewerList dependencies plan authority "
                "design planned publication reason revocation resolution reconciliation candidate diff lineage")
        receipts = {**{key: key + "@1" for key in keys.split()}, "plan": work["plan"], **(receipts or {})}
        receipts["generation"] = request["Generation"]
        if confirmation is not None:
            receipts["confirmation"] = confirmation
        if resolution is not None:
            receipts["resolution"] = resolution
        digests = {}
        for name in ("scope.json", "delivery.json"):
            shutil.copyfile(self.home / name, self.evidence / name)
            digests[name] = digest(self.evidence / name)
        manifest = self.evidence / "change-set.lsi.json"
        if (self.home / manifest.name).exists():
            shutil.copyfile(self.home / manifest.name, manifest)
        if manifest.exists():
            digests[manifest.name] = digest(manifest)
        request_hash = write(self.home / "request.json", request)
        write(self.home / "control.json", dict(Suite=self.suite, Launch=self.launch, Generation=request["Generation"],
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
