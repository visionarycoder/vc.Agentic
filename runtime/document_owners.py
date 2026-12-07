"""Resolve and transfer temporary ownership of protected suite documents."""

from hashlib import sha256
import json
import time

from assignments import AssignmentPending, REFERENCE, markdown_path, matches, valid_address
from qualify import require


def validate(grant):
    leases = grant.get("documentOwnerLeases", {})
    require(isinstance(leases, dict), "invalid document owner leases")
    for path, lease in leases.items():
        require(markdown_path(path) and isinstance(lease, dict)
                and lease.keys() == {"owner", "expires", "decision"}, "invalid document owner lease")
        owner, expires = lease["owner"], lease["expires"]
        require(valid_address(owner) and owner != "agent/scribe" and owner in grant["operators"]
                and owner == grant["documents"].get(path)
                and type(expires) in (float, int) and 0 < expires < float("inf")
                and matches(REFERENCE, lease["decision"]), "invalid document owner lease")


def record(grant, path, revision, receipt=None):
    lease = grant.get("documentOwnerLeases", {}).get(path, {})
    body = dict(suite=grant["suiteId"], launch=grant["launch"], path=path, revision=revision,
                owner=grant["documents"].get(path), expires=lease.get("expires"),
                decision=lease.get("decision"), receipt=receipt)
    digest = sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return dict(body, reference=f"ownership/{path}@{revision}", sha256=digest)


def lookup(grant, registry, path):
    if path in registry:
        return registry[path][-1]
    if path in grant.get("documentOwnerLeases", {}):
        return record(grant, path, 1)
    return None


def require_scope(grant, registry, scope):
    for path in scope["markdown"]:
        current = lookup(grant, registry, path)
        if current is None:
            continue
        if current["expires"] is not None and time.time() >= current["expires"]:
            raise AssignmentPending("temporary document owner grant expired: " + path)
        if (current["owner"] is None or current["owner"] != scope["owner"]
                or scope["inputs"].get(current["reference"]) != current["sha256"]):
            raise AssignmentPending("refresh the document owner registry binding: " + path)


def changes(grant, successor, registry):
    old, new = (source.get("documentOwnerLeases", {}) for source in (grant, successor))
    paths = sorted(path for path in old.keys() | new.keys() | registry.keys()
                   if old.get(path) != new.get(path)
                   or grant["documents"].get(path) != successor["documents"].get(path))
    for path in paths:
        owner = successor["documents"].get(path)
        require(owner is None or valid_address(owner) and owner != "agent/scribe" and owner in successor["operators"],
                "invalid document owner successor")
    return paths


def reconcile(suite, state, paths, receipt):
    from files import record_effect, revision, target

    for key, proposal in state["proposals"].items():
        path = proposal["path"]
        if (path not in paths or not proposal.get("prepared") or "published" in proposal
                or "supersededBy" in proposal):
            continue
        observed = revision(target(suite, path))
        expected = sha256(proposal["content"].encode()).hexdigest()
        require(observed in (proposal["expected"], expected), "uncertain document publication: " + path)
        if observed == expected:
            proposal["published"] = observed
            record_effect(state, proposal)
            state.setdefault("publications", {})[path] = key
        else:
            proposal["supersededBy"] = receipt


def transfer(grant, successor, registry, paths, receipt):
    for path in paths:
        previous = lookup(grant, registry, path)
        history = registry.setdefault(path, [previous] if previous else [])
        history.append(record(successor, path, previous["revision"] + 1 if previous else 1, receipt))
