"""Fail-closed assessment of independently obtained test outcomes.

This module does not execute candidate code or authenticate test reports.
Only a trusted isolated test runner may supply outcomes.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Outcome:
    test_id: str
    status: str

def assess(required_ids, outcomes):
    required = tuple(required_ids)
    if not required or len(set(required)) != len(required):
        raise ValueError("A nonempty unique test manifest is required")
    seen = {}
    for outcome in outcomes:
        if outcome.test_id not in required or outcome.test_id in seen:
            raise ValueError("Unexpected or duplicate test outcome")
        if outcome.status not in ("passed", "failed", "blocked", "not_run"):
            raise ValueError("Invalid test status")
        seen[outcome.test_id] = outcome.status
    passed = sum(seen.get(key) == "passed" for key in required)
    complete = passed == len(required)
    return {
        "score": 100 if complete else min(99, 100 * passed // len(required)),
        "complete": complete,
        "passed": passed,
        "total": len(required),
        "remaining": [key for key in required if seen.get(key) != "passed"],
    }
