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


def run(f, governance, validator, provider):
    home, suite = f.root / "host", f.root / "suite"
    suite.mkdir()
    home.mkdir(mode=0o700)
    suite = suite.resolve()
    folder = home / "qualification"
    folder.mkdir()
    f.baseline, f.report, f.receipts = folder / "baseline.json", folder / "report.json", folder / "receipts"
    f.receipts.mkdir()

    def call(tool, command, role="ceo", blocked=False, **payload):
        args = [sys.executable, RUNTIME / (tool + ".py"), command, "--suite", suite]
        if command == "serve":
            args += ["--once", "--role", role]
        if payload:
            write(home / "payload.json", payload)
            args += ["--input", home / "payload.json"]
        env = dict(os.environ, VC_RUNTIME_HOME=str(home), VC_RUNTIME_TOKEN=role)
        result = subprocess.run(args, env=env, capture_output=True, timeout=45)
        if result.returncode != int(blocked) or b"Traceback" in result.stderr:
            raise RuntimeError(command, result.stdout, result.stderr)
        return json.loads(result.stdout)

    for name in ("scope.json", "delivery.json"):
        shutil.copyfile(governance / "templates/project-delivery" / name, home / name)
    scope = qualify.read(home / "scope.json")
    publication, = qualify.read(home / "delivery.json")["ontologies"]
    ontology = suite / publication["path"]
    ontology.parent.mkdir(parents=True)
    approved = (governance / "templates/project-delivery" / publication["path"]).read_bytes()
    roles = [dict(address="agent/" + role, credential=qualify.sha256(role.encode()).hexdigest())
             for role in ("ceo", "pm", "po", "ta", "scribe", "auditor", "supervisor", "sa")]
    roles[-1]["provider"] = "local" if provider else None
    po = next(role for role in roles if role["address"] == "agent/po")
    po.update(provider=None, documents=[publication["path"]])
    providers = ({"local": dict(enabled=True, kind="ollama", model="fixture",
                                url=f"http://127.0.0.1:{provider.server_port}/api/chat")} if provider else {})
    launch = dict(suiteId=scope["suite"], launch=scope["launch"], governance=str(governance), root=str(suite),
                  validator=str(validator), harnessRevision="fixture", roles=roles, providers=providers,
                  planning={
                      "design": dict(kind="architecture", to="agent/sa", message="Design the service"),
                      "discovery": dict(kind="discovery", to="agent/po", message="Approve the business terms")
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
    grant_hash = digest(home / "grant.json")
    call("qualify", "prepare")
    call("host", "readiness", blocked=True)
    call("host", "start", blocked=True)
    f.cases = qualify.read(f.report)["cases"]
    if len(f.cases) < 53:
        raise ValueError("Expected the complete onboarding table through at least Q53")
    f.record()
    call("qualify", "check")
    call("host", "readiness", blocked=True)
    call("host", "start", blocked=True)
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
    call("host", "readiness", "sa", blocked=True)
    call("host", "readiness", blocked=True, gate="planned")
    call("host", "hold", "auditor", reason="review")
    call("host", "readiness", blocked=True)
    call("host", "release", "auditor")
    if call("host", "status") != before:
        raise AssertionError("Readiness changed the stopped runtime")
    call("host", "start")
    task = dict(id="implementation", to="agent/sa", message="Write code")
    call("host", "send", "pm", blocked=True, **task)
    for actor in ("auditor", "supervisor"):
        call("service", "serve", actor)
    call("host", "send", "pm", blocked=True, id="design")
    waiting = call("service", "serve", "pm")
    if waiting.get("waitingForOntology") != ["design"]:
        raise AssertionError("Expected design to wait while discovery is eligible")
    discovery = call("host", "receive", "po")
    if discovery["id"] != "discovery":
        raise AssertionError("Expected discovery without a published ontology")
    call("host", "ack", "po", id=discovery["id"], lease=discovery["lease"], result="Reviewed terms")
    ontology.write_bytes(approved)
    call("host", "send", "pm", blocked=True, id="design")
    call("host", "propose", "po", id=publication["publication"], path=publication["path"],
         content=approved.decode(), expected=digest(ontology))
    call("host", "send", "pm", blocked=True, id="design")
    call("host", "publish", "scribe", id=publication["publication"])
    for _ in range(2):
        call("service", "serve", "pm")
    if not provider:
        design = call("host", "receive", "sa")
        if design["message"] != "Design the service":
            raise AssertionError("Expected the authorized design assignment")
        call("host", "ack", "sa", id=design["id"], lease=design["lease"], result="draft")
    job = call("host", "read", "pm", id="design")
    if job["state"] != "completed" or job["result"] != "draft" or (provider and provider.prompts != ["Design the service"]):
        raise AssertionError("Expected one authorized design dispatch after ontology publication")
    write(home / "pm.json", dict(decision, gate="planned"))
    call("host", "send", "pm", **task)
    ontology.write_bytes(approved + b"Unpublished revision")
    call("host", "send", "pm", blocked=True, **dict(task, id="stale-implementation"))
    if (call("host", "receive", "sa") is not None or
            call("host", "read", "pm", id=task["id"])["state"] != "blocked"):
        raise AssertionError("An obsolete implementation assignment must be blocked")
    ontology.write_bytes(approved)
    replacement = "publication/ontology/orders@2"
    call("host", "propose", "po", id=replacement, path=publication["path"],
         content=approved.decode(), expected=digest(ontology))
    call("host", "publish", "scribe", id=replacement)
    call("host", "send", "pm", blocked=True, **dict(task, id="superseded-publication"))
    (f.receipts / "Q53.evidence").unlink()
    call("host", "readiness", blocked=True)
    call("host", "restart", blocked=True)
    print(f"Runtime smoke passed with {len(f.cases)} synthetic case records. Live qualification remains separate.")


if __name__ == "__main__":
    fixture = HarnessQualificationTests()
    fixture.setUp()
    try:
        governance, validator = (Path(value).resolve() for value in sys.argv[1:3])
        if sys.argv[3:] == ["--manual"]:
            run(fixture, governance, validator, None)
        else:
            with HTTPServer(("127.0.0.1", 0), LocalProvider) as provider:
                provider.prompts = []
                Thread(target=provider.serve_forever, daemon=True).start()
                try:
                    run(fixture, governance, validator, provider)
                finally:
                    provider.shutdown()
    finally:
        fixture.doCleanups()
