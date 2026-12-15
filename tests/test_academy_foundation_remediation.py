import unittest
from academy_runner.foundation_remediation import next_lesson
from academy_runner.foundation_exam import grade

class RemediationTests(unittest.TestCase):
    def test_target(self):
        self.assertEqual(next_lesson(grade("{}"))["category"],"provenance")
        self.assertEqual(next_lesson({"remaining":["privacy"],"complete":False})["category"],"privacy")
        self.assertIsNone(next_lesson({"remaining":[],"complete":True,"score":100}))
    def test_invalid(self):
        for value in (None,{},{"remaining":["unknown"]},{"remaining":["privacy","privacy"]},{"remaining":[],"complete":False}):
            with self.assertRaises(ValueError):
                next_lesson(value)
