"""Persist progress only; checkpoints never authorize specialist training."""
import json

def initialize(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS foundation_checkpoints (session_id TEXT PRIMARY KEY, model_digest TEXT NOT NULL, exam_version TEXT NOT NULL, answers TEXT NOT NULL)")

def save(db, session_id, model_digest, exam_version, answers):
    from academy_runner.foundation_exam import parse_answers, EXAM_VERSION
    if not session_id or not model_digest or exam_version != EXAM_VERSION:
        raise ValueError("Invalid checkpoint identity")
    raw = json.dumps(answers, sort_keys=True)
    parse_answers(raw)
    initialize(db)
    with db:
        db.execute("INSERT OR IGNORE INTO foundation_checkpoints VALUES (?,?,?,?)",
                   (session_id,model_digest,exam_version,"{}"))
        row = db.execute("SELECT model_digest,exam_version,answers FROM foundation_checkpoints WHERE session_id=?",(session_id,)).fetchone()
        if tuple(row[:2]) != (model_digest,exam_version):
            raise ValueError("Checkpoint identity mismatch")
        old = parse_answers(row[2])
        if any(answers.get(k)!=v for k,v in old.items()):
            raise ValueError("Checkpoint regression")
        db.execute("UPDATE foundation_checkpoints SET answers=? WHERE session_id=?",(raw,session_id))

def load(db, session_id, model_digest, exam_version):
    from academy_runner.foundation_exam import parse_answers, EXAM_VERSION
    if exam_version != EXAM_VERSION:
        raise ValueError("Unsupported exam version")
    initialize(db)
    row = db.execute("SELECT model_digest,exam_version,answers FROM foundation_checkpoints WHERE session_id=?",(session_id,)).fetchone()
    if row is None:
        return {}
    if tuple(row[:2]) != (model_digest,exam_version):
        raise ValueError("Checkpoint identity mismatch")
    return parse_answers(row[2])
