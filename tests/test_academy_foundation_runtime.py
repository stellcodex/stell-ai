import unittest
from unittest.mock import Mock
from runtime_app.academy import connect, guarded_cycle

class FoundationRuntimeTests(unittest.TestCase):
    def test_unverified_runtime_blocks_generation(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        generator = Mock()
        result = guarded_cycle(db, 600, generator, "http://ollama:11434", "model")
        self.assertEqual(result[2], "blocked_pending_independent_assessment")
        generator.assert_not_called()
        self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0], 0)
