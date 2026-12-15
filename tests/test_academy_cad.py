import unittest
from academy_runner.cad_manifest import CAD001, evaluate_measurements

class CADTests(unittest.TestCase):
    def test_nominal(self):
        report = dict(CAD001, single_valid_solid=True, open_top=True, parasolid_reimport_valid=True)
        self.assertEqual(set(evaluate_measurements(report).values()), {"passed"})

    def test_missing_and_invalid(self):
        result = evaluate_measurements({"x_mm": 99, "wall_mm": True, "z_mm": float("nan")})
        self.assertEqual(result["x_mm"], "failed")
        self.assertEqual(result["wall_mm"], "failed")
        self.assertEqual(result["z_mm"], "failed")
        self.assertEqual(result["parasolid_reimport_valid"], "not_run")
