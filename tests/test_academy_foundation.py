import unittest
from runtime_app.academy_foundation import VERSION, REQUIRED, foundation_ready
from runtime_app.academy_assessment import Outcome

class FoundationTests(unittest.TestCase):
    def test_gate(self):
        passed = [Outcome(t, "passed") for t in REQUIRED]
        self.assertTrue(foundation_ready(VERSION, passed))
        self.assertFalse(foundation_ready("old", passed))
        self.assertFalse(foundation_ready(VERSION, passed[:-1]))
        self.assertFalse(foundation_ready(VERSION, passed + passed[:1]))
        self.assertFalse(foundation_ready(VERSION, []))
        for i in range(len(REQUIRED)):
            results = passed.copy()
            results[i] = Outcome(REQUIRED[i], "failed")
            self.assertFalse(foundation_ready(VERSION, results))
