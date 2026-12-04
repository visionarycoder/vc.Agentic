"""Guard cross-role instructions that have diverged between skill entry points."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"


class InstructionTests(unittest.TestCase):
    def test_every_skill_has_one_topic(self):
        index = SKILLS / "skill-discovery-guide/references/inventory-by-category.md"
        names = []
        for line in index.read_text(encoding="utf-8").splitlines():
            row = re.fullmatch(r"\| (.+?) \| (\d+) \| (.+) \|", line)
            if row:
                skills = re.findall(r"`([a-z0-9-]+)`", row[3])
                self.assertEqual(int(row[2]), len(skills), row[1])
                names.extend(skills)
        self.assertCountEqual(names, [p.parent.name for p in SKILLS.glob("*/SKILL.md")])

    def test_authority_conflicts(self):
        conflicts = re.compile(
            r"`(?:release-manager|administrative-assistant|code-critic|chaos-tester|integration-tester)`"
            r"|\bGates? [0-9]+\b|developer's unit tests|implementer writes & runs|filled by implementers"
            r"|test-architect` builds|materialization in caller|caller materializes|Return `IQueryable"
            r"|Manager-to-Manager calls are queued or async|Stateless where the design allows"
            r"|DevOps provisions|vc\.Governance/blob/(?:main|vc-governance-backup)/", re.I)
        entrypoints = [ROOT / name for name in ("AGENTS.md", "README.md", "CLAUDE.md",
                       "GEMINI.md", ".github/copilot-instructions.md", "samples/delivery/README.md")]
        for path in [*entrypoints, *SKILLS.rglob("*.md"), *(ROOT / "templates").rglob("*.md")]:
            with self.subTest(path=path.relative_to(ROOT)):
                found = conflicts.search(path.read_text(encoding="utf-8-sig"))
                if found:
                    self.fail(f"Review conflicting instruction: {found[0]}")

    def test_handoffs(self):
        requirements = {
            "release-management": ["DevOps Architect", "DevOps Developer", "independent LSI", "before deployment"],
            "incident-response": ["DevOps Architect", "DevOps Developer", "PM generation", "uncertain outcomes"],
            "test-driven-development": ["independent Test Developer", "TA-approved plan"],
            "test-infrastructure-harness": ["independent Test Developer", "Infrastructure AA"],
            "specialist-assignments": ["Database Architect", "Infrastructure AA", "Client AA", "PO acceptance"],
            "project-initialization": ["intake", "readiness", "qualification"],
        }
        for name, terms in requirements.items():
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            for term in terms:
                with self.subTest(skill=name, term=term):
                    self.assertIn(term, text)


if __name__ == "__main__":
    unittest.main()
