"""Read an approved Lingua export for optional Scribe notifications."""

from hashlib import sha256
import json
from pathlib import Path
import re

from qualify import require

IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
TASK_STATES = {
    "In Progress": "state.active",
    "Ready for Review": "state.inreview",
    "Accepted": "state.approved",
    "Completed": "state.complete",
    "Blocked": "state.blocked",
}


def wire_encoder(configuration):
    require(set(configuration) == {"mode", "spec", "revision", "manifestSha256", "aliases"},
            "invalid Lingua notification configuration")
    root = Path(configuration["spec"])
    require(root.is_absolute() and root.resolve() == root, "use the exact protected Lingua export path")
    manifest_path = root / "export-manifest.json"
    require(not manifest_path.is_symlink(), "linked Lingua export manifest")
    manifest_bytes = manifest_path.read_bytes()
    require(sha256(manifest_bytes).hexdigest() == configuration["manifestSha256"],
            "Lingua export manifest digest mismatch")
    manifest = json.loads(manifest_bytes)
    require(manifest["schemaVersion"] == 1 and manifest["language"] == "Lingua.v1"
            and "wire" in manifest["profiles"] and manifest["sourceRevision"] == configuration["revision"],
            "Lingua export configuration mismatch")
    lexical_path = root / "lexicons/wire/v1.yaml"
    require(lexical_path.resolve() == lexical_path, "linked Lingua Wire lexicon")
    content = lexical_path.read_bytes()
    require(sha256(content).hexdigest() == manifest["files"]["lexicons/wire/v1.yaml"],
            "Lingua Wire lexicon digest mismatch")
    try:
        import yaml
    except ImportError as error:
        raise ValueError("Lingua notifications require the optional PyYAML dependency") from error
    try:
        mapping = yaml.safe_load(content)
    except yaml.YAMLError as error:
        raise ValueError("invalid Lingua Wire lexicon") from error
    require(mapping["profile"] == "wire" and mapping["ontology"] == "Ont.Software.v1",
            "expected the Software Wire lexicon")
    tokens = {entry["concept"]: entry["token"] for entry in mapping["mappings"]}
    require(all(IDENTIFIER.fullmatch(tokens[concept]) for concept in {"work.task", *TASK_STATES.values()}),
            "invalid Lingua task or state token")
    aliases = configuration["aliases"]
    require(isinstance(aliases, dict) and "agent/scribe" in aliases
            and all(isinstance(value, str) and IDENTIFIER.fullmatch(value) for value in aliases.values())
            and len(set(aliases.values())) == len(aliases), "invalid Lingua agent aliases")

    def encode(change, recipient):
        item, target = change["Item"], change["Target"]
        if recipient not in aliases or not IDENTIFIER.fullmatch(item) or target not in TASK_STATES:
            return plain_notification(change, recipient)
        return (
            f"Lingua.v1 @{aliases[recipient]}<<{aliases['agent/scribe']}:Decl "
            f"{tokens['work.task']}#{item} -> {tokens[TASK_STATES[target]]}"
        )

    return encode


def plain_notification(change, _recipient):
    return f"Work item {change['Item']} changed to {change['Target']}."


def prepare_encoder(configuration):
    if configuration is None:
        return None
    if configuration == {"mode": "plain"}:
        return plain_notification
    require(isinstance(configuration, dict) and configuration.get("mode") == "lingua",
            "unknown notification mode")
    return wire_encoder(configuration)
