"""Exercise the real validator against disposable, synthetic evidence. Never use as a readiness record."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from test_harness_qualification import HarnessQualificationTests, digest, write

RUNTIME = Path(__file__).resolve().parents[1] / "runtime"
sys.path.insert(0, str(RUNTIME))
import qualify


def run(f, governance, validator):
    home, suite = f.root / "host", f.root / "suite"
    suite.mkdir()
    home.mkdir(mode=0o700)
    folder = home / "qualification"
    folder.mkdir()
    f.baseline, f.report, f.receipts = folder / "baseline.json", folder / "report.json", folder / "receipts"
    f.receipts.mkdir()
    env = dict(os.environ, VC_RUNTIME_HOME=str(home), VC_RUNTIME_TOKEN="fixture")

    def call(tool, command, blocked=False):
        result = subprocess.run([sys.executable, RUNTIME / (tool + ".py"), command, "--suite", suite],
                                env=env, capture_output=True, timeout=45)
        if result.returncode != int(blocked) or b"Traceback" in result.stderr:
            raise RuntimeError(command, result.stdout, result.stderr)

    for name in ("scope.json", "delivery.json"):
        shutil.copyfile(governance / "templates/project-delivery" / name, home / name)
    scope = qualify.read(home / "scope.json")
    grant = dict(suiteId=scope["suite"], launch=scope["launch"], governance=str(governance), root=str(suite),
                 validator=str(validator), harnessRevision="fixture", operators={"agent/ceo": qualify.sha256(b"fixture").hexdigest()})
    f.source.update(suite=scope["suite"], governanceRevision="fixture", harnessRevision="fixture",
                    onboardingSha256=digest(governance / "docs/ONBOARDING.md"),
                    policySha256=digest(governance / "templates/agent-context/recovery-policy.json"))
    write(f.baseline, f.source)
    grant_hash = write(home / "grant.json", grant)
    config_hash = write(suite / "framework.json", dict(suiteId=scope["suite"]))
    lock_hash = write(suite / "framework-lock.json", {"repositories": {"governance": {"revision": "fixture"}}})
    call("host", "init")
    call("qualify", "prepare")
    call("host", "start", blocked=True)
    f.cases = qualify.read(f.report)["cases"]
    if len(f.cases) < 53:
        raise ValueError("Expected the complete onboarding table through at least Q53")
    f.record()
    call("qualify", "check")
    call("host", "start", blocked=True)
    write(home / "pm.json", dict(actor="agent/pm", decision="approved", gate="planned",
          reportSha256=digest(f.report), grantSha256=grant_hash, configurationSha256=config_hash,
          lockSha256=lock_hash, deliverySha256=digest(home / "delivery.json"), validatorSha256=digest(validator)))
    call("host", "start")
    qualify.verify(home, suite, grant, "planned")
    (f.receipts / "Q53.evidence").unlink()
    call("host", "restart", blocked=True)
    print(f"Runtime smoke passed with {len(f.cases)} synthetic case records. Live qualification remains separate.")


if __name__ == "__main__":
    fixture = HarnessQualificationTests()
    fixture.setUp()
    try:
        run(fixture, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    finally:
        fixture.doCleanups()
