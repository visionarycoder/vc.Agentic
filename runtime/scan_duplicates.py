"""Report exact multiline clone candidates from a protected disposable checkout."""

import json
from pathlib import Path
import sys

from files import target
from host import digest, encode, require
from provenance import snapshot
from text_blocks import repeated_blocks, source_lines


MINIMUM_LINES = 4
SOURCE_ROOTS = ("src/", "test/", "tests/", "infra/", ".infra/", "deploy/",
                ".github/workflows/", "scripts/", "tools/", "build/")
SOURCE_SUFFIXES = {".cs", ".csproj", ".razor", ".xaml", ".py", ".ps1", ".psm1", ".sh",
                   ".ts", ".tsx", ".js", ".jsx", ".sql", ".json", ".xml", ".yaml", ".yml",
                   ".props", ".targets", ".bicep", ".tf"}


def matches(sources):
    """Map comparison evidence to the existing version 1 report format."""
    return {
        digest(encode(block)): [dict(path=name, line=start, endLine=end) for name, start, end in ranges]
        for block, ranges in repeated_blocks(sources, MINIMUM_LINES)
    }


def scan(checkout):
    sources, skipped = {}, {}
    for path, expected in snapshot(checkout).items():
        if expected is None or not path.startswith(SOURCE_ROOTS):
            continue
        data = target(checkout, path).read_bytes()
        require(digest(data) == expected, "duplicate scan source changed: " + path)
        rows = source_lines(data)
        if rows is None:
            require(Path(path).suffix.casefold() not in SOURCE_SUFFIXES, "unsupported encoding for scan source: " + path)
            skipped[path] = "expected UTF-8 or BOM-marked UTF-16 text"
        else:
            sources[path] = rows

    return dict(schemaVersion=1, complete=True,
                coverage=["production", "tests", "infrastructure", "generated"],
                limitations=[
                    "Exact consecutive blocks of at least four nonblank lines after trimming outer whitespace.",
                    "Compare the entire candidate inventory under " + ", ".join(SOURCE_ROOTS) + ".",
                    "Binary assets and out-of-scope or ignored paths are excluded. Undecodable recognized sources fail validation.",
                    "Exact matches can represent distinct business rules. Renamed and semantic clones may go undetected."
                ],
                scannedFiles=len(sources), skippedFiles=skipped, findings=matches(sources))


if __name__ == "__main__":
    require(len(sys.argv) == 1, "duplicate analyzer accepts no arguments")
    print(json.dumps(scan(Path.cwd().resolve()), sort_keys=True))
