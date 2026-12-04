"""Cross-repository acceptance fixture. Never run against a live suite."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
adapter = root / "samples/delivery/bin/Release/net10.0/Delivery.dll"
governance = Path(sys.argv[1]).resolve()


def check_governance_links():
    # Check compatibility with the supplied adoption, without fetching external references.
    documents = [root / "AGENTS.md", root / "README.md", root / "samples/delivery/README.md"]
    for folder in (root / ".agents/skills", root / "templates"):
        documents.extend(folder.rglob("*.md"))
    links = re.compile(r"vc\.Governance/blob/[^/]+/([^#)\s]+)(?:#([^)]+))?\)")
    count = 0
    for source in documents:
        for name, anchor in links.findall(source.read_text(encoding="utf-8-sig")):
            path = (governance / name).resolve()
            if not path.is_relative_to(governance) or not path.is_file():
                raise RuntimeError(f"{source}: missing Governance reference {name}")
            if anchor:
                headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8-sig"), re.M)
                if anchor not in {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in headings}:
                    raise RuntimeError(f"{source}: missing Governance section {name}#{anchor}")
            count += 1
    if not count:
        raise RuntimeError("No Governance references found")
    print(f"Resolved {count} Governance references.")


check_governance_links()
templates = governance / "templates"
delivery = templates / "project-delivery"
qualify = runpy.run_path(str(root / ".agents/skills/harness-qualification/scripts/qualify.py"))
cases = qualify["cases_from"]((governance / "docs/ONBOARDING.md").read_bytes())
if len(cases) < 41:
    raise RuntimeError("Adopted onboarding is missing delivery exercises")


def run(*args, reject=None):
    result = subprocess.run(["dotnet", str(adapter), *map(str, args)], capture_output=True, text=True)
    if reject is None:
        result.check_returncode()
    elif result.returncode != 1 or reject not in result.stderr:
        raise RuntimeError(f"Expected {reject}, received {result.stdout} {result.stderr}")
    return result.stdout.strip()


def check(condition):
    if not condition:
        raise AssertionError("Delivery fixture mismatch")


def advance(item, revision, target, *, worker=False, kind="contract", execution="run1",
            dependencies=None, omit=None, held=False, candidate="build@1", reject=None, generation="pm@1"):
    request = dict(Item=item, Kind=kind, Target=target, Expected=revision, RequestId=f"{item}-{revision}",
                   Actor="developer" if worker else "manager", Execution=execution, Generation=generation,
                   Dependencies=dependencies or {})
    keys = "observation request scope criteria owners assignment reviewerList dependencies plan authority diff lineage approvals independentVerification reconciliation resolution revocation reason invalidation planned publication lsi integrated"
    receipts = {key: key + "@1" for key in keys.split() if key != omit}
    receipts.update(candidate=candidate, generation="pm@1")
    digests = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in evidence.iterdir()}
    action.write_bytes(json.dumps(request).encode())
    control.write_text(json.dumps(dict(Suite="orders", Launch="decision/launch@1", Generation="pm@1",
        Manager="manager", Item=item, Kind=kind, Worker="developer", Execution=execution,
        RequestHash=hashlib.sha256(action.read_bytes()).hexdigest(), Held=held, Receipts=receipts, Digests=digests)))
    return run("advance", db, action, control, evidence, reject=reject)


with tempfile.TemporaryDirectory() as folder:
    db, action, control = (Path(folder) / name for name in ("store.db", "request.json", "control.json"))
    evidence = Path(folder) / "evidence"
    evidence.mkdir()
    for source in [delivery / "scope.json", delivery / "delivery.json", templates / "logical-software-integrity/change-set.lsi.json"]:
        (evidence / source.name).write_bytes(source.read_bytes())
    for _ in range(2):
        run("init", db, "orders", "decision/launch@1")
    run("init", db, "orders", "decision/launch@2", reject="Request ID")
    for address in ("suite", "intake/ontology", "intake/discovery"):
        check(json.loads(run("read", db, address))["Revision"] == 1)
    run("integrity", templates / "logical-software-integrity/change-set.lsi.json")
    for gate in ("ready", "planned", "integrated", "closed"):
        run("gate", gate, delivery / "scope.json", delivery / "delivery.json")
    changed = json.loads((delivery / "delivery.json").read_text())
    changed["runs"]["UC1"]["mode"] = "substitute"
    action.write_text(json.dumps(changed))
    run("gate", "integrated", delivery / "scope.json", action, reject="Substitutes")
    service = dict(kind="service", dependencies={"contract": 7})
    advance("service", 0, "Requested", **service)
    advance("service", 1, "Defined", **service)
    advance("service", 2, "Assigned", reject="Missing or stale dependency", **service)
    first = advance("contract", 0, "Requested")
    check(first == advance("contract", 0, "Requested"))
    advance("contract", 0, "Defined", reject="Request ID conflict")
    advance("contract", 1, "Defined", worker=True, reject="Expected actor")
    advance("contract", 1, "Defined", generation="pm@0", reject="Obsolete")
    advance("contract", 1, "Defined")
    ready = json.loads(run("assess", db, "service", "contract"))
    check([r["dependenciesReady"] for r in ready] == [False, True])
    advance("contract", 2, "Assigned", held=True, reject="Blocking hold")
    advance("contract", 2, "Assigned")
    advance("contract", 3, "In Progress", worker=True, execution="late", reject="Reconcile")
    advance("contract", 3, "In Progress", worker=True, omit="publication")
    advance("contract", 4, "Ready for Review", worker=True)
    advance("contract", 5, "Accepted", candidate="build@2", reject="Changed candidate")
    advance("contract", 5, "Accepted", omit="lsi", reject="lsi")
    manifest = evidence / "change-set.lsi.json"
    original = manifest.read_bytes()
    manifest.write_bytes(original.replace(b'"verified"', b'"working"'))
    advance("contract", 5, "Accepted", reject="verified LSI")
    manifest.write_bytes(original)
    advance("contract", 5, "Accepted")
    advance("contract", 6, "Completed")
    check(json.loads(run("assess", db, "service"))[0]["dependenciesReady"])
    advance("service", 2, "Assigned", omit="publication", reject="publication", **service)
    advance("service", 2, "Assigned", **service)
    advance("contract", 7, "Blocked", held=True)
    advance("service", 3, "In Progress", worker=True, reject="stale dependency", **service)
    advance("service", 3, "Blocked", held=True, **service)
    advance("service", 4, "Defined", kind="service")
    advance("service", 5, "Assigned", kind="service", reject="Retired execution")
    advance("service", 5, "Assigned", kind="service", execution="run2")
    advance("service", 6, "In Progress", kind="service", worker=True, execution="run1", reject="Reconcile")
    check(json.loads(run("read", db, "work/service"))["Revision"] == 6)
    run("confirm", db, "bootstrap/discovery", reject="out-of-order")
    pending = json.loads(run("next", db))
    check(pending["RequestId"] == "bootstrap")
    run("confirm", db, pending["RequestId"])
    check(json.loads(run("next", db))["RequestId"] == "bootstrap/ontology")
    # Competing writer exercise in the disposable store. Production uses one Scribe.
    attempts = []
    for suffix in ("a", "b"):
        request = json.loads(action.read_bytes())
        request.update(Item="race", Target="Requested", Expected=0, Actor="manager", RequestId="race-" + suffix)
        observed = json.loads(control.read_bytes())
        request_file = Path(folder) / ("race-" + suffix + ".json")
        control_file = Path(folder) / ("observation-" + suffix + ".json")
        request_file.write_bytes(json.dumps(request).encode())
        observed.update(Item="race", RequestHash=hashlib.sha256(request_file.read_bytes()).hexdigest())
        control_file.write_text(json.dumps(observed))
        attempts.append(["dotnet", str(adapter), "advance", db, request_file, control_file, evidence])
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda cmd: subprocess.run(cmd, capture_output=True, text=True), attempts))
    check(sorted(r.returncode for r in results) == [0, 1])
    check(any("Stale work item" in r.stderr or "Record revision changed" in r.stderr for r in results))
    check(json.loads(run("read", db, "work/race"))["Revision"] == 1)
print(f"PASS delivery fixture, {len(cases)} cases discovered. Live qualification is separate.")
