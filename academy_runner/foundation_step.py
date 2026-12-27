"""Existing Foundation checkpoint -> one local smoke evaluation.

No new session, scheduler, provider access, certification or promotion.
Only the existing trusted Orchestra composition may dispatch and reconcile.
The historical multi-category runner must be stopped for exclusive writer use.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3

from academy_runner.foundation_exam import CASES, EXAM_VERSION, grade, parse_answers, questions
from runtime_app.academy_foundation import REQUIRED

SHA = re.compile(r"[a-f0-9]{64}")
ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}")


class Blocked(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def require(ok, code):
    if not ok:
        raise Blocked(code)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def is_sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


EXAM_MANIFEST = sha({"exam_version": EXAM_VERSION, "required": REQUIRED, "cases": CASES})
SCHEMA = """CREATE TABLE foundation_step_evidence (
    reservation TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    model_digest TEXT NOT NULL,
    exam_version TEXT NOT NULL,
    step_id TEXT NOT NULL,
    checkpoint_digest TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('attempted','staged','accepted','unknown')),
    evidence TEXT,
    evidence_sha256 TEXT,
    UNIQUE(session_id,step_id,checkpoint_digest)
)"""


@dataclass(frozen=True)
class Binding:
    session_id: str
    model_digest: str
    exam_version: str = EXAM_VERSION

    def validate(self):
        require(isinstance(self.session_id, str) and ID.fullmatch(self.session_id)
                and is_sha(self.model_digest) and self.exam_version == EXAM_VERSION,
                "FOUNDATION_BINDING_INVALID")

    def wire(self):
        self.validate()
        return {"session_id": self.session_id, "model_digest": self.model_digest,
                "exam_version": self.exam_version}


@dataclass(frozen=True)
class Plan:
    step_id: str
    checkpoint_digest: str
    stage: str = "foundation"

    def wire(self):
        return {"step_id": self.step_id, "checkpoint_digest": self.checkpoint_digest,
                "stage": self.stage}


@dataclass(frozen=True)
class Receipt:
    """Local evidence only: intentionally *not* a provider token receipt."""
    reservation: str
    evidence_sha256: str
    provider_tokens: int = 0
    kind: str = "foundation-local-smoke"
    status: str = "assessment_pending"
    certified: bool = False


@contextmanager
def transaction(db):
    require(isinstance(db, sqlite3.Connection) and not db.in_transaction,
            "EXCLUSIVE_TRANSACTION_REQUIRED")
    try:
        db.execute("BEGIN IMMEDIATE")
    except sqlite3.Error:
        raise Blocked("FOUNDATION_STORE_UNAVAILABLE") from None
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def _checkpoint(db, binding):
    binding.validate()
    try:
        row = db.execute("SELECT model_digest,exam_version,answers FROM foundation_checkpoints "
                         "WHERE session_id=?", (binding.session_id,)).fetchone()
    except sqlite3.Error:
        raise Blocked("EXISTING_CHECKPOINT_REQUIRED") from None
    require(row is not None, "EXISTING_CHECKPOINT_REQUIRED")
    require(tuple(row[:2]) == (binding.model_digest, binding.exam_version),
            "FOUNDATION_BINDING_CHANGED")
    try:
        return parse_answers(row[2])
    except Exception:
        raise Blocked("CHECKPOINT_INVALID") from None


def prepare_evidence_schema(db, binding):
    """Explicit offline migration step, never invoked by the dispatcher.
    Caller must first isolate/back up the genuine checkpoint and stop legacy writers.
    Missing or incompatible sessions must not result in any DDL.
    """
    with transaction(db):
        _checkpoint(db, binding)
        db.execute(SCHEMA)


def _pending(db, binding):
    try:
        return db.execute(
            "SELECT reservation,status FROM foundation_step_evidence "
            "WHERE session_id=? AND status<>'accepted' LIMIT 1",
            (binding.session_id,)).fetchone()
    except sqlite3.Error:
        raise Blocked("EVIDENCE_SCHEMA_REQUIRED") from None


def _next(binding, answers):
    checkpoint = sha({"binding": binding.wire(), "manifest": EXAM_MANIFEST,
                      "answers": answers})
    for category in REQUIRED:
        batch = [q for q in questions(category) if q["id"] not in answers]
        if batch:
            return Plan("foundation." + category, checkpoint), batch
    return None, []


def read_next_plan(db, binding):
    """Read-only; no schema creation, completion claim or new session."""
    answers = _checkpoint(db, binding)
    require(_pending(db, binding) is None, "RECONCILIATION_REQUIRED")
    plan, _ = _next(binding, answers)
    return plan


def _verify_authority(authorize, binding, plan, reservation, phase, evidence_sha=None):
    # Must be the existing trusted execution authority's verified authorization
    # resolver, NOT a user/body flag, test fixture, or unsigned environment boolean.
    try:
        valid = authorize(binding, plan, reservation, phase, evidence_sha)
    except Exception:
        valid = False
    require(valid is True, "EXECUTION_AUTHORITY_UNVERIFIED")


def _verify_model(read_model_digest, binding):
    # Runtime-owned measurement, not a configured model tag/operator string.
    try:
        measured = read_model_digest()
    except Exception:
        measured = None
    require(is_sha(measured) and measured == binding.model_digest,
            "LOCAL_MODEL_IDENTITY_UNVERIFIED")


def execute_one(db, binding, plan, reservation, *, authorize, read_model_digest, candidate):
    """Durably stage a single category; do not advance checkpoint yet.

    'authorize' must verify real Orchestra/backend inflight authorization for
    this precise plan, binding and reservation. 'candidate' is an existing
    trusted bounded *local* model adapter (one call, no retry/network fallback).
    This module deliberately does not provide these live dependencies.
    """
    require(type(plan) is Plan and is_sha(reservation), "DISPATCH_INVALID")
    with transaction(db):
        answers = _checkpoint(db, binding)
        require(_pending(db, binding) is None, "RECONCILIATION_REQUIRED")
        current, batch = _next(binding, answers)
        require(current is not None and plan == current, "CHECKPOINT_CHANGED")
        _verify_authority(authorize, binding, plan, reservation, "begin")
        _verify_model(read_model_digest, binding)
        try:
            db.execute("INSERT INTO foundation_step_evidence "
                       "(reservation,session_id,model_digest,exam_version,step_id,"
                       "checkpoint_digest,status) VALUES(?,?,?,?,?,?,'attempted')",
                       (reservation, binding.session_id, binding.model_digest,
                        binding.exam_version, plan.step_id, plan.checkpoint_digest))
        except sqlite3.Error:
            raise Blocked("ALREADY_ATTEMPTED") from None

    # Committed attempt BEFORE the external local inference. Any crash from
    # here leaves an unresolved row that prevents auto-replay after restart.
    try:
        _verify_authority(authorize, binding, plan, reservation, "begin")
        _verify_model(read_model_digest, binding)
        prompt = canonical({"instruction": "Return only a JSON object mapping question IDs to A or B.",
                            "questions": batch}).decode("utf-8")
        result = parse_answers(candidate(prompt))
        require(set(result) == {q["id"] for q in batch}, "ANSWER_SET_INVALID")
        _verify_model(read_model_digest, binding)
        updated = {**answers, **result}
        evidence = {
            "kind": "foundation-local-smoke", "binding": binding.wire(),
            "manifest_sha256": EXAM_MANIFEST, "plan": plan.wire(),
            "reservation": reservation, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "answers": result, "assessment": grade(json.dumps(updated)),
            "provider_tokens": 0, "certified": False, "status": "assessment_pending",
        }
        digest = sha(evidence)
        with transaction(db):
            current, _ = _next(binding, _checkpoint(db, binding))
            require(plan == current, "CHECKPOINT_CHANGED")
            require(db.execute("UPDATE foundation_step_evidence "
                               "SET status='staged',evidence=?,evidence_sha256=? "
                               "WHERE reservation=? AND status='attempted'",
                               (canonical(evidence).decode(), digest, reservation)).rowcount == 1,
                    "ATTEMPT_CHANGED")
        return Receipt(reservation, digest)
    except Exception:
        # If this write also fails, the original attempted row still blocks.
        try:
            with transaction(db):
                db.execute("UPDATE foundation_step_evidence SET status='unknown' "
                           "WHERE reservation=? AND status='attempted'", (reservation,))
        except Exception:
            pass
        raise Blocked("RECONCILIATION_REQUIRED") from None


def accept_staged(db, binding, plan, receipt, *, authorize):
    """Advance existing checkpoint only upon independently verified authority ack.

    'accept' must resolve the durable canonical backend acknowledgement of the
    same reservation/evidence. The previous provider-only bridge is NOT such
    an acknowledgement for local smoke; see integration notes.
    """
    require(type(plan) is Plan and type(receipt) is Receipt
            and is_sha(receipt.reservation) and is_sha(receipt.evidence_sha256)
            and receipt.provider_tokens == 0 and receipt.certified is False
            and receipt.kind == "foundation-local-smoke"
            and receipt.status == "assessment_pending", "EVIDENCE_INVALID")
    with transaction(db):
        answers = _checkpoint(db, binding)
        row = db.execute("SELECT session_id,model_digest,exam_version,step_id,checkpoint_digest,"
                         "status,evidence,evidence_sha256 FROM foundation_step_evidence "
                         "WHERE reservation=?", (receipt.reservation,)).fetchone()
        require(row is not None and tuple(row[:6]) == (
            binding.session_id, binding.model_digest, binding.exam_version,
            plan.step_id, plan.checkpoint_digest, "staged")
            and row[7] == receipt.evidence_sha256, "EVIDENCE_BINDING_CHANGED")
        current, batch = _next(binding, answers)
        require(plan == current, "CHECKPOINT_CHANGED")
        try:
            evidence = json.loads(row[6])
            result = parse_answers(json.dumps(evidence["answers"]))
            updated = {**answers, **result}
            prompt = canonical({"instruction": "Return only a JSON object mapping question IDs to A or B.",
                                "questions": batch})
            expected = {
                "kind": "foundation-local-smoke", "binding": binding.wire(),
                "manifest_sha256": EXAM_MANIFEST, "plan": plan.wire(),
                "reservation": receipt.reservation, "prompt_sha256": hashlib.sha256(prompt).hexdigest(),
                "answers": result, "assessment": grade(json.dumps(updated)),
                "provider_tokens": 0, "certified": False, "status": "assessment_pending",
            }
            require(set(result) == {q["id"] for q in batch} and
                    sha(evidence) == sha(expected) == receipt.evidence_sha256
                    and canonical(evidence).decode() == row[6], "EVIDENCE_INVALID")
        except Exception:
            raise Blocked("EVIDENCE_INVALID") from None
        _verify_authority(authorize, binding, plan, receipt.reservation,
                          "accept", receipt.evidence_sha256)
        require(db.execute("UPDATE foundation_checkpoints SET answers=? "
                           "WHERE session_id=? AND model_digest=? AND exam_version=?",
                           (canonical(updated).decode(), binding.session_id,
                            binding.model_digest, binding.exam_version)).rowcount == 1,
                "CHECKPOINT_CHANGED")
        require(db.execute("UPDATE foundation_step_evidence SET status='accepted' "
                           "WHERE reservation=? AND status='staged'",
                           (receipt.reservation,)).rowcount == 1, "ATTEMPT_CHANGED")
        # Public fixture score is not a certification, nor competence proof.
        return {"status": "progress_recorded", "assessment": grade(json.dumps(updated)),
                "certified": False}


def pending_attempt(db, binding):
    """Read-only restart reconciliation view, withholding raw answers."""
    _checkpoint(db, binding)
    try:
        rows = db.execute("SELECT reservation,model_digest,exam_version,step_id,"
                          "checkpoint_digest,status,evidence,evidence_sha256 "
                          "FROM foundation_step_evidence WHERE session_id=? "
                          "AND status<>'accepted' LIMIT 2", (binding.session_id,)).fetchall()
    except sqlite3.Error:
        raise Blocked("EVIDENCE_SCHEMA_REQUIRED") from None
    if not rows:
        return None
    require(len(rows) == 1, "RECONCILIATION_REQUIRED")
    rid, model, version, step, checkpoint, status, raw, digest = rows[0]
    require((model, version) == (binding.model_digest, binding.exam_version)
            and is_sha(rid) and is_sha(checkpoint)
            and step in {"foundation." + group for group in REQUIRED},
            "EVIDENCE_BINDING_CHANGED")
    plan = Plan(step, checkpoint)
    require(status in ("attempted", "staged", "unknown"), "EVIDENCE_INVALID")
    receipt = None
    if status == "staged":
        try:
            evidence = json.loads(raw)
            require(is_sha(digest) and sha(evidence) == digest
                    and canonical(evidence).decode() == raw
                    and evidence["reservation"] == rid
                    and evidence["plan"] == plan.wire()
                    and evidence["binding"] == binding.wire(),
                    "EVIDENCE_INVALID")
        except Exception:
            raise Blocked("EVIDENCE_INVALID") from None
        receipt = Receipt(rid, digest)
    return {"plan": plan, "reservation": rid, "status": status, "receipt": receipt}
