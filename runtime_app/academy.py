"""Persistent, single-worker Academy scheduler. No generated code execution."""
import json
import os
import sqlite3
import time
from pathlib import Path

INTERVAL = 600
TOPICS = ("solidworks_vba", "solidworks_api", "geomagic", "python", "cpp",
          "csharp", "typescript", "sql", "security", "regression")

def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute("CREATE TABLE IF NOT EXISTS jobs (slot INTEGER PRIMARY KEY, topic TEXT NOT NULL, status TEXT NOT NULL, evidence TEXT)")
    db.commit()
    return db

def tick(db, now):
    slot = int(now) // INTERVAL
    with db:
        db.execute("INSERT OR IGNORE INTO jobs VALUES (?, ?, 'awaiting_model', NULL)",
                   (slot, TOPICS[slot % len(TOPICS)]))
    return db.execute("SELECT slot, topic, status FROM jobs WHERE slot=?", (slot,)).fetchone()

def main():
    path = Path(os.environ.get("ACADEMY_DB", "/data/academy.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    try:
        while True:
            now = time.time()
            print(json.dumps(tick(db, now)), flush=True)
            time.sleep(max(1, INTERVAL - time.time() % INTERVAL))
    finally:
        db.close()

if __name__ == "__main__":
    main()
