"""Resolve instruction references against an explicitly selected Governance checkout."""
from pathlib import Path
import re
import sys


def check_governance_links(governance: Path):
    root = Path(__file__).resolve().parents[1]
    # Check compatibility with the supplied adoption, without fetching external references.
    documents = [root / "AGENTS.md", root / "README.md", root / "samples/delivery/README.md"]
    for folder in (root / ".agents/skills", root / "templates"):
        documents.extend(folder.rglob("*.md"))
    links = re.compile(r"vc\.Governance/blob/[^/]+/([^#)\s]+)(?:#([^)]+))?\)")
    count = 0
    for source in documents:
        for name, anchor in links.findall(source.read_text(encoding="utf-8-sig")):
            path = (governance / name).resolve()
            if not path.is_relative_to(governance) or not path.is_file():
                raise RuntimeError(f"{source}: missing Governance reference {name}")
            if anchor:
                headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8-sig"), re.M)
                if anchor not in {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in headings}:
                    raise RuntimeError(f"{source}: missing Governance section {name}#{anchor}")
            count += 1
    if not count:
        raise RuntimeError("No Governance references found")
    print(f"Resolved {count} Governance references.")


if __name__ == "__main__":
    check_governance_links(Path(sys.argv[1]).resolve())
