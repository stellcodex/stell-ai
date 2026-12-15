import sqlite3
import tempfile
import unittest
from pathlib import Path
from runtime_app.academy import connect, tick, recover_cycle
from runtime_app.academy_assessment import Outcome
from runtime_app.academy_ledger import initialize, record_verified, pending_jobs

class LedgerTests(unittest.TestCase):
    def test_restart_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "academy.db"
            db = connect(path)
            initialize(db)
            tick(db, 600)
            record_verified(db, "a1", "job1", "v1", ["t"], [Outcome("t","failed")])
            db.close()
            db = connect(path)
            try:
                self.assertEqual(len(pending_jobs(db)), 1)
                with self.assertRaises(sqlite3.IntegrityError):
                    record_verified(db, "a1", "job1", "v1", ["t"], [Outcome("t","passed")])
                self.assertTrue(record_verified(db, "a2", "job1", "v1", ["t"], [Outcome("t","passed")])["complete"])
                self.assertEqual(db.execute("SELECT count(*) FROM academy_attempts").fetchone()[0], 2)
            finally:
                db.close()

    def test_bounded_recovery(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        tick(db, 600)
        tick(db, 1200)
        calls = []
        def generate(*args):
            calls.append(args)
            return {"status":"awaiting_validation","candidate":"example"}
        recover_cycle(db, 1800, generate, "local", "model")
        self.assertEqual(len(calls), 2)
        self.assertEqual([row[0] for row in pending_jobs(db)], [2])
