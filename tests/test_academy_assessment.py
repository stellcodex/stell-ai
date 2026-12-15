import unittest
from runtime_app.academy_assessment import Outcome, assess

class AssessmentTests(unittest.TestCase):
    def test_missing_and_blocked(self):
        result = assess(["a", "b", "c"], [Outcome("a", "passed"), Outcome("b", "blocked")])
        self.assertEqual(result["score"], 33)
        self.assertFalse(result["complete"])
        self.assertEqual(result["remaining"], ["b", "c"])

    def test_complete(self):
        self.assertEqual(assess(["a"], [Outcome("a", "passed")])["score"], 100)

    def test_invalid_reports(self):
        for outcomes in ([Outcome("a", "passed"), Outcome("a", "passed")], [Outcome("b", "passed")], [Outcome("a", "unknown")]):
            with self.assertRaises(ValueError):
                assess(["a"], outcomes)
        with self.assertRaises(ValueError):
            assess([], [])

    def test_failed_regression(self):
        self.assertFalse(assess(["a"], [Outcome("a", "failed")])["complete"])
