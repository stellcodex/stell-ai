"""Local retrieval of verified lessons. Trusted operator integration only."""
import hashlib
import json

def initialize(db):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS academy_knowledge (
            attempt_id TEXT PRIMARY KEY, topic TEXT NOT NULL,
            lesson TEXT NOT NULL, sha256 TEXT NOT NULL)""")

def promote(db, attempt_id, topic, lesson):
    # Caller must authenticate the assessment and bind lesson to tested artifact.
    if not isinstance(lesson, str) or not lesson.strip() or len(lesson.encode("utf-8")) > 65536:
        raise ValueError("Invalid lesson")
    if not isinstance(topic, str) or not topic.strip() or len(topic) > 100:
        raise ValueError("Invalid topic")
    initialize(db)
    with db:
        row = db.execute("SELECT result FROM academy_attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
        if not row:
            raise ValueError("Unknown assessment")
        result = json.loads(row[0])
        if not (result.get("complete") is True and result.get("score") == 100
                and result.get("total", 0) > 0 and result.get("passed") == result["total"]
                and result.get("remaining") == []):
            raise ValueError("Assessment incomplete")
        db.execute("INSERT INTO academy_knowledge VALUES (?,?,?,?)",
                   (attempt_id, topic, lesson, hashlib.sha256(lesson.encode()).hexdigest()))

def retrieve(db, topic, limit=3):
    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("Invalid limit")
    initialize(db)
    rows = db.execute("SELECT lesson,sha256 FROM academy_knowledge WHERE topic=? ORDER BY rowid DESC LIMIT ?", (topic,limit)).fetchall()
    return [lesson for lesson, sha in rows if hashlib.sha256(lesson.encode()).hexdigest() == sha]
