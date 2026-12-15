import json
import unittest
from academy_runner.foundation_exam import CASES, questions, grade
from runtime_app.academy_foundation import REQUIRED

class FoundationExamTests(unittest.TestCase):
    def test_scoring(self):
        answers = {row[0]:row[-1] for row in CASES}
        self.assertEqual(grade(json.dumps(answers))["score"],100)
        self.assertFalse(grade("{}")["complete"])
        key = next(iter(answers))
        answers[key] = "A" if answers[key] == "B" else "B"
        self.assertFalse(grade(json.dumps(answers))["complete"])
    def test_invalid(self):
        for raw in ('{"p1":"A","p1":"B"}','{"unknown":"A"}','[]','{"p1":true}'):
            with self.assertRaises(ValueError):
                grade(raw)
    def test_questions_hide_key(self):
        for category in REQUIRED:
            for question in questions(category):
                self.assertEqual(set(question), {"id","question","choices"})
