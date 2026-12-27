"""Synthetic, offline; no model server, credential or external provider."""
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from academy_runner.foundation_checkpoint import save
from academy_runner.foundation_exam import CASES, EXAM_VERSION
from academy_runner.foundation_step import (
    Binding, Blocked, Receipt, accept_staged, execute_one, pending_attempt,
    prepare_evidence_schema, read_next_plan,
)

KEY = "a" * 64
RID = "b" * 64
BINDING = Binding("existing-session", KEY)
ANSWERS = {row[0]: row[-1] for row in CASES}


def authority(binding, plan, rid, phase, evidence_sha):
    return True  # synthetic test fixture only


def model():
    return KEY


class StepTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "existing.sqlite"
        self.db = sqlite3.connect(self.path)
        self.calls = []
        self.permits = []

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def seed(self, answers=None):
        save(self.db, BINDING.session_id, KEY, EXAM_VERSION, answers or {})

    def prepare(self, answers=None):
        self.seed(answers)
        prepare_evidence_schema(self.db, BINDING)

    def auth(self, *args):
        self.permits.append(args)
        return True

    def candidate(self, prompt):
        doc = json.loads(prompt)
        self.calls.append(doc)
        self.assertEqual(set(doc), {"instruction", "questions"})
        self.assertTrue(all(set(q) == {"id", "question", "choices"} for q in doc["questions"]))
        self.assertTrue(all(set(q["choices"]) == {"A", "B"} for q in doc["questions"]))
        return json.dumps({q["id"]: ANSWERS[q["id"]] for q in doc["questions"]})

    def run_one(self, plan=None, reservation=RID, **kw):
        return execute_one(self.db, BINDING, plan or read_next_plan(self.db, BINDING),
                           reservation, authorize=kw.pop("authorize", self.auth),
                           read_model_digest=kw.pop("read_model_digest", model),
                           candidate=kw.pop("candidate", self.candidate), **kw)

    def answers(self):
        return json.loads(self.db.execute("SELECT answers FROM foundation_checkpoints "
                                         "WHERE session_id=?", (BINDING.session_id,)).fetchone()[0])

    def assert_blocked(self, code, f):
        with self.assertRaises(Blocked) as err:
            f()
        self.assertEqual(err.exception.code, code)

    def test_no_checkpoint_no_ddl(self):
        self.assert_blocked("EXISTING_CHECKPOINT_REQUIRED", lambda: read_next_plan(self.db, BINDING))
        self.assert_blocked("EXISTING_CHECKPOINT_REQUIRED", lambda: prepare_evidence_schema(self.db, BINDING))
        self.assertEqual(self.db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(), [])

    def test_existing_checkpoint_no_schema(self):
        self.seed({"p1": "B"})
        self.assert_blocked("EVIDENCE_SCHEMA_REQUIRED", lambda: read_next_plan(self.db, BINDING))
        self.assertEqual(self.answers(), {"p1": "B"})

    def test_missing_session_never_created(self):
        self.prepare()
        missing = Binding("missing", KEY)
        self.assert_blocked("EXISTING_CHECKPOINT_REQUIRED", lambda: read_next_plan(self.db, missing))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM foundation_checkpoints").fetchone()[0], 1)

    def test_identity_mismatch_no_ddl(self):
        self.seed()
        self.assert_blocked("FOUNDATION_BINDING_CHANGED",
                            lambda: prepare_evidence_schema(self.db, Binding(BINDING.session_id, "c"*64)))
        self.assertIsNone(self.db.execute("SELECT name FROM sqlite_master WHERE name='foundation_step_evidence'").fetchone())

    def test_unknown_exam_version(self):
        self.seed()
        self.assert_blocked("FOUNDATION_BINDING_INVALID",
                            lambda: read_next_plan(self.db, replace(BINDING, exam_version="new")))

    def test_legacy_digest_not_normalized(self):
        self.seed()
        self.assert_blocked("FOUNDATION_BINDING_INVALID",
                            lambda: read_next_plan(self.db, replace(BINDING, model_digest="sha256:"+KEY)))

    def test_partial_checkpoint_one_question_only(self):
        self.prepare({"p1":"B"})
        plan = read_next_plan(self.db, BINDING)
        self.assertEqual(plan.step_id, "foundation.provenance")
        receipt = self.run_one(plan)
        self.assertEqual([x["id"] for x in self.calls[0]["questions"]], ["p2"])
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.answers(), {"p1":"B"})
        self.assertEqual(receipt.provider_tokens, 0)
        self.assertFalse(receipt.certified)
        response = accept_staged(self.db, BINDING, plan, receipt, authorize=self.auth)
        self.assertFalse(response["certified"])
        self.assertEqual(self.answers(), {"p1":"B","p2":"A"})
        self.assertEqual(read_next_plan(self.db, BINDING).step_id, "foundation.corroboration")
        self.assertEqual([x[3] for x in self.permits], ["begin", "begin", "accept"])
        self.assertEqual(self.permits[-1][-1], receipt.evidence_sha256)

    def test_no_provider_receipt_fabrication(self):
        self.prepare()
        r = self.run_one()
        self.assertEqual(r.kind, "foundation-local-smoke")
        self.assertEqual(r.provider_tokens, 0)
        self.assertFalse(hasattr(r, "actual_tokens"))

    def test_stale_plan_never_calls(self):
        self.prepare()
        plan = read_next_plan(self.db, BINDING)
        save(self.db, BINDING.session_id, KEY, EXAM_VERSION, {"p1":"B"})
        self.assert_blocked("CHECKPOINT_CHANGED", lambda: self.run_one(plan))
        self.assertEqual(self.calls, [])

    def test_unauthorized_no_attempt(self):
        self.prepare()
        self.assert_blocked("EXECUTION_AUTHORITY_UNVERIFIED", lambda: self.run_one(authorize=lambda *a: False))
        self.assertIsNone(pending_attempt(self.db, BINDING))
        self.assertEqual(self.calls, [])

    def test_revoked_after_claim(self):
        self.prepare()
        checks = iter([True, False])
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: self.run_one(authorize=lambda *a:next(checks)))
        self.assertEqual(self.calls, [])
        self.assertEqual(pending_attempt(self.db, BINDING)["status"], "unknown")

    def test_measured_model_mismatch_no_call(self):
        self.prepare()
        self.assert_blocked("LOCAL_MODEL_IDENTITY_UNVERIFIED", lambda: self.run_one(read_model_digest=lambda:"c"*64))
        self.assertEqual(self.calls, [])

    def test_model_changed_mid_inference(self):
        self.prepare()
        identities = iter([KEY, KEY, "c"*64])
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: self.run_one(read_model_digest=lambda:next(identities)))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(pending_attempt(self.db, BINDING)["status"], "unknown")
        self.assertEqual(self.answers(), {})

    def test_invalid_answer_set_no_replay(self):
        self.prepare()
        plan = read_next_plan(self.db, BINDING)
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: self.run_one(plan,candidate=lambda _: '{"p1":"B","c1":"A"}'))
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: self.run_one(plan))
        self.assertEqual(self.answers(), {})

    def test_duplicate_json_no_progress(self):
        self.prepare()
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: self.run_one(candidate=lambda _: '{"p1":"B","p1":"A","p2":"A"}'))
        self.assertEqual(self.answers(), {})

    def test_restarted_staged_receipt_recovers_without_model_call(self):
        self.prepare()
        plan = read_next_plan(self.db, BINDING)
        r = self.run_one(plan)
        self.db.close()
        self.db = sqlite3.connect(self.path)
        pending = pending_attempt(self.db, BINDING)
        self.assertEqual((pending["plan"],pending["receipt"],pending["status"]), (plan,r,"staged"))
        self.assert_blocked("RECONCILIATION_REQUIRED", lambda: read_next_plan(self.db,BINDING))
        self.assert_blocked("EXECUTION_AUTHORITY_UNVERIFIED", lambda: accept_staged(self.db,BINDING,plan,r,authorize=lambda *a:False))
        self.assertEqual(self.answers(), {})
        self.assertEqual(pending_attempt(self.db,BINDING)["receipt"], r)
        accept_staged(self.db,BINDING,plan,r,authorize=authority)
        self.assertIsNone(pending_attempt(self.db,BINDING))
        self.assertEqual(len(self.calls),1)

    def test_wrong_receipt_rejected(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        r = self.run_one(p)
        self.assert_blocked("EVIDENCE_INVALID", lambda: accept_staged(self.db,BINDING,p,replace(r,provider_tokens=1),authorize=authority))
        self.assert_blocked("EVIDENCE_BINDING_CHANGED", lambda: accept_staged(self.db,BINDING,p,replace(r,evidence_sha256="c"*64),authorize=authority))
        self.assertEqual(self.answers(),{})

    def test_tamper_rejected(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        r = self.run_one(p)
        with self.db:
            self.db.execute("UPDATE foundation_step_evidence SET evidence='{}'")
        self.assert_blocked("EVIDENCE_INVALID",lambda:pending_attempt(self.db,BINDING))
        self.assert_blocked("EVIDENCE_INVALID",lambda:accept_staged(self.db,BINDING,p,r,authorize=authority))

    def test_checkpoint_changed_during_model(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        def competing(prompt):
            with sqlite3.connect(self.path) as old:
                save(old,BINDING.session_id,KEY,EXAM_VERSION,{"p1":"A"})
            return self.candidate(prompt)
        self.assert_blocked("RECONCILIATION_REQUIRED",lambda:self.run_one(p,candidate=competing))
        self.assertEqual(self.answers(),{"p1":"A"})
        self.assertEqual(pending_attempt(self.db,BINDING)["status"],"unknown")

    def test_no_new_attempt_while_staged(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        self.run_one(p)
        self.assert_blocked("RECONCILIATION_REQUIRED",lambda:self.run_one(p,reservation="c"*64))
        self.assertEqual(len(self.calls),1)

    def test_wrong_answer_recorded_not_certified(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        r = self.run_one(p,candidate=lambda _: '{"p1":"A","p2":"B"}')
        result = accept_staged(self.db,BINDING,p,r,authorize=authority)
        self.assertEqual(result["assessment"]["passed"],0)
        self.assertFalse(result["certified"])
        self.assertEqual(self.answers(),{"p1":"A","p2":"B"})

    def test_finished_smoke_not_certification(self):
        self.prepare(ANSWERS)
        self.assertIsNone(read_next_plan(self.db,BINDING))
        self.assertEqual(self.calls,[])

    def test_completion_and_duplicate_accept(self):
        self.prepare({k:v for k,v in ANSWERS.items() if k!="r2"})
        p = read_next_plan(self.db,BINDING)
        r = self.run_one(p)
        result = accept_staged(self.db,BINDING,p,r,authorize=authority)
        self.assertTrue(result["assessment"]["complete"])
        self.assertFalse(result["certified"])
        self.assertIsNone(read_next_plan(self.db,BINDING))
        self.assert_blocked("EVIDENCE_BINDING_CHANGED",lambda:accept_staged(self.db,BINDING,p,r,authorize=authority))

    def test_real_process_death_during_dispatch(self):
        self.prepare()
        script = """
import os,sqlite3,sys
from academy_runner.foundation_step import *
b=Binding('existing-session','a'*64)
with sqlite3.connect(sys.argv[1]) as db:
    p=read_next_plan(db,b)
    execute_one(db,b,p,'b'*64,authorize=lambda *a:True,
                read_model_digest=lambda:'a'*64,candidate=lambda _:os._exit(17))
"""
        result = subprocess.run([sys.executable,"-c",script,str(self.path)], check=False)
        self.assertEqual(result.returncode,17)
        self.db.close()
        self.db = sqlite3.connect(self.path)
        pending = pending_attempt(self.db,BINDING)
        self.assertEqual(pending["status"],"attempted")
        self.assertIsNone(pending["receipt"])
        self.assert_blocked("RECONCILIATION_REQUIRED",lambda:read_next_plan(self.db,BINDING))
        self.assertEqual(self.answers(),{})

    def test_competing_connection_cannot_dispatch_same_step(self):
        self.prepare()
        plan = read_next_plan(self.db,BINDING)
        with sqlite3.connect(self.path) as competitor:
            def competing(prompt):
                self.assert_blocked("RECONCILIATION_REQUIRED", lambda: execute_one(
                    competitor,BINDING,plan,"c"*64,authorize=authority,
                    read_model_digest=model,candidate=lambda _:self.fail("Duplicate invocation")))
                return self.candidate(prompt)
            receipt = self.run_one(plan,candidate=competing)
        self.assertEqual(receipt.kind,"foundation-local-smoke")
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM foundation_step_evidence").fetchone()[0],1)

    def test_corrupt_existing_checkpoint_no_mutation(self):
        self.seed()
        with self.db:
            self.db.execute("UPDATE foundation_checkpoints SET answers='not json'")
        self.assert_blocked("CHECKPOINT_INVALID", lambda:prepare_evidence_schema(self.db,BINDING))
        self.assertEqual(self.db.execute("SELECT answers FROM foundation_checkpoints").fetchone()[0], "not json")
        self.assertIsNone(self.db.execute("SELECT name FROM sqlite_master WHERE name='foundation_step_evidence'").fetchone())

    def test_changed_checkpoint_before_accept(self):
        self.prepare()
        plan = read_next_plan(self.db,BINDING)
        receipt = self.run_one(plan)
        save(self.db,BINDING.session_id,KEY,EXAM_VERSION,{"p1":"A"})
        self.assert_blocked("CHECKPOINT_CHANGED", lambda:accept_staged(self.db,BINDING,plan,receipt,authorize=authority))
        self.assertEqual(self.answers(),{"p1":"A"})
        self.assertEqual(pending_attempt(self.db,BINDING)["status"],"staged")

    def test_atomic_checkpoint_evidence_commit(self):
        self.prepare()
        p = read_next_plan(self.db,BINDING)
        r = self.run_one(p)
        with self.db:
            self.db.execute("""CREATE TRIGGER reject_accept BEFORE UPDATE ON foundation_step_evidence
                WHEN NEW.status='accepted' BEGIN SELECT RAISE(ABORT,'injected write failure'); END""")
        with self.assertRaises(sqlite3.Error):
            accept_staged(self.db,BINDING,p,r,authorize=authority)
        self.assertEqual(self.answers(),{})
        self.assertEqual(pending_attempt(self.db,BINDING)["status"],"staged")

if __name__ == "__main__":
    unittest.main()
