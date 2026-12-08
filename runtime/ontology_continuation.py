"""Revalidate an existing planned effect against its installed product outcome."""
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from files import target
from host import digest, require
from ontology_changes import current
from product_priority import inventory
from qualify import read


def version(content):
    marker = content.index("\n---\n", 4)
    lines = re.findall(r"^version:[ \t]+([^\n]+)$", content[:marker], re.M)
    require(len(lines) == 1, "missing or duplicate ontology version in current publication")
    match = re.fullmatch(r"""(?:'([^']+)'|"([^"]+)"|([^\s#]+))[ \t]*(?:#.*)?""", lines[0])
    require(match, "unknown ontology version in current publication")
    return next(value for value in match.groups() if value is not None)


def planned_effect(home, suite, grant, validator, assignment, state):
    scope_path, delivery_path = target(home, "scope.json"), target(home, "delivery.json")
    scope, record = read(scope_path), read(delivery_path)
    outcome = next((name for name, items in inventory(grant).items() if assignment["item"] in items), None)
    require(outcome in scope["outcomes"] and outcome in record["plans"],
            "continued work requires an approved product outcome")
    row = scope["outcomes"][outcome]
    plan = record["plans"][outcome]
    references = {f"{address}@{entry['revision']}": entry["sha256"]
                  for address, entry in plan["ontologyEntries"].items()}
    inputs = assignment["scope"]["inputs"]
    require(row["disposition"] == "required" and references and
            all(inputs.get(ref) == sha256 for ref, sha256 in references.items()),
            "continued work requires all approved outcome ontology inputs")
    domains = set(row["ontologyDomains"])

    def validate(gate, scope, delivery, root):
        result = subprocess.run(["dotnet", str(validator), "--delivery", gate, str(scope), str(delivery), str(root)],
                                capture_output=True, cwd=home, timeout=30)
        require(result.returncode == 0,
                result.stderr.decode(errors="replace").strip() or "Governance rejected continuation evidence")

    with TemporaryDirectory(prefix="ontology-continuation-", dir=home) as tmp:
        archived = Path(tmp).resolve()
        live = []
        scoped = []
        changed = False
        for document in record["ontologies"]:
            path = document["path"]
            prior = state["proposals"].get(document["publication"], {})
            require(grant["documents"].get(path) == "agent/po" and prior.get("path") == path
                    and prior.get("owner") == "agent/po" and prior.get("published") == document["sha256"]
                    and digest(prior["content"]) == document["sha256"], "missing approved historical ontology publication")
            old = target(archived, path)
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_bytes(prior["content"].encode())
            observed = current(suite, state, path)
            latest_id = state["publications"][path]
            replacement = dict(document, publication=latest_id, sha256=observed["published"])
            if replacement["sha256"] != document["sha256"]:
                replacement["version"] = version(observed["content"])
                changed = True
            live.append(replacement)
            relevant = domains.intersection(document["ontologyDomains"])
            if relevant:
                scoped.append(dict(replacement, ontologyDomains=sorted(relevant)))
        require(changed, "continuation requires an authenticated ontology publication change")
        # Recheck the originally authorized full scope against its exact retained publication bytes.
        validate("planned", scope_path, delivery_path, archived)
        observed_path = archived / "current.json"
        observed_path.write_bytes(json.dumps(dict(record, ontologies=live)).encode())
        validate("design", scope_path, observed_path, suite)

        # Validate the unchanged approved plan for the exact assigned outcome against the live checkout.
        # This temporary projection is structural evidence and never replaces the PM-approved records.
        targeted_scope = archived / "scope.json"
        targeted_scope.write_bytes(json.dumps(dict(scope, outcomes={outcome: row})).encode())
        projected = dict(record, scopeSha256=digest(targeted_scope.read_bytes()), firstUseCase=outcome,
                         ontologies=scoped, plans={outcome: plan})
        observed_path.write_bytes(json.dumps(projected).encode())
        validate("planned", targeted_scope, observed_path, suite)
