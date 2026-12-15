"""Trusted CAD measurement rubric. Does not execute macros or authenticate reports."""
import math

# Open-top box, outside dimensions and outside vertical corner radius.
CAD001 = {"x_mm": 100.0, "y_mm": 100.0, "z_mm": 30.0,
          "wall_mm": 2.0, "bottom_mm": 2.0, "outer_radius_mm": 10.0}
TOLERANCE_MM = 0.05

def evaluate_measurements(report):
    results = {}
    for key, expected in CAD001.items():
        value = report.get(key)
        results[key] = ("not_run" if value is None else
            "passed" if type(value) in (float, int) and math.isfinite(value)
            and abs(value - expected) <= TOLERANCE_MM else "failed")
    for key in ("single_valid_solid", "open_top", "parasolid_reimport_valid"):
        value = report.get(key)
        results[key] = "passed" if value is True else "not_run" if value is None else "failed"
    return results
