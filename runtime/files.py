"""Resolve and replace files inside the operator's exclusive publication target."""
import os
from pathlib import Path
import re
import tempfile

from host import digest, require


def target(root, name):
    require(isinstance(name, str) and all(
        re.fullmatch(r'[^/\\:*?"<>|\x00-\x1f]+', part) and not part.endswith((".", " "))
        and part.casefold() != ".git"
        and not re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", part.split(".")[0])
        for part in name.split("/")), "noncanonical file path")
    path = root / name
    require(path.resolve() == path and path.relative_to(root).as_posix() == name,
            "indirect or out-of-scope file path")
    return path


def revision(path):
    if path.exists():
        require(path.is_file(), "expected a regular file")
        return digest(path.read_bytes())
    return None


def record_effect(state, effect):
    if "sequence" not in effect:
        state["fileEffectSequence"] = state.get("fileEffectSequence", 0) + 1
        effect["sequence"] = state["fileEffectSequence"]


def replace(path, data):
    if data is None:
        path.unlink()
    else:
        mode = path.stat().st_mode & 0o755 if path.exists() else 0o644
        stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        temp = Path(stream.name)
        try:
            with stream:
                stream.write(data)
                stream.flush()
                temp.chmod(mode)
                os.fsync(stream.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    if os.name == "posix":
        parent = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
