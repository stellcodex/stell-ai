"""Exact normalized text deduplication for candidate knowledge, not truth verification."""
import hashlib
import unicodedata

def fingerprint(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty candidate")
    if len(text.encode("utf-8")) > 65536:
        raise ValueError("Candidate too large")
    normalized = unicodedata.normalize("NFC", text).replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def initialize(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS academy_candidate_hashes (sha256 TEXT PRIMARY KEY)")

def register(db, text):
    digest = fingerprint(text)
    initialize(db)
    with db:
        result = db.execute("INSERT OR IGNORE INTO academy_candidate_hashes VALUES (?)", (digest,))
    return result.rowcount == 1
