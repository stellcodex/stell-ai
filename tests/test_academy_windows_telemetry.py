import unittest
from academy_runner.windows_telemetry import cpu_percent

class WindowsTelemetryTests(unittest.TestCase):
    def test_cpu(self):
        self.assertEqual(cpu_percent((0,0,0),(80,90,10)),20)
        self.assertEqual(cpu_percent((0,0,0),(0,50,50)),100)
        for after in ((0,0,0),(101,100,0),(-1,10,10)):
            with self.assertRaises(ValueError):
                cpu_percent((0,0,0),after)
