import json
import unittest
from academy_runner.foundation_cycle import cycle
from academy_runner.foundation_exam import CASES

class CycleTests(unittest.TestCase):
    def test_pass_not_certified(self):
        key = {row[0]:row[-1] for row in CASES}
        def candidate(prompt):
            return json.dumps({q["id"]:key[q["id"]] for q in json.loads(prompt)["questions"]})
        result = cycle(candidate,lambda:True)
        self.assertEqual(result["status"],"holdout_required")
        self.assertFalse(result["certified"])
        self.assertIsNone(result["lesson"])
    def test_remediation(self):
        def candidate(prompt):
            return json.dumps({q["id"]:"A" for q in json.loads(prompt)["questions"]})
        result = cycle(candidate,lambda:True)
        self.assertEqual(result["status"],"guidance_pending")
        self.assertIsNotNone(result["lesson"])
        self.assertFalse(result["certified"])
    def test_pause(self):
        result = cycle(None,lambda:False)
        self.assertEqual(result["status"],"paused")
        self.assertIsNone(result["lesson"])
