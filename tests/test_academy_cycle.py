import unittest
import json
from runtime_app.academy import connect, run_cycle

class CycleTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def test_candidate_persisted_once(self):
        calls = []
        def generate(*args):
            calls.append(args)
            return {"status": "awaiting_validation", "candidate": "example"}
        for now in (600, 601):
            self.assertEqual(run_cycle(self.db, now, generate, "local", "model")[2], "awaiting_validation")
        self.assertEqual(len(calls), 1)
        evidence = self.db.execute("SELECT evidence FROM jobs").fetchone()[0]
        self.assertEqual(json.loads(evidence)["candidate"], "example")

    def test_failure_retry(self):
        def fail(*args):
            raise TimeoutError()
        self.assertEqual(run_cycle(self.db, 600, fail, "local", "model")[2], "model_error:TimeoutError")
        self.assertEqual(self.db.execute("SELECT status FROM jobs").fetchone()[0], "awaiting_model")
        self.assertEqual(run_cycle(self.db, 601, lambda *a: {"status":"awaiting_validation","candidate":"example"}, "local", "model")[2], "awaiting_validation")

    def test_missing_model(self):
        self.assertEqual(run_cycle(self.db, 600, None, "local", "")[2], "awaiting_model")
