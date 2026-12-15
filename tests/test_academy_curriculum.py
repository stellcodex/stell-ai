import unittest
from runtime_app.academy import TOPICS, connect, tick

class CurriculumTests(unittest.TestCase):
    def test_full_rotation(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        actual = {tick(db, i*600)[1] for i in range(len(TOPICS))}
        self.assertEqual(actual, set(TOPICS))
        for domain in ("computing", "cad", "science", "manufacturing", "tooling"):
            self.assertTrue(any(t.startswith(domain+":") for t in actual))
        self.assertIn("solidworks_vba", actual)
