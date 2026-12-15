"""Local operator controls. Access is governed by database filesystem permissions."""
import argparse
import json
import os
from runtime_app.academy import connect

def initialize(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS academy_control (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL CHECK(enabled IN (0,1)))")
        db.execute("INSERT OR IGNORE INTO academy_control VALUES (1,0)")

def enabled(db):
    initialize(db)
    return bool(db.execute("SELECT enabled FROM academy_control WHERE id=1").fetchone()[0])

def set_enabled(db, value):
    initialize(db)
    with db:
        db.execute("UPDATE academy_control SET enabled=? WHERE id=1", (int(bool(value)),))

def status(db):
    from runtime_app.academy_ledger import initialize as init_ledger
    init_ledger(db)
    return {"enabled": enabled(db), "jobs": dict(db.execute("SELECT status,count(*) FROM jobs GROUP BY status")), "recorded_attempts": db.execute("SELECT count(*) FROM academy_attempts").fetchone()[0]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start","stop","status"])
    args = parser.parse_args()
    db = connect(os.environ.get("ACADEMY_DB", "/data/academy.sqlite"))
    try:
        if args.action != "status":
            set_enabled(db, args.action == "start")
        print(json.dumps(status(db)))
    finally:
        db.close()

if __name__ == "__main__":
    main()
