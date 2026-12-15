"""Authenticate reports from a separately trusted Windows measurement adapter."""
import hashlib
import hmac
import json
import re
from academy_runner.cad_manifest import evaluate_measurements

def verify_report(raw, signature, key, expected_job, candidate_sha, artifact_sha):
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("A dedicated report key of at least 32 bytes is required")
    if len(raw) > 65536:
        raise ValueError("Report too large")
    expected = hmac.new(key, raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise ValueError("Invalid report signature")
    report = json.loads(raw)
    if not isinstance(report, dict):
        raise ValueError("Invalid report")
    for digest in (candidate_sha, artifact_sha):
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Invalid expected digest")
    for field, value in {"job_id": expected_job, "candidate_sha256": candidate_sha,
                         "artifact_sha256": artifact_sha, "manifest": "CAD-001-v1"}.items():
        if report.get(field) != value:
            raise ValueError("Report identity mismatch: " + field)
    if not isinstance(report.get("measurements"), dict):
        raise ValueError("Missing measurements")
    return evaluate_measurements(report["measurements"])
