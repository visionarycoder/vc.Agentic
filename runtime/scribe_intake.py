"""Keep exact, authenticated Scribe transition inputs before applying a journal mutation."""
from hashlib import sha256
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from assignments import DIGEST, matches, nonempty
from delivery import execute
from files import target
from host import digest, encode
from qualify import read, require


COMMANDS = {"stage-transition", "pending-transitions", "apply-transition"}
EVIDENCE = ("scope.json", "delivery.json", "change-set.lsi.json", "release-artifact.bin")


def sync_directory(path):
    if os.name == "posix":
        descriptor = os.open(path, os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def file_sha256(path):
    checksum = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def snapshot_file(source, destination):
    require(source.is_file(), "expected a regular transition input")
    with source.open("rb") as original, destination.open("xb") as saved:
        shutil.copyfileobj(original, saved)
        saved.flush()
        os.fsync(saved.fileno())
    return file_sha256(destination)


def verify_files(directory, files):
    require(all(file_sha256(target(directory, name)) == expected for name, expected in files.items()),
            "staged transition bytes changed")


def describe(state, record):
    status = "pending"
    if "committed" in record:
        status = "committed"
    elif "observedReceipt" in record:
        status = "reconcile"
    elif record["generation"] != state["generation"] or record["grant"] != state["grant"]:
        status = "stale"
    return {**{key: record[key] for key in ("requestId", "receipt", "requestSha256", "generation")}, "status": status}


def observe(home, suite, grant, record):
    return execute(home, suite, grant, "recover-transition",
                   {key: record[key] for key in ("requestId", "requestSha256")})


def stage(home, suite, grant, state, records):
    require(target(home, "delivery.db").is_file(), "initialize the delivery journal before staging")
    root = target(home, "scribe-intake")
    root.mkdir(mode=0o700, exist_ok=True)
    sync_directory(home)
    with TemporaryDirectory(dir=root, prefix=".stage-") as staging:
        directory = Path(staging)
        (directory / "evidence").mkdir()
        files = {name: snapshot_file(target(home, name), target(directory, name))
                 for name in ("request.json", "control.json")}
        request, control = (read(directory / name) for name in ("request.json", "control.json"))
        release = request.get("Kind") == "integration" and request.get("Target") in ("Accepted", "Completed")
        for name in EVIDENCE:
            if name == "release-artifact.bin" and not release:
                continue
            relative = "evidence/" + name
            source = target(home, relative)
            if source.exists():
                files[relative] = snapshot_file(source, target(directory, relative))
        request_id = request.get("RequestId")
        require(nonempty(request_id) and control.get("RequestHash") == files["request.json"]
                and (control.get("Suite"), control.get("Launch")) == (grant["suiteId"], grant["launch"])
                and request.get("Generation") == control.get("Generation") == f"pm@{state['generation']}",
                "stage a request for the current suite, launch and writer generation")
        require((state["state"] == "running" and "hold" not in state) or request.get("Target") == "Blocked",
                "host cannot stage this transition")
        previous = records.get(request_id)
        sequence = previous["sequence"] if previous else len(records) + 1
        record = dict(requestId=request_id, requestSha256=files["request.json"], generation=state["generation"],
                      grant=state["grant"], sequence=sequence, files=files)
        record["receipt"] = digest(encode(record))
        if previous:
            require(previous["receipt"] == record["receipt"], "staged transition ID reused with different inputs")
            verify_files(target(root, record["receipt"]), files)
            return describe(state, previous)
        require(observe(home, suite, grant, record)["result"] is None, "transition already committed outside intake")
        destination = target(root, record["receipt"])
        if destination.exists():
            verify_files(destination, files)
        else:
            sync_directory(directory / "evidence")
            sync_directory(directory)
            directory.rename(destination)
            sync_directory(root)
        records[request_id] = record
        return describe(state, record)


def handle(home, suite, grant, state, payload, advance):
    operation = payload["command"]
    records = state.get("scribeIntake", {})
    if operation != "apply-transition":
        require(payload.keys() == {"command"}, "transition intake takes no extra fields")
        if operation == "pending-transitions":
            ordered = sorted(records.values(), key=lambda entry: entry["sequence"])
            return [describe(state, record) for record in ordered if "committed" not in record]
        return stage(home, suite, grant, state, state.setdefault("scribeIntake", {}))

    require(payload.keys() == {"command", "receipt"} and matches(DIGEST, payload["receipt"]),
            "expected the exact staged transition receipt")
    record = next((entry for entry in records.values() if entry["receipt"] == payload["receipt"]), None)
    require(record, "unknown staged transition")
    if "committed" in record:
        replay = observe(home, suite, grant, record)
        require(replay["result"] and replay["result"]["Sha256"] == record["committed"],
                "staged transition receipt no longer matches the journal")
        return replay
    if record["generation"] != state["generation"] or record["grant"] != state["grant"]:
        historical = observe(home, suite, grant, record)
        row = historical["result"]
        require(row, "obsolete staged transition generation")
        require(record.setdefault("observedReceipt", row["Sha256"]) == row["Sha256"],
                "staged transition receipt no longer matches the journal")
        return dict(historical, requiresReconciliation=True)
    intake = target(home, "scribe-intake/" + record["receipt"])
    verify_files(intake, record["files"])
    response = advance(intake)
    row = response["result"]
    require(row["RequestId"] == "transition/" + record["requestId"], "journal receipt differs from staged transition")
    record["committed"] = row["Sha256"]
    return response
