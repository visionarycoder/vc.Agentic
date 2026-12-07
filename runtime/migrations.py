"""Bind schema migration candidates and independent rehearsal evidence."""

from hashlib import sha256
import json

from assignments import REFERENCE, matches, nonempty
from qualify import checker, read, require


REFERENCES = ("sourceSchema", "targetSchema", "data", "compatibility", "recovery")
CHECKS = {"reconciliation", "mixedVersions", "restart", "restoration"}


def validate_plan(plan):
    if "migration" not in plan:
        return
    scope = plan["migration"]
    require(plan["kind"] == "implementation" and plan["component"].startswith("database/")
            and isinstance(scope, dict) and scope.keys() == {"script", *REFERENCES},
            "an approved database component must define the migration scope")
    script = scope["script"]
    action = plan["paths"].get(script) if isinstance(script, str) else None
    require(action and action["op"] in ("create", "replace")
            and all(matches(REFERENCE, scope[key]) for key in REFERENCES)
            and scope["sourceSchema"] != scope["targetSchema"],
            "pin the migration script, schema revisions, representative data, compatibility and recovery")


def check_rehearsal(path, expected, output_digest):
    raw = path.read_bytes() if path.is_file() else b""
    require(sha256(raw).hexdigest() == output_digest, "controlled run log is missing or changed")
    try:
        result = json.loads(raw, object_pairs_hook=checker["unique_object"])
    except ValueError as error:
        raise ValueError("missing or unreadable migration rehearsal report") from error
    require(isinstance(result, dict) and result.keys() == {"migration", "checks"} and result["migration"] == expected,
            "rehearsal does not match the exact approved migration")
    checks = result["checks"]
    require(isinstance(checks, dict) and checks.keys() == CHECKS
            and all(isinstance(row, dict) and row.keys() == {"outcome", "observation"}
                    and row["outcome"] == "passed" and nonempty(row["observation"]) for row in checks.values()),
            "require passing reconciliation, mixed-version, restart and restoration observations")


def readiness(home, suite, grant, state, request, decision):
    from construction import named
    from delivery import execute
    from provenance import accepted

    fields = {"item", "candidate", "scriptSha256", "sourceSchema", "targetSchema"}
    require(request.keys() == fields and named(request["item"]), "provide the proposed migration and both schema revisions")
    record = execute(home, suite, grant, "read", {"address": "work/" + request["item"]})["result"]
    require(record, "missing completed migration work")
    entry = json.loads(record["Content"])
    receipts = entry["Control"]["Receipts"]
    require(entry["Change"]["Target"] == "Completed" and receipts["candidate"] == request["candidate"],
            "resolve the exact completed migration candidate")
    review = accepted(home, suite, state, request["item"], receipts, decision)
    item = state["candidates"][review["candidate"]]
    migration = item.get("migration")
    require(migration and all(request[key] == migration[key] for key in ("scriptSha256", "sourceSchema", "targetSchema")),
            "promotion inputs differ from the approved migration")
    return dict(candidate=item["reference"], migration=migration, rehearsal=review["reference"],
                approval=review["approval"], proof=review["migration"],
                workRevision=record["Revision"], workSha256=record["Sha256"])


def check_release(home, suite, grant, state, decision):
    from files import revision, target

    observation = read(target(home, "release-promotion.json"))
    proofs = observation.get("MigrationProofs")
    if proofs is None:
        return
    require(isinstance(proofs, dict), "invalid migration promotion proofs")
    if not proofs:
        return
    inventory = read(target(home, "release-migrations.json"))
    require(inventory.keys() == {"releaseSha256", "artifactSha256", "target", "migrations"}
            and inventory["releaseSha256"] == observation["CompletedSha256"]
            and inventory["artifactSha256"] == observation["ArtifactSha256"]
            and inventory["target"] == observation["Target"]
            and isinstance(inventory["migrations"], dict) and inventory["migrations"].keys() == proofs.keys(),
            "migration inventory differs from the approved release and target")
    for item, proposed in inventory["migrations"].items():
        require(isinstance(proposed, dict) and proposed.keys() == {"candidate", "scriptSha256", "sourceSchema", "targetSchema"},
                "invalid release migration inputs")
        binding = readiness(home, suite, grant, state, dict(proposed, item=item), decision)
        script_digest = binding["migration"]["scriptSha256"]
        script = target(home, "evidence/release-migrations/" + script_digest + ".bin")
        require(binding["proof"] == proofs[item] and revision(script) == script_digest,
                "selected release migration bytes differ from the rehearsed digest: " + item)
