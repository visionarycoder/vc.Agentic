"""Check that the opt-in catalog covers each role guide exactly once."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skills import parse

MODULES = ROOT / ".agents" / "modules"


class RoleModuleTests(unittest.TestCase):
    def test_catalog_matches_role_guides(self):
        catalog = (MODULES / "README.md").read_text(encoding="utf-8")
        entries = re.findall(r"\]\(([a-z][a-z0-9-]*/MODULE\.md)\)", catalog)
        files = {path.relative_to(MODULES).as_posix() for path in MODULES.glob("*/MODULE.md")}

        self.assertTrue(entries)
        self.assertCountEqual(entries, files)

    def test_role_guides_have_metadata_and_workflow_sections(self):
        for path in sorted(MODULES.glob("*/MODULE.md")):
            with self.subTest(module=path.parent.name):
                metadata, body = parse(path.read_text(encoding="utf-8"))
                self.assertEqual(metadata.get("document-type"), "role-module")
                self.assertEqual(metadata.get("repository"), "vc.Agentic")
                self.assertTrue(metadata.get("description"))
                self.assertEqual(body.splitlines()[0], "# " + metadata["title"])
                sections = set(re.findall(r"^## (.+)$", body, re.MULTILINE))
                self.assertTrue({"Inputs", "Workflow", "Handoff"} <= sections)


if __name__ == "__main__":
    unittest.main()
