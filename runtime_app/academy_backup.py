"""Consistent local snapshots. Restore only to a new file on a stopped test host."""
import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def check(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Database integrity check failed")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone():
        raise ValueError("Not an Academy database")

def snapshot(source, destination, expected_sha=None):
    source = Path(source).resolve(strict=True)
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    if expected_sha is not None and digest(source) != expected_sha:
        raise ValueError("Checksum mismatch")
    fd, temp = tempfile.mkstemp(dir=destination.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(temp)) as dst:
                src.backup(dst)
                check(dst)
        checksum = digest(temp)
        with open(temp, "rb") as f:
            os.fsync(f.fileno())
        os.link(temp, destination)
        return checksum
    finally:
        os.unlink(temp)

def restore(backup, destination, expected_sha):
    if not expected_sha:
        raise ValueError("Expected checksum required")
    return snapshot(backup, destination, expected_sha)
