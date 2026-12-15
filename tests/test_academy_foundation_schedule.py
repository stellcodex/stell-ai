import sqlite3
import unittest
from unittest.mock import Mock
from academy_runner.foundation_schedule import tick

class ScheduleTests(unittest.TestCase):
    def test_slots(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        run=Mock(return_value={"status":"paused"})
        self.assertEqual(tick(db,600,run)["status"],"cycle")
        self.assertEqual(tick(db,1199,run)["status"],"waiting")
        self.assertEqual(tick(db,1200,run)["status"],"cycle")
        self.assertEqual(tick(db,600,run)["status"],"waiting")
        self.assertEqual(run.call_count,2)
    def test_failure(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        with self.assertRaises(RuntimeError):
            tick(db,600,Mock(side_effect=RuntimeError))
        self.assertEqual(tick(db,601,Mock())["status"],"waiting")
