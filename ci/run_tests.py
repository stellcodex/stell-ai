"""Discover the entire suite and fail closed if the approved baseline disappears."""

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Approved prototype tests, including the original mock-backend CAD contracts.
# New tests are discovered automatically; remove baseline IDs only by review.
REQUIRED_TESTS = {
    'test_manager_legacy_cad.LegacyCADTests.test_legacy_plan_approval_and_geometry_contract',
    'test_manager_legacy_cad.LegacyCADTests.test_legacy_routes_and_input_validation',
    'test_manager_planner.PlannerTests.test_turkish_multi_department',
    'test_manager_planner.PlannerTests.test_natural_turkish',
    'test_manager_planner.PlannerTests.test_every_department',
    'test_manager_planner.PlannerTests.test_unclear_and_conflicting_atomic',
    'test_manager_planner.PlannerTests.test_unsupported_even_if_approval_claimed',
    'test_manager_planner.PlannerTests.test_limits',
    'test_manager_planner.PlannerTests.test_endpoint_authorization_and_validation',
}


def test_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from test_ids(item)
        else:
            yield item.id()


def main():
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT / "tests"), pattern="test*.py")
    found = set(test_ids(suite))
    missing = REQUIRED_TESTS - found
    if loader.errors or missing:
        for error in loader.errors:
            print(error, file=sys.stderr)
        for name in sorted(missing):
            print(f"Missing required test: {name}", file=sys.stderr)
        return 1

    print(f"Python {sys.version.split()[0]}: {suite.countTestCases()} discovered tests",
          flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped or result.expectedFailures:
        print("CI requires all discovered tests to run without skips or expected failures",
              file=sys.stderr)
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
