"""Persistent, single-worker Academy scheduler. No generated code execution."""
import json
import os
import sqlite3
import time
from pathlib import Path

INTERVAL = 600
TOPICS = ("solidworks_vba", "solidworks_api", "geomagic", "python", "cpp",
          "csharp", "typescript", "sql", "security", "regression")

from runtime_app.academy_curriculum import load_topics

CURRICULUM = Path(__file__).resolve().parent.parent / "academy_runner" / "ENGINEERING_CURRICULUM.json"
TOPICS = load_topics(CURRICULUM, TOPICS)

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

def run_cycle(db, now, generator, base_url, model):
    slot, topic, status = tick(db, now)
    if status != "awaiting_model" or not model:
        return slot, topic, status
    try:
        candidate = generator(topic, base_url, model)
        if candidate.get("status") != "awaiting_validation" or not candidate.get("candidate"):
            raise ValueError("Invalid candidate")
        evidence = json.dumps(candidate, ensure_ascii=False)
        if len(evidence.encode("utf-8")) > 524288:
            raise ValueError("Candidate too large")
    except Exception as exc:
        return slot, topic, "model_error:" + type(exc).__name__
    with db:
        db.execute("UPDATE jobs SET status='awaiting_validation', evidence=? WHERE slot=? AND status='awaiting_model'", (evidence, slot))
    return slot, topic, "awaiting_validation"

def recover_cycle(db, now, generator, base_url, model):
    from runtime_app.academy_ledger import pending_jobs
    current = tick(db, now)
    if not model:
        return current
    # Prefer current work; retry one older job per cycle to bound resource use.
    result = run_cycle(db, now, generator, base_url, model)
    if result[2].startswith("model_error:"):
        return result
    for slot, topic, status in pending_jobs(db, limit=2):
        if slot < current[0]:
            run_cycle(db, slot * INTERVAL, generator, base_url, model)
            break
    return result

def guarded_cycle(db, now, generator, base_url, model):
    # No trusted foundation attestation issuer is integrated yet.
    # Fail closed rather than treating model-generated answers as proof.
    from runtime_app.academy_foundation import REQUIRED
    return (int(now) // INTERVAL, "foundation", "blocked_pending_independent_assessment")

def main():
    from runtime_app.academy_model import generate
    from runtime_app.academy_control import enabled
    model = os.environ.get("ACADEMY_MODEL", "")
    base_url = os.environ.get("ACADEMY_MODEL_URL", "http://ollama:11434")
    path = Path(os.environ.get("ACADEMY_DB", "/data/academy.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    try:
        while True:
            if not enabled(db):
                time.sleep(5)
                continue
            now = time.time()
            print(json.dumps(guarded_cycle(db, now, generate, base_url, model)), flush=True)
            deadline = (int(now) // INTERVAL + 1) * INTERVAL
            while enabled(db) and time.time() < deadline:
                time.sleep(min(5, max(0.1, deadline - time.time())))
    finally:
        db.close()

if __name__ == "__main__":
    main()
