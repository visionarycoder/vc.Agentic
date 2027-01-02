"""Exercise the real validator against disposable, synthetic evidence. Never use as a readiness record."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Thread

from test_harness_qualification import HarnessQualificationTests, digest, write

from work_fixture import WorkFixture

RUNTIME = Path(__file__).resolve().parents[1] / "runtime"
sys.path.insert(0, str(RUNTIME))
import qualify


class LocalProvider(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.prompts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["messages"][0]["content"])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"message":{"content":"draft"}}')

    def log_message(self, *args):
        pass


def run(f, governance, validator, adapter, provider):
    home, suite = f.root / "host", f.root / "suite"
    suite.mkdir()
    home.mkdir(mode=0o700)
    suite = suite.resolve()
    folder = home / "qualification"
    folder.mkdir()
    f.baseline, f.report, f.receipts = folder / "baseline.json", folder / "report.json", folder / "receipts"
    f.receipts.mkdir()

    def call(tool, action, role="ceo", blocked=False, **payload):
        args = [sys.executable, RUNTIME / (tool + ".py"), action, "--suite", suite]
        if action == "serve":
            args += ["--once", "--role", role]
        if payload:
            write(home / "payload.json", payload)
            args += ["--input", home / "payload.json"]
        env = dict(os.environ, VC_RUNTIME_HOME=str(home), VC_RUNTIME_TOKEN=role)
        result = subprocess.run(args, env=env, capture_output=True, timeout=45)
        if result.returncode != int(blocked) or b"Traceback" in result.stderr:
            raise RuntimeError(action, result.stdout, result.stderr)
        return json.loads(result.stdout)

    for name in ("scope.json", "delivery.json"):
        shutil.copyfile(governance / "templates/project-delivery" / name, home / name)
    scope = qualify.read(home / "scope.json")
    publication, = qualify.read(home / "delivery.json")["ontologies"]
    ontology = suite / publication["path"]
    ontology.parent.mkdir(parents=True)
    approved = (governance / "templates/project-delivery" / publication["path"]).read_bytes()
    roles = [dict(address="agent/" + role, credential=qualify.sha256(role.encode()).hexdigest())
             for role in ("ceo", "pm", "po", "ta", "scribe", "auditor", "supervisor",
                          "aa/manager/orders", "aa/engine/pricing", "dev/manager/orders", "aa/fixture")]
    for role in roles[7:]:
        role["provider"] = "local" if role["address"] == "agent/aa/manager/orders" and provider else None
    po = next(role for role in roles if role["address"] == "agent/po")
    po.update(provider=None, documents=[publication["path"]])
    next(role for role in roles if role["address"] == "agent/pm")["provider"] = None
    providers = ({"local": dict(enabled=True, kind="ollama", model="fixture",
                                url=f"http://127.0.0.1:{provider.server_port}/api/chat")} if provider else {})
    launch = dict(suiteId=scope["suite"], launch=scope["launch"], governance=str(governance), root=str(suite),
                  validator=str(validator), delivery=str(adapter), harnessRevision="fixture", roles=roles, providers=providers,
                  authorityHome=str(f.root.resolve() / "authority"),
                  planning={
                      "design": dict(kind="architecture", to="agent/aa/manager/orders", message="Design the service"),
                      "discovery": dict(kind="discovery", to="agent/po", message="Approve the business terms"),
                      "refresh": dict(kind="discovery", to="agent/po", message="Recheck the business terms"),
                      "schedule": dict(kind="planning", to="agent/pm", message="Sequence work")
                  })
    f.source.update(suite=scope["suite"], governanceRevision="fixture", harnessRevision="fixture",
                    onboardingSha256=digest(governance / "docs/ONBOARDING.md"),
                    policySha256=digest(governance / "templates/agent-context/recovery-policy.json"))
    write(f.baseline, f.source)
    config_hash = write(suite / "framework.json", dict(suiteId=scope["suite"]))
    lock_hash = write(suite / "framework-lock.json", {"repositories": {"governance": {"revision": "fixture"}}})
    for invalid in (roles[1:], [*roles, roles[0]],
                    [dict(roles[0], documents=["../other.md"]), *roles[1:]],
                    [*roles[:-1], dict(roles[-1], credential=roles[0]["credential"])]):
        write(home / "launch.json", dict(launch, roles=invalid))
        call("service", "provision", blocked=True)
    write(home / "launch.json", launch)
    call("service", "provision", "pm", blocked=True)
    if (home / "grant.json").exists():
        raise AssertionError("Invalid launch should leave no active grant")
    call("service", "provision")

    def work_call(action, role="ceo", denied=False, **payload):
        return call("host", action, role, blocked=denied, **payload)

    work = WorkFixture(home, work_call, scope["suite"], scope["launch"])
    work.initialize()
    grant_hash = digest(home / "grant.json")
    call("qualify", "prepare")
    call("host", "readiness", blocked=True)
    if call("host", "start")["state"] != "running":
        raise AssertionError("The CEO can start the host before development qualification")
    call("host", "readiness", blocked=True)
    call("host", "send", "pm", blocked=True, id="unqualified", to="agent/po", message="Find terms")
    call("host", "stop")
    f.cases = qualify.read(f.report)["cases"]
    if len(f.cases) < 53:
        raise ValueError("Expected the complete onboarding table through at least Q53")
    f.record()
    call("qualify", "check")
    call("host", "readiness", blocked=True)
    call("host", "start")
    call("host", "readiness", blocked=True)
    call("host", "stop")
    decision = dict(actor="agent/pm", decision="approved", gate="ready",
                    reportSha256=digest(f.report), grantSha256=grant_hash, configurationSha256=config_hash,
                    lockSha256=lock_hash, deliverySha256=digest(home / "delivery.json"),
                    validatorSha256=digest(validator))
    write(home / "pm.json", decision)
    before = call("host", "status")
    expected = qualify.sha256(json.dumps(decision, sort_keys=True).encode()).hexdigest()
    for role in ("ceo", "pm", "auditor"):
        view = call("host", "readiness", role)
        if (view["scope"], view["gate"], view["decisionSha256"], view["state"]) != (
                "development", "ready", expected, "stopped"):
            raise AssertionError("Readiness must identify the verified development decision")
    call("host", "readiness", "aa/manager/orders", blocked=True)
    call("host", "readiness", blocked=True, gate="planned")
    call("host", "hold", "auditor", reason="review")
    call("host", "readiness", blocked=True)
    call("host", "release", "auditor")
    if call("host", "status") != before:
        raise AssertionError("Readiness changed the stopped runtime")
    call("host", "start")
    task = dict(id="implementation", to="agent/dev/manager/orders", message="Write code")
    call("host", "send", "pm", blocked=True, **task)
    call("host", "send", "pm", blocked=True, id="discovery")
    work.assign("discovery", "po", "Approve the business terms", purpose="discovery",
                markdown={publication["path"]: ["update"]})
    work.assign("schedule", "pm", "Sequence work", purpose="planning")
    call("host", "send", "pm", id="schedule")
    schedule = work.start("pm", call("host", "receive", "pm"))
    call("host", "ack", "pm", id=schedule["id"], lease=schedule["lease"], disposition="submitted", result="Sequenced")
    for actor in ("auditor", "supervisor"):
        call("service", "serve", actor)
    call("host", "send", "pm", blocked=True, id="design")
    waiting = call("service", "serve", "pm")
    if waiting.get("waitingForOntology") != ["design"]:
        raise AssertionError("Expected design to wait while discovery is eligible")
    discovery = call("host", "receive", "po")
    if discovery["id"] != "discovery":
        raise AssertionError("Expected discovery without a published ontology")
    work.advance("discovery", "In Progress", denied=True)
    work.start("po", discovery)
    ontology.write_bytes(approved)
    call("host", "send", "pm", blocked=True, id="design")
    call("host", "propose", "po", id=publication["publication"], path=publication["path"],
         content=approved.decode(), expected=digest(ontology), job=discovery["id"], lease=discovery["lease"])
    call("host", "send", "pm", blocked=True, id="design")
    call("host", "publish", "scribe", id=publication["publication"])
    call("host", "ack", "po", id=discovery["id"], lease=discovery["lease"],
         disposition="submitted", result="Reviewed terms")
    work.assign("design", "aa/manager/orders", "Design the service", purpose="architecture", component="manager/orders",
                owner="agent/po", preserve={"order-terms": dict(expected="Published terms retain their meaning.",
                                                                verification="Compare against the approved ontology.")})
    call("host", "send", "pm", blocked=True, id="wrong", item="design", to="agent/aa/engine/pricing")
    for _ in range(2):
        call("service", "serve", "pm")
    if not provider:
        if call("host", "receive", "aa/engine/pricing") is not None:
            raise AssertionError("Design was routed to the wrong component")
        design = call("host", "receive", "aa/manager/orders")
        if design["message"] != "Design the service":
            raise AssertionError("Expected the authorized design assignment")
        original = design["assignment"]["sha256"]
        call("host", "confirm-assignment", "aa/manager/orders", blocked=True, id=design["id"], lease=design["lease"],
             assignment=original, understanding=design["message"], outcome=design["message"], preserve=[])
        call("host", "ack", "aa/manager/orders", id=design["id"], lease=design["lease"],
             disposition="needs-clarification", result="Which published terms govern this design?")
        service = call("service", "serve", "pm")
        if (service.get("waitingForClarification") != ["design"]
                or call("host", "overview", "pm")["decisions"]):
            raise AssertionError("Routine clarification must wait with the PM without an automatic CEO decision")
        call("host", "retry", "pm", blocked=True, id=design["id"])
        work.advance("design", "In Progress", denied=True)
        issue, = call("host", "clarifications", "po")
        resolution = call("host", "resolve-clarification", "po", id=design["id"], assignment=issue["assignment"],
                          answer="Use the approved ontology for this launch.")["receipt"]
        work.advance("design", "Blocked")
        work.advance("design", "Defined", denied=True)
        work.advance("design", "Defined", resolution=resolution)
        work.items["design"]["execution"] += 1
        work.advance("design", "Assigned")
        call("host", "retry", "pm", id=design["id"])
        fresh = call("host", "receive", "aa/manager/orders")
        if fresh["assignment"]["sha256"] == original or fresh["lease"] == design["lease"]:
            raise AssertionError("A clarification requires a fresh assignment and lease")
        work.start("aa/manager/orders", fresh)
        call("host", "ack", "aa/manager/orders", id=fresh["id"], lease=fresh["lease"], result="draft")
    job = call("host", "read", "pm", id="design")
    if job["state"] != "responded" or job["result"] != "draft" or (provider and provider.prompts != ["Design the service"]):
        raise AssertionError("Expected one authorized design dispatch after ontology publication")
    write(home / "pm.json", dict(decision, gate="planned"))
    work.assign("implementation", "dev/manager/orders", "Write code")
    call("host", "send", "pm", **task)
    ontology.write_bytes(approved + b"Unpublished revision")
    call("host", "send", "pm", blocked=True, **dict(task, id="stale-implementation"))
    if (call("host", "receive", "dev/manager/orders") is not None or
            call("host", "read", "pm", id=task["id"])["state"] != "blocked"):
        raise AssertionError("An obsolete implementation assignment must be blocked")
    ontology.write_bytes(approved)
    replacement = "publication/ontology/orders@2"
    work.assign("refresh", "po", "Recheck the business terms", purpose="discovery",
                markdown={publication["path"]: ["update"]})
    call("host", "send", "pm", id="refresh")
    refreshed = work.start("po", call("host", "receive", "po"))
    call("host", "propose", "po", id=replacement, path=publication["path"],
         content=approved.decode(), expected=digest(ontology), job=refreshed["id"], lease=refreshed["lease"])
    call("host", "publish", "scribe", id=replacement)
    call("host", "send", "pm", blocked=True, **dict(task, id="superseded-publication"))
    (f.receipts / "Q53.evidence").unlink()
    call("host", "readiness", blocked=True)
    if call("host", "restart")["state"] != "running":
        raise AssertionError("The CEO can restart the host with missing qualification evidence")
    call("host", "readiness", blocked=True)
    call("host", "send", "pm", blocked=True, id="unqualified", to="agent/po", message="Find terms")
    print(f"Runtime smoke passed with {len(f.cases)} synthetic case records. Live qualification remains separate.")


if __name__ == "__main__":
    fixture = HarnessQualificationTests()
    fixture.setUp()
    try:
        governance, validator, adapter = (Path(value).resolve() for value in sys.argv[1:4])
        if sys.argv[4:] == ["--manual"]:
            run(fixture, governance, validator, adapter, None)
        else:
            with HTTPServer(("127.0.0.1", 0), LocalProvider) as provider:
                provider.prompts = []
                Thread(target=provider.serve_forever, daemon=True).start()
                try:
                    run(fixture, governance, validator, adapter, provider)
                finally:
                    provider.shutdown()
    finally:
        fixture.doCleanups()
