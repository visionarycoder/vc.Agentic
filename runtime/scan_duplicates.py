"""Report exact multiline clone candidates from a protected disposable checkout."""

from collections import defaultdict
import json
from pathlib import Path
import sys

from files import target
from host import digest, encode, require
from provenance import snapshot


MINIMUM_LINES = 4
SOURCE_ROOTS = ("src/", "test/", "tests/", "infra/", ".infra/", "deploy/",
                ".github/workflows/", "scripts/", "tools/", "build/")
SOURCE_SUFFIXES = {".cs", ".csproj", ".razor", ".xaml", ".py", ".ps1", ".psm1", ".sh",
                   ".ts", ".tsx", ".js", ".jsx", ".sql", ".json", ".xml", ".yaml", ".yml",
                   ".props", ".targets", ".bicep", ".tf"}


def source_lines(data):
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        source = data.decode(encoding)
    except UnicodeDecodeError:
        return None
    if "\0" in source:
        return None
    return tuple((number, line) for number, raw in enumerate(source.splitlines(), 1)
                 if (line := raw.strip()))


def disjoint(locations):
    """Keep independent occurrences when a repeating block overlaps itself."""
    stops = {}
    result = []
    for path, offset in locations:
        if offset >= stops.get(path, 0):
            stops[path] = offset + MINIMUM_LINES
            result.append((path, offset))
    return tuple(result)


def matches(sources):
    windows = defaultdict(list)
    for path, rows in sources.items():
        lines = tuple(line for _, line in rows)
        for offset in range(len(lines) - MINIMUM_LINES + 1):
            block = lines[offset:offset + MINIMUM_LINES]
            if any(character.isalnum() for line in block for character in line):
                windows[block].append((path, offset))
    groups = {disjoint(locations) for locations in windows.values() if len(locations) > 1}
    groups = {locations for locations in groups if len(locations) > 1}

    found, covered = {}, set()
    for locations in sorted(groups):
        if locations in covered:
            continue
        limit = min((right[1] - left[1] for left, right in zip(locations, locations[1:])
                     if left[0] == right[0]), default=float("inf"))
        # Adjacent windows with the same occurrence set are one larger clone.
        length, tail = MINIMUM_LINES, locations
        while length < limit:
            tail = tuple((path, offset + 1) for path, offset in tail)
            if tail not in groups:
                break
            covered.add(tail)
            length += 1
        path, offset = locations[0]
        fingerprint = digest(encode([line for _, line in sources[path][offset:offset + length]]))
        found[fingerprint] = [dict(path=path, line=sources[path][offset][0],
                                   endLine=sources[path][offset + length - 1][0])
                              for path, offset in locations]
    return found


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
