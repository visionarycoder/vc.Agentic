"""Compare supplied text in memory without repository, identity or policy dependencies."""

from collections import defaultdict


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


def _disjoint(locations, width):
    """Keep independent occurrences when a repeating block overlaps itself."""
    stops = {}
    result = []
    for path, offset in locations:
        if offset >= stops.get(path, 0):
            stops[path] = offset + width
            result.append((path, offset))
    return tuple(result)


def repeated_blocks(sources, width):
    """Yield repeated text and its original inclusive line ranges in stable order.

    Each input maps a source identifier to numbered, nonblank lines. Offsets
    address the filtered lines. The returned ranges refer to the original text.
    """
    if width < 1:
        raise ValueError("Window width must be positive")
    windows = defaultdict(list)
    for path in sorted(sources):
        rows = sources[path]
        lines = tuple(line for _, line in rows)
        for offset in range(len(lines) - width + 1):
            block = lines[offset:offset + width]
            if any(character.isalnum() for line in block for character in line):
                windows[block].append((path, offset))
    groups = {_disjoint(locations, width) for locations in windows.values() if len(locations) > 1}
    groups = {locations for locations in groups if len(locations) > 1}

    covered = set()
    for locations in sorted(groups):
        if locations in covered:
            continue
        limit = min((right[1] - left[1] for left, right in zip(locations, locations[1:])
                     if left[0] == right[0]), default=float("inf"))
        # Adjacent windows with the same occurrence set are one larger clone.
        length, tail = width, locations
        while length < limit:
            tail = tuple((path, offset + 1) for path, offset in tail)
            if tail not in groups:
                break
            covered.add(tail)
            length += 1
        path, offset = locations[0]
        block = tuple(line for _, line in sources[path][offset:offset + length])
        ranges = tuple((name, sources[name][start][0], sources[name][start + length - 1][0])
                       for name, start in locations)
        yield block, ranges
