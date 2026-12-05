"""Scribe-only bridge to the adopted Ifx journal. The host serializes operations."""
import json
from pathlib import Path
import subprocess

from qualify import read, require
from files import revision, target
from host import encode


def published(home, sha256):
    require(revision(target(home, "published/" + sha256)) == sha256, "missing or changed published record")


def execute(home, suite, grant, command, payload, *, expected_generation=None):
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
            require([handoff["suiteId"], handoff["launch"]] == identity
                    and type(generation) is int and generation >= 0, "Invalid authorized handoff")
        args = [*identity, str(generation)]
    elif command == "advance":
        args = [home / "request.json", home / "control.json", home / "evidence"]
    elif command == "confirm-at":
        observation = read(home / "publication.json")
        published(home, observation["sha256"])
        args = [observation[key] for key in ("requestId", "destinationRevision", "sha256")]
    elif command == "contract-publication":
        require(payload.keys() == {"dependencies"} and isinstance(payload["dependencies"], dict),
                "Expected contract dependencies")
        args = [encode(payload["dependencies"])]
    elif command in ("read", "history", "publication-revision", "assess"):
        key = {"publication-revision": "requestId", "assess": "items"}.get(command, "address")
        require(set(payload) == {key}, "Expected " + key)
        args = payload[key] if command == "assess" else [payload[key]]
        require(isinstance(args, list) and args and all(isinstance(x, str) and x.strip() for x in args),
                "Expected nonempty identifiers")
    else:
        require(command == "next", "Unsupported journal operation")
    if command not in ("read", "history", "publication-revision", "contract-publication", "assess"):
        require(not payload, "Only protected host records can supply operation inputs")
    result = subprocess.run(["dotnet", adapter, command, journal, *args],
                            cwd=home, capture_output=True, timeout=30)
    require(result.returncode == 0, "Delivery rejected or interrupted. Reconcile before retry.")
    result = json.loads(result.stdout) if result.stdout.strip() else None
    if command == "contract-publication":
        for sha256 in result["Artifacts"]:
            published(home, sha256)
    return {"result": result}
