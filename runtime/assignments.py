"""Resolve work authority from the suite's protected delivery journal."""
from hashlib import sha256
import re

from qualify import require


SLUG = r"[a-z0-9][a-z0-9.-]*"
ADDRESS = rf"agent(?:/{SLUG})+"
COMPONENT = rf"{SLUG}(?:/{SLUG})*"
DIGEST = r"[0-9a-f]{64}"
REFERENCE = r"[^@\s]+@[1-9][0-9]*"


class AssignmentPending(ValueError):
    """The work item has no current assignment usable by this request."""


def valid_address(address):
    return isinstance(address, str) and address != "agent/aa" and bool(re.fullmatch(ADDRESS, address))


def architect_component(address):
    return address.removeprefix("agent/aa/") if re.fullmatch(rf"agent/aa/{COMPONENT}", address) else None


def markdown_path(path):
    return (path.endswith(".md") and "\\" not in path and ":" not in path
            and not {part.casefold() for part in path.split("/")} & {"", ".", "..", ".git"})


def resolve(home, suite, grant, item):
    from delivery import execute

    if not (home / "delivery.db").is_file():
        raise AssignmentPending("work item has no current journal assignment")
    assignment = execute(home, suite, grant, "assignment", {"item": item})["result"]
    if not assignment:
        raise AssignmentPending("work item has no current journal assignment")
    return assignment


def bind(assignment, *, worker, message, purpose, operators):
    require(assignment["state"] == "Assigned", "work item must be Assigned before dispatch")
    require(assignment["worker"] == worker and valid_address(worker), "assignment recipient changed")
    require(assignment["purpose"] == purpose and (assignment["kind"] == "planning") == (purpose is not None),
            "assignment work kind or planning purpose changed")
    scope = assignment["scope"]
    validate_scope(scope, assignment["plan"], worker, operators)
    require(scope["messageSha256"] == sha256(message.encode()).hexdigest(), "assignment instructions changed")
    return fingerprint(assignment)


def validate_scope(scope, plan, worker, operators):
    required = {"owner", "outcome", "preserve", "messageSha256", "planSha256", "inputs", "markdown"}
    require(isinstance(scope, dict) and required <= scope.keys() <= required | {"component"}
            and nonempty(scope["outcome"]), "missing approved assignment scope")
    require(valid_address(scope["owner"]) and scope["owner"] in operators, "missing registered assignment owner")
    require(isinstance(scope["preserve"], dict)
            and all(matches(SLUG, key) and isinstance(criterion, dict)
                    and criterion.keys() == {"expected", "verification"}
                    and all(nonempty(value) for value in criterion.values())
                    for key, criterion in scope["preserve"].items()), "invalid preserved behavior criteria")
    require(matches(REFERENCE, plan) and matches(DIGEST, scope["planSha256"])
            and matches(DIGEST, scope["messageSha256"]), "missing plan revision or assignment digest")
    require(isinstance(scope["inputs"], dict)
            and all(matches(REFERENCE, key) and matches(DIGEST, value)
                    for key, value in scope["inputs"].items()), "invalid assignment inputs")
    require(isinstance(scope["markdown"], dict)
            and all(markdown_path(path) and isinstance(operations, list) and operations
                    and all(operation in ("create", "update") for operation in operations)
                    for path, operations in scope["markdown"].items()), "invalid assignment write scope")
    component = architect_component(worker)
    require(component is None or scope.get("component") == component, "assignment component differs from architect")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def matches(pattern, value):
    return isinstance(value, str) and bool(re.fullmatch(pattern, value))


def fingerprint(assignment):
    return {key: assignment[key] for key in ("item", "revision", "sha256", "execution", "generation")}


def current(home, suite, grant, job, *states):
    if "assignment" not in job:
        raise AssignmentPending("reconcile the unbound legacy message")
    assignment = resolve(home, suite, grant, job["assignment"]["item"])
    if fingerprint(assignment) != job["assignment"] or assignment["state"] not in states:
        raise AssignmentPending("assignment changed, is suspended, or is in the wrong state")
    return assignment
