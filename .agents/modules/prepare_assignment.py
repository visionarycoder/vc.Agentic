"""Prepare opt-in role guidance before assignment instructions are approved."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().with_name("catalog.json")
MODULE_ID = re.compile(r"[a-z][a-z0-9-]*")


def resolve(role, specialty, selection, catalog_path=CATALOG):
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog["schemaVersion"] != 1:
        raise ValueError("unsupported role module catalog version")
    entry = catalog["roles"].get(role)
    if entry is None:
        raise ValueError(f"unknown assignment role: {role}")
    primary = entry["module"]
    selected = primary
    if specialty is not None:
        selected = entry.get("specialties", {}).get(specialty)
        if selected is None:
            raise ValueError(f"unknown specialty for {role}: {specialty}")
    if selection not in ("auto", selected):
        raise ValueError(f"module {selection} does not match assignment role and specialty")
    return (primary,) if selected == primary else (primary, selected)


def prepare(message, *, selection=None, role=None, specialty=None, catalog_path=CATALOG):
    if selection is None:
        return message
    if not message.decode("utf-8").strip():
        raise ValueError("assignment instructions are empty")

    guides = []
    for module_id in resolve(role, specialty, selection, catalog_path):
        if not MODULE_ID.fullmatch(module_id):
            raise ValueError(f"invalid module identifier: {module_id}")
        guide = (catalog_path.parent / module_id / "MODULE.md").read_bytes()
        if not guide.decode("utf-8").strip():
            raise ValueError(f"empty module: {module_id}")
        digest = hashlib.sha256(guide).hexdigest()
        guides.append(f"### Module `{module_id}` (SHA-256 `{digest}`)\n\n".encode("utf-8") + guide)

    return (
        b"## Role guidance\n\n"
        b"Apply this guidance subject to the project's adopted rules and approved assignment. "
        b"For a specialist assignment, apply the specialist guide within that assigned scope.\n\n"
        + b"\n".join(guides)
        + b"\n## Assignment instructions\n\n"
        + message
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", type=Path, help="UTF-8 file containing the assignment instructions")
    parser.add_argument("--module", help="Opt in with 'auto' or the expected module ID")
    parser.add_argument("--role", help="Role ID from the approved assignment or grant")
    parser.add_argument("--specialty", help="Specialty from the approved assignment or grant, if applicable")
    args = parser.parse_args()
    try:
        result = prepare(args.message.read_bytes(), selection=args.module, role=args.role,
                         specialty=args.specialty)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
