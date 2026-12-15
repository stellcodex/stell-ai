import unittest
from academy_runner.programming_manifest import EXAMS, evaluate
from runtime_app.academy_assessment import Outcome

class ProgrammingTests(unittest.TestCase):
    def test_missing_results_never_pass(self):
        for exam in EXAMS:
            self.assertEqual(evaluate(exam, [])["score"], 0)
            self.assertFalse(evaluate(exam, [])["complete"])

    def test_all_required(self):
        for exam, ids in EXAMS.items():
            self.assertEqual(evaluate(exam, [Outcome(i,"passed") for i in ids])["score"],100)
            self.assertFalse(evaluate(exam, [Outcome(i,"passed") for i in ids[:-1]])["complete"])

    def test_unknown_exam(self):
        with self.assertRaises(KeyError):
            evaluate("unknown", [])
