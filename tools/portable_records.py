"""Validate the reference portable record format using immutable Git blobs.

This is a structural check and replay plan, never proof of authority or live state.
The protected suite supplies trusted revisions and validates grants and artifacts.
"""
import argparse
from collections import defaultdict
import hashlib
import heapq
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = ".agentic/shared/"
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
            *(f"lpt{i}" for i in range(1, 10))}
DIGEST = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def slug(value):
    return (isinstance(value, str) and value not in RESERVED
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) is not None)


def address(value):
    require(isinstance(value, str) and "/" in value
            and all(slug(part) for part in value.split("/")), "Invalid portable address")
    return value


def manifest_path(value):
    require(address(value).startswith("agent/"), "Expected agent address")
    return ROOT + "agents/" + value.removeprefix("agent/") + "/manifest.json"


def identifier(value):
    require(isinstance(value, str), "Invalid record identifier")
    parsed = uuid.UUID(value)
    require(parsed.int != 0 and str(parsed) == value, "Noncanonical record identifier")
    return value


def fields(record, names):
    require(isinstance(record, dict) and set(record) == set(names.split()), "Unexpected record fields")


def nonempty(value):
    require(isinstance(value, str) and value.strip() == value and bool(value), "Missing record reference")


def integer(value, minimum):
    require(type(value) is int and value >= minimum, "Invalid revision or sequence")


def digest(value):
    require(isinstance(value, str) and DIGEST.fullmatch(value), "Invalid digest")


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON property")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError("Nonfinite JSON number: " + value)


def read_record(raw, suite):
    require(raw.endswith(b"\n") and b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf"),
            "Records must use UTF-8 with LF and no BOM")
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs, parse_constant=invalid_constant)
    require(isinstance(result, dict) and type(result.get("schemaVersion")) is int
            and result["schemaVersion"] == 1 and result.get("suiteId") == suite, "Wrong schema or suite")
    return result


def artifacts(value):
    require(isinstance(value, list), "Invalid artifact references")
    seen = set()
    for item in value:
        fields(item, "address revision sha256")
        key = address(item["address"])
        nonempty(item["revision"])
        digest(item["sha256"])
        require((key, item["revision"]) not in seen, "Duplicate artifact reference")
        seen.add((key, item["revision"]))


