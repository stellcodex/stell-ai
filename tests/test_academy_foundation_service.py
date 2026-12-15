import json
import sqlite3
import unittest
from unittest.mock import Mock
from runtime_app.academy_resources import HostState
from academy_runner.foundation_service import service_tick

class ServiceTests(unittest.TestCase):
    def test_service(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        candidate=Mock(side_effect=lambda p:json.dumps({q["id"]:"A" for q in json.loads(p)["questions"]}))
        telemetry=lambda:HostState(3*1024**3,10,False,False,0)
        def run(now,enabled=True):
            return service_tick(db,now,"s","m",candidate,telemetry,lambda:enabled)
        self.assertEqual(run(600,False)["status"],"disabled")
        candidate.assert_not_called()
        result=run(600)
        self.assertEqual(result["result"]["status"],"smoke_finished")
        self.assertIsNotNone(result["result"]["lesson"])
        self.assertFalse(result["result"]["certified"])
        self.assertEqual(candidate.call_count,12)
        self.assertEqual(run(601)["status"],"waiting")
        run(1200)
        self.assertEqual(candidate.call_count,12)
