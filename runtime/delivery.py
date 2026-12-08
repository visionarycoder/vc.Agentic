"""Scribe-only bridge to the adopted Ifx journal. The host serializes operations."""
import json
from pathlib import Path
import subprocess

from files import revision, target
from qualify import read, require


def execute(home, suite, grant, command, payload, *, expected_generation=None, intake=None):
    adapter = Path(grant["delivery"])
    require(adapter.is_absolute() and adapter.is_file() and not adapter.resolve().is_relative_to(suite),
            "Configure the protected Delivery.dll outside the checkout")
    journal = home / "delivery.db"
    require(not journal.is_symlink(), "Use the local delivery journal")
    identity = [grant["suiteId"], grant["launch"]]
    args = []
    if command in ("init", "generation"):
        args = identity
    elif command == "activate":
        generation = expected_generation
        if generation is None:
            handoff = read(home / "handoff.json")
            generation = handoff["expectedGeneration"]
            require([handoff["suiteId"], handoff["launch"]] == identity, "Invalid authorized handoff")
        require(type(generation) is int and generation >= 0, "Invalid authorized handoff")
        args = [*identity, str(generation)]
    elif command == "advance":
        inputs = intake if intake is not None else home
        args = [inputs / "request.json", inputs / "control.json", inputs / "evidence", suite]
    elif command in ("publish-contract", "promote-release"):
        names = ("contract-publication.json", "contract-artifact.bin") if command == "publish-contract" else (
            "release-promotion.json", "evidence/release-artifact.bin")
        args = [target(home, name) for name in names]
        require(all(path.is_file() for path in args), "Expected protected publication observation and readback bytes")
        observation = read(args[0])
        require([observation["Suite"], observation["Launch"]] == identity, "Wrong suite or launch")
    elif command == "recover-transition":
        require(payload.keys() == {"requestId", "requestSha256"}
                and all(isinstance(value, str) and value.strip() for value in payload.values()),
                "Expected request ID and original SHA-256")
        args = [*identity, payload["requestId"], payload["requestSha256"]]
    elif command == "assignment":
        require(set(payload) == {"item"} and isinstance(payload["item"], str) and payload["item"].strip(),
                "Expected a work item")
        args = [*identity, payload["item"]]
    elif command == "confirm-at":
        observation = read(home / "publication.json")
        sha256 = observation["sha256"]
        require(revision(target(home, "published/" + sha256)) == sha256,
                "missing or changed published record")
        args = [observation[key] for key in ("requestId", "destinationRevision", "sha256")]
    elif command in ("read", "history", "publication-revision", "assess"):
        key = {"publication-revision": "requestId", "assess": "items"}.get(command, "address")
        require(set(payload) == {key}, "Expected " + key)
        args = payload[key] if command == "assess" else [payload[key]]
        require(isinstance(args, list) and args and all(isinstance(x, str) and x.strip() for x in args),
                "Expected nonempty identifiers")
    else:
        require(command == "next", "Unsupported journal operation")
    if command not in ("read", "history", "publication-revision", "assess", "assignment", "recover-transition"):
        require(not payload, "Only protected host records can supply operation inputs")
    result = subprocess.run(["dotnet", adapter, command, journal, *args],
                            cwd=home, capture_output=True, timeout=30)
    require(result.returncode == 0, "Delivery rejected or interrupted. Reconcile before retry.")
    return {"result": json.loads(result.stdout) if result.stdout.strip() else None}
