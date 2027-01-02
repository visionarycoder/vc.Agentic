import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


@unittest.skipUnless(shutil.which("pwsh"), "requires PowerShell 7")
class SolutionInitialization(unittest.TestCase):
    def test_client_layout(self):
        script = (Path(__file__).resolve().parents[1] / ".agents/skills"
                  / "vbd-solution-initialization/scripts/Initialize-Solution.ps1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            solution = root / "Example.slnx"
            valid = "src/client/desktop/maui/Client.Desktop.Maui.csproj"
            folder = "/src/client/desktop/maui/"
            for path, group, ok in [
                (valid, folder, True),
                ("src/client/web/blazor/Client.Web.Blazor.csproj", "/src/client/web/blazor/", True),
                (valid, "/src/client/desktop/", False),
                (valid.replace("/maui/", "/wpf/"), folder, False),
                (valid.replace("/maui/", "/"), "/src/client/desktop/", False),
                (valid.replace("desktop/maui", "desktop.maui"), "/src/client/desktop.maui/", False),
            ]:
                with self.subTest(path=path, group=group):
                    project = root / path
                    project.parent.mkdir(parents=True, exist_ok=True)
                    project.write_text("<Project />")
                    xml = (f'<Solution><Folder Name="{group}">'
                           f'<Project Path="{path}"/></Folder></Solution>')
                    solution.write_text(xml)
                    result = subprocess.run(["pwsh", "-NoProfile", "-File", str(script),
                        "-SuiteName", "Example", "-RootPath", str(root),
                        "-CheckClientProject", path], capture_output=True, text=True)
                    self.assertEqual(result.returncode == 0, ok, result.stderr)
                    self.assertEqual(solution.read_text(), xml)
                    self.assertFalse((root / "docs").exists())

    def test_reconcile(self):
        script = (Path(__file__).resolve().parents[1] / ".agents/skills"
                  / "vbd-solution-initialization/scripts/Initialize-Solution.ps1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Sample Suite"
            solution = root / "Example.slnx"

            def run():
                subprocess.run(["pwsh", "-NoProfile", "-File", str(script),
                                "-SuiteName", "Example", "-RootPath", str(root),
                                "-TargetFramework", "net11.0"], check=True, capture_output=True)

            run()
            original = solution.read_bytes()
            tree = ET.parse(solution)
            self.assertEqual(18, len(tree.findall("Folder")))
            for node in tree.findall(".//*[@Path]"):
                self.assertTrue((root / node.get("Path")).is_file())
            desktop = "src/client/desktop/.gitkeep"
            self.assertTrue((root / desktop).is_file())
            self.assertFalse((root / "src/src").exists())
            run()
            self.assertEqual(original, solution.read_bytes())
            solution.write_bytes(original.replace(desktop.encode(), ("src/" + desktop).encode()))
            run()
            self.assertNotIn(b"src/src/", solution.read_bytes())
            self.assertIn(desktop.encode(), solution.read_bytes())
            solution.write_bytes(solution.read_bytes().replace(desktop.encode(), desktop.replace("/", "\\").encode()))
            run()
            entries = [n.get("Path").replace("\\", "/") for n in ET.parse(solution).findall(".//File")]
            self.assertEqual(1, entries.count(desktop))
            web = root / "src/client/web"
            (web / "App.cs").touch()
            tree = ET.parse(solution)
            folder = tree.find("./Folder[@Name='/src/client/web/']")
            folder.remove(folder.find("File"))
            tree.write(solution, encoding="utf-8")
            docs = root / "docs/docs.csproj"
            docs.write_text("<Project />")
            (root / "src/client/desktop/View.cs").touch()
            run()
            self.assertEqual("<Project />", docs.read_text())
            self.assertFalse((root / desktop).exists())
            self.assertFalse((web / ".gitkeep").exists())
            self.assertNotIn(desktop.encode(), solution.read_bytes().replace(b"\\", b"/"))
