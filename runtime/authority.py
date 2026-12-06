"""Bind a suite to one local operator home independently of its checkout."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from host import encode, require


def matches_directory(saved, current):
    if saved == str(current):
        return True
    reference = Path(saved)
    try:
        return reference == current and reference.samefile(current)
    except OSError:
        return False


def verify(home, suite, grant, initialize):
    location = grant.get("authorityHome")
    managed = Path.home() / ".vc-framework-authority"
    root = Path(location) if location else managed
    require(root.is_absolute() and root.resolve() == root
            and all(not root.is_relative_to(path) and not path.is_relative_to(root) for path in (home, suite)),
            "use a protected authority directory outside runtime and checkout")
    if initialize:
        root.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix":
        info = root.stat()
        require(info.st_uid == os.getuid() and not info.st_mode & 0o077,
                "authority directory must be private to its owner")
    path = root / "authority.db"
    require(path.resolve() == path and (initialize or path.is_file()), "missing or indirect authority registry")
    identity = encode(dict(home=str(home), checkout=str(suite), launch=grant["launch"]))
    with closing(sqlite3.connect(path, timeout=30)) as db, db:
        db.execute("BEGIN IMMEDIATE" if initialize else "BEGIN")
        if initialize:
            db.execute("CREATE TABLE IF NOT EXISTS authority(suite TEXT PRIMARY KEY, identity TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO authority VALUES(?,?)", (grant["suiteId"], identity))
        row = db.execute("SELECT identity FROM authority WHERE suite=?", (grant["suiteId"],)).fetchone()
        saved = json.loads(row[0]) if row else {}
        require(saved.get("launch") == grant["launch"] and matches_directory(saved["home"], home)
                and matches_directory(saved["checkout"], suite), "suite already has a different authoritative host")
