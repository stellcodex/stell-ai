import json
import sqlite3
import unittest
from academy_runner.foundation_resume import resume_exam

class ResumeTests(unittest.TestCase):
    def test_resume(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        calls = []
        def candidate(prompt):
            ids = [q["id"] for q in json.loads(prompt)["questions"]]
            calls.extend(ids)
            return json.dumps({k:"A" for k in ids})
        first = resume_exam(db,"s","m",candidate,lambda:len(calls)<2)
        self.assertEqual(first["status"],"paused")
        self.assertEqual(len(calls),2)
        second = resume_exam(db,"s","m",candidate,lambda:True)
        self.assertEqual(second["status"],"smoke_finished")
        self.assertEqual(len(calls),24)
        self.assertEqual(len(set(calls)),24)
        self.assertFalse(second["certified"])
        resume_exam(db,"s","m",candidate,lambda:True)
        self.assertEqual(len(calls),24)
