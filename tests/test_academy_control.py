import unittest
from runtime_app.academy import connect
from runtime_app.academy_control import enabled, set_enabled, status

class ControlTests(unittest.TestCase):
    def test_default_and_toggle(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        self.assertFalse(enabled(db))
        set_enabled(db, True)
        self.assertTrue(status(db)["enabled"])
        set_enabled(db, False)
        self.assertFalse(enabled(db))
        self.assertEqual(status(db)["recorded_attempts"], 0)