def git(repo, *args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def resolve(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode("ascii").strip()


def tracked(repo, revision):
    records = {}
    for entry in git(repo, "ls-tree", "-rz", "--full-tree", revision).split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        if raw_path.split(b"/", 1)[0].lower() != b".agentic":
            continue
        path = raw_path.decode("utf-8")
        mode, kind, oid = meta.decode("ascii").split()
        require(path.startswith(ROOT) and mode == "100644" and kind == "blob",
                "Forbidden tracked runtime path or file mode: " + path)
        records[path] = oid
    return records


def check(repo, suite, revision, base=None):
    nonempty(suite)
    commit = resolve(repo, revision)
    current = tracked(repo, commit)
    baseline = None
    changed_manifests = {}
    if base is not None:
        baseline = resolve(repo, base)
        git(repo, "merge-base", "--is-ancestor", baseline, commit)
        for path, oid in tracked(repo, baseline).items():
            if path.startswith((ROOT + "events/", ROOT + "proposals/", ROOT + "checkpoints/")):
                require(current.get(path) == oid, "Immutable record changed or removed: " + path)
            elif path.startswith(ROOT + "agents/"):
                require(path in current, "Registered identity removed: " + path)
                if current[path] != oid:
                    changed_manifests[path] = read_record(git(repo, "cat-file", "blob", oid), suite)
    require(ROOT + "configuration.json" in current, "Missing suite configuration")
    events, proposals, checkpoints, agents = {}, {}, {}, {}
    seen = set()
    for path, oid in sorted(current.items()):
        raw = git(repo, "cat-file", "blob", oid)
        record = read_record(raw, suite)
        if path == ROOT + "configuration.json":
            fields(record, "schemaVersion suiteId")
            continue
        if path.startswith(ROOT + "agents/"):
            fields(record, "schemaVersion suiteId address role authorityRef status")
            require(path == manifest_path(record["address"]), "Manifest path does not match address")
            nonempty(record["role"])
            nonempty(record["authorityRef"])
            require(record["status"] in ("registered", "retired"), "Invalid registration status")
            if path in changed_manifests:
                prior = changed_manifests[path]
                require(all(record[key] == prior[key] for key in ("address", "role", "authorityRef")),
                        "Portable manifest changed its bound identity: " + path)
                require(prior["status"] != "retired" or record["status"] == "retired",
                        "Portable manifest reactivated a retired address: " + path)
            agents[record["address"]] = record
            continue
        prefix, name = path.removeprefix(ROOT).split("/", 1)
        key = {"events": "eventId", "proposals": "proposalId", "checkpoints": "checkpointId"}.get(prefix)
        require(key is not None and key in record, "Unsupported shared path: " + path)
        rid = identifier(record[key])
        require(name == rid + ".json" and rid not in seen, "Duplicate identifier or incorrect record path")
        seen.add(rid)
        if prefix == "events":
            fields(record, "schemaVersion suiteId eventId address eventType authorRef authorizerRef authorityRef "
                           "expectedRevision sequence previousDigest resultingRevision causalEventIds correlationId "
                           "payload artifactRefs")
            address(record["address"])
            for field in ("eventType", "authorRef", "authorizerRef", "authorityRef"):
                nonempty(record[field])
            integer(record["sequence"], 1)
            integer(record["expectedRevision"], 0)
            integer(record["resultingRevision"], 1)
            require(record["sequence"] == record["resultingRevision"] == record["expectedRevision"] + 1,
                    "Unexpected event revision")
            require(isinstance(record["causalEventIds"], list), "Invalid causal references")
            for cause in record["causalEventIds"]:
                identifier(cause)
            require(len(set(record["causalEventIds"])) == len(record["causalEventIds"]), "Duplicate causal reference")
            if record["correlationId"] is not None:
                nonempty(record["correlationId"])
            require(isinstance(record["payload"], dict), "Expected complete portable record payload")
            artifacts(record["artifactRefs"])
            events[rid] = (record, raw)
        elif prefix == "proposals":
            fields(record, "schemaVersion suiteId proposalId address authorRef expectedRevision proposalType payload artifactRefs")
            address(record["address"])
            nonempty(record["authorRef"])
            integer(record["expectedRevision"], 0)
            require(record["proposalType"] in ("proposal", "disposition")
                    and isinstance(record["payload"], dict), "Invalid proposal")
            artifacts(record["artifactRefs"])
            proposals[rid] = record
        else:
            fields(record, "schemaVersion suiteId checkpointId heads artifactRefs")
            require(isinstance(record["heads"], list) and record["heads"], "Missing checkpoint heads")
            artifacts(record["artifactRefs"])
            checkpoints[rid] = record
    for record in [*(e[0] for e in events.values()), *proposals.values()]:
        if record["address"].startswith("agent/"):
            require(record["address"] in agents, "Missing registered identity: " + record["address"])
    for proposal in proposals.values():
        if proposal["proposalType"] == "disposition":
            payload = proposal["payload"]
            target = identifier(payload.get("proposalId"))
            require(target in proposals and proposals[target]["proposalType"] == "proposal"
                    and proposals[target]["address"] == proposal["address"], "Unknown proposal disposition target")
            for field in ("decision", "authorizerRef", "authorityRef"):
                nonempty(payload.get(field))

    streams = defaultdict(list)
    dependencies = {}
    for rid, (event, _) in events.items():
        streams[event["address"]].append(rid)
        dependencies[rid] = set(event["causalEventIds"])
    for stream in streams.values():
        previous, prior_id = None, None
        for sequence, rid in enumerate(sorted(stream, key=lambda key: events[key][0]["sequence"]), 1):
            event, raw = events[rid]
            require(event["sequence"] == sequence and event["previousDigest"] == previous,
                    "Event stream gap, fork or digest mismatch: " + event["address"])
            if prior_id is not None:
                dependencies[rid].add(prior_id)
            previous, prior_id = sha256(raw), rid

    successors = defaultdict(list)
    ready = []
    for rid, causes in dependencies.items():
        require(causes <= events.keys(), "Missing causal event")
        if not causes:
            heapq.heappush(ready, rid)
        for cause in causes:
            successors[cause].append(rid)
    ordered = []
    while ready:
        rid = heapq.heappop(ready)
        event, raw = events[rid]
        ordered.append(dict(eventId=rid, address=event["address"], expectedRevision=event["expectedRevision"],
                            resultingRevision=event["resultingRevision"], sha256=sha256(raw),
                            content=raw.decode("utf-8")))
        for child in successors[rid]:
            dependencies[child].remove(rid)
            if not dependencies[child]:
                heapq.heappush(ready, child)
    require(len(ordered) == len(events), "Causal cycle")

    for checkpoint in checkpoints.values():
        seen_heads = set()
        for head in checkpoint["heads"]:
            fields(head, "address eventId sequence sha256")
            key = address(head["address"])
            rid = identifier(head["eventId"])
            integer(head["sequence"], 1)
            digest(head["sha256"])
            require(key not in seen_heads and rid in events, "Missing or duplicate checkpoint head")
            event, raw = events[rid]
            require(event["address"] == key and event["sequence"] == head["sequence"]
                    and sha256(raw) == head["sha256"], "Checkpoint head mismatch")
            seen_heads.add(key)

    references = {item["sha256"] for record in [*(e[0] for e in events.values()),
                                                *proposals.values(), *checkpoints.values()]
                  for item in record["artifactRefs"]}
    return dict(schemaVersion=1, suiteId=suite, revision=commit, baseline=baseline, events=ordered,
                proposals=sorted(proposals), checkpoints=sorted(checkpoints), artifacts=sorted(references))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--suite", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--base", help="Previous trusted revision (required for acceptance checks)")
    args = parser.parse_args()
    try:
        plan = check(args.repo, args.suite, args.revision, args.base)
        sys.stdout.buffer.write((json.dumps(plan, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                                 + "\n").encode("utf-8"))
        return 0
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        print("Blocked: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
