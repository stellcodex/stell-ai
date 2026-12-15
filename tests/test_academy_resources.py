import unittest
from dataclasses import replace
from runtime_app.academy_resources import HostState, admission

class ResourceTests(unittest.TestCase):
    def test_admission(self):
        good = HostState(2*1024**3, 59, False, False, 1)
        self.assertEqual(admission(good), "eligible")
        for changes, expected in [
            ({"available_bytes": 2*1024**3-1}, "low_memory"),
            ({"cpu_percent": 60}, "high_cpu"),
            ({"cad_busy": True}, "foreground_priority"),
            ({"interactive_busy": True}, "foreground_priority"),
            ({"age_seconds": 31}, "invalid_telemetry"),
            ({"cpu_percent": float("nan")}, "invalid_telemetry")]:
            self.assertEqual(admission(replace(good, **changes)), expected)
        self.assertEqual(admission(None), "missing_telemetry")
