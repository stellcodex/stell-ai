import sqlite3
import unittest
from unittest.mock import Mock
from runtime_app.academy_resources import HostState
from academy_runner.foundation_admission import guarded_exam

class AdmissionTests(unittest.TestCase):
    def test_blocked(self):
        for state,reason in [(None,"missing_telemetry"),(HostState(1024,10,False,False,0),"low_memory"),(HostState(3*1024**3,70,False,False,0),"high_cpu"),(HostState(3*1024**3,10,True,False,0),"foreground_priority"),(HostState(3*1024**3,10,False,False,31),"invalid_telemetry")]:
            with self.subTest(reason=reason):
                db=sqlite3.connect(":memory:")
                try:
                    candidate=Mock()
                    result=guarded_exam(db,"s","m",candidate,lambda:state)
                    self.assertEqual(result["status"],"paused")
                    self.assertEqual(result["admission"],reason)
                    candidate.assert_not_called()
                finally:
                    db.close()
