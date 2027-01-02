"""Check deterministic source locations and overlapping clone windows."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCANNER = Path(__file__).resolve().parents[1] / "runtime/scan_duplicates.py"


class TextBlockTests(unittest.TestCase):
    def test_comparison_runs_without_host_or_checkout(self):
        # A standalone import must not load any of the Agentic runtime.
        import runpy
        lib = runpy.run_path(str(SCANNER.with_name("text_blocks.py")))
        decode, compare = lib["source_lines"], lib["repeated_blocks"]
        inputs = {"b": decode("first\n\nsecond".encode("utf-16")),
                  "a": decode(b" first\r\nsecond")}
        expected = [(("first", "second"), (("a", 1, 2), ("b", 1, 3)))]
        self.assertEqual(list(compare(inputs, 2)), expected)
        self.assertEqual(list(compare(inputs, 3)), [])
        with self.assertRaises(ValueError):
            list(compare(inputs, 0))


class DuplicateScanTests(unittest.TestCase):
    def exercise(self, files):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", root], check=True, capture_output=True)
            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            command = [sys.executable, SCANNER]
            result = subprocess.run(command, cwd=root, check=True, capture_output=True, timeout=30)
            self.assertEqual(subprocess.run(command, cwd=root, check=True, capture_output=True, timeout=30).stdout,
                             result.stdout)
            return json.loads(result.stdout)

    def test_merges_windows_and_preserves_exact_source_ranges(self):
        body = b"load(input);\ncheck(input);\nconvert(input);\npersist(input);\nreturn input;\n"
        report = self.exercise({
            "src/Orders/Generated.cs": b"int Orders()\n" + body,
            "tests/Shipping/Verification.cs": b"int Verify()\n\n" + body.replace(b"\n", b"\r\n  "),
            "infra/image.bin": b"\x00\xff\x12",
            "docs/Example.cs": body
        })
        self.assertTrue(report["complete"])
        self.assertEqual(report["scannedFiles"], 2)
        self.assertEqual(list(report["skippedFiles"]), ["infra/image.bin"])
        canonical = json.dumps(body.decode().splitlines(), separators=(",", ":")).encode()
        self.assertEqual(list(report["findings"]), [hashlib.sha256(canonical).hexdigest()])
        self.assertEqual(list(report["findings"].values()), [[
            dict(path="src/Orders/Generated.cs", line=2, endLine=6),
            dict(path="tests/Shipping/Verification.cs", line=3, endLine=7)
        ]])

    def test_never_reports_overlapping_windows_as_two_occurrences(self):
        report = self.exercise({"src/orders.cs": b"value++;\n" * 7})
        self.assertEqual(report["findings"], {})

    def test_known_source_with_unreadable_encoding_fails_the_scan(self):
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.exercise({"src/Orders.cs": b"\x00\xff\x12"})
        self.assertIn(b"unsupported encoding for scan source: src/Orders.cs", error.exception.stderr)


if __name__ == "__main__":
    unittest.main()
