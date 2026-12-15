"""Local archive staging; no cloud credentials or network calls."""
import json
import os
import uuid
from pathlib import Path
from runtime_app.academy_backup import snapshot, digest

def stage(source, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    name = uuid.uuid4().hex
    backup = directory / (name + ".sqlite")
    checksum = snapshot(source, backup)
    manifest = {"file": backup.name, "sha256": checksum, "size": backup.stat().st_size}
    temp = directory / (name + ".tmp")
    with temp.open("x", encoding="utf-8") as f:
        json.dump(manifest, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, directory / (name + ".json"))
    return manifest

def pending(directory):
    for path in sorted(Path(directory).glob("*.json")):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
            expected = path.stem + ".sqlite"
            if manifest["file"] != expected:
                continue
            backup = path.parent / expected
            if backup.is_symlink() or not backup.is_file():
                continue
            if backup.stat().st_size == manifest["size"] and digest(backup) == manifest["sha256"]:
                yield manifest
        except (OSError, ValueError, KeyError, TypeError):
            continue
