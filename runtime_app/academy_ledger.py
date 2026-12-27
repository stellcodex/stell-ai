"""Durable assessment history; only trusted verifier callers may record results."""
import json
import sqlite3
from runtime_app.academy_assessment import assess

def initialize(db):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS academy_attempts (
            attempt_id TEXT PRIMARY KEY, job_id TEXT NOT NULL,
            manifest TEXT NOT NULL, result TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

def record_verified(db, attempt_id, job_id, manifest, required_ids, outcomes):
    if not all(isinstance(x, str) and x.strip() for x in (attempt_id, job_id, manifest)):
        raise ValueError("Missing identity")
    result = assess(required_ids, outcomes)
    with db:
        db.execute("INSERT INTO academy_attempts (attempt_id,job_id,manifest,result) VALUES (?,?,?,?)",
                   (attempt_id, job_id, manifest, json.dumps(result)))
    return result

def pending_jobs(db, limit=10):
    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Invalid limit")
    return db.execute("SELECT slot,topic,status FROM jobs WHERE status='awaiting_model' ORDER BY slot LIMIT ?", (limit,)).fetchall()
