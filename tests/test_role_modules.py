"""Check that the opt-in catalog covers each role guide exactly once."""
import hashlib
import json
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skills import parse

MODULES = ROOT / ".agents" / "modules"
RESOLVER = runpy.run_path(str(MODULES / "prepare_assignment.py"))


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

    def test_machine_catalog_covers_each_role_guide_once(self):
        catalog = json.loads((MODULES / "catalog.json").read_text(encoding="utf-8"))
        ids = []
        for role, entry in catalog["roles"].items():
            ids.extend(RESOLVER["resolve"](role, None, "auto"))
            for specialty, module in entry.get("specialties", {}).items():
                self.assertEqual(RESOLVER["resolve"](role, specialty, module), (entry["module"], module))
                ids.append(module)
        self.assertCountEqual(ids, (path.parent.name for path in MODULES.glob("*/MODULE.md")))

    def test_preparation_binds_exact_guides_and_preserves_original_assignment(self):
        message = "Amend the existing schema within the approved scope.\r\n".encode("utf-8")
        prepared = RESOLVER["prepare"](message, selection="auto", role="dev", specialty="database")

        self.assertTrue(prepared.endswith(b"## Assignment instructions\n\n" + message))
        for module in ("developer", "database-developer"):
            guide = (MODULES / module / "MODULE.md").read_bytes()
            self.assertIn(guide, prepared)
            self.assertIn(hashlib.sha256(guide).hexdigest().encode("ascii"), prepared)
        self.assertEqual(prepared, RESOLVER["prepare"](
            message, selection="database-developer", role="dev", specialty="database"))

    def test_selection_rejects_role_and_specialty_mismatches(self):
        for args in (
            {"selection": "developer", "role": "pm"},
            {"selection": "database-developer", "role": "dev"},
            {"selection": "auto", "role": "dev", "specialty": "unknown"},
            {"selection": "auto", "role": "unknown"},
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                RESOLVER["prepare"](b"Review candidate R2.", **args)

    def test_default_preparation_preserves_exact_bytes_without_catalog(self):
        message = b"Legacy assignment.\r\n"
        self.assertEqual(RESOLVER["prepare"](message, catalog_path=MODULES / "absent.json"), message)

    def test_cli_emits_prepared_message_and_fails_closed_on_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            message = Path(temp) / "instructions.txt"
            message.write_bytes(b"Review candidate R2.\n")
            command = [sys.executable, str(MODULES / "prepare_assignment.py"), str(message)]
            passed = subprocess.run([*command, "--module", "auto", "--role", "ta"], capture_output=True)
            failed = subprocess.run([*command, "--module", "developer", "--role", "ta"], capture_output=True)

        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertIn(b"Module `test-architect`", passed.stdout)
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(failed.stdout, b"")


    def test_standalone_developer_and_verification_handoff(self):
        roles = (("dev", "developer"), ("ta", "test-architect"))
        assignment = b"Work item W1; base R0; preserve the public contract."
        handoff = b"Work item W2; verify candidate R1; assess preserved contract behavior."
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            standalone = project / ".agents" / "modules"
            standalone.mkdir(parents=True)
            for filename in ("catalog.json", "prepare_assignment.py"):
                shutil.copyfile(MODULES / filename, standalone / filename)
            for _, module in roles:
                shutil.copytree(MODULES / module, standalone / module)
            for skill in ("vbd-coding", "prepare-task-handoff", "test-strategy-design"):
                path = ROOT / ".agents" / "skills" / skill
                shutil.copytree(path, project / ".agents" / "skills" / skill)

            for (role, module), text in zip(roles, (assignment, handoff)):
                with self.subTest(role=role):
                    source = project / "instructions.txt"
                    source.write_bytes(text)
                    run = subprocess.run(
                        [sys.executable, str(standalone / "prepare_assignment.py"), str(source),
                         "--role", role, "--module", module],
                        cwd=project,
                        capture_output=True,
                    )
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertIn(f"Module `{module}`".encode(), run.stdout)
                    self.assertTrue(run.stdout.endswith(text))
            self.assertTrue((project / ".agents" / "skills" / "vbd-coding" / "SKILL.md").is_file())
            self.assertFalse((project / "runtime").exists())
            self.assertFalse((project / "framework-lock.json").exists())


if __name__ == "__main__":
    unittest.main()
