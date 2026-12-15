import json
import unittest
from academy_runner.foundation_session import run_exam

class FoundationSessionTests(unittest.TestCase):
    def test_sequential(self):
        calls = []
        def candidate(prompt):
            batch = json.loads(prompt)["questions"]
            calls.append(batch)
            return json.dumps({q["id"]:"A" for q in batch})
        result = run_exam(candidate, lambda: True)
        self.assertEqual(result["status"],"smoke_finished")
        self.assertEqual(len(calls),12)
        self.assertFalse(result["assessment"]["complete"])
    def test_pause(self):
        self.assertEqual(run_exam(None,lambda:False)["status"],"paused")
    def test_bad_candidate(self):
        self.assertEqual(run_exam(lambda _: "{}",lambda:True)["status"],"candidate_error")
