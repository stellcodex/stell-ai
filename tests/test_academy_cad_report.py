import hashlib
import hmac
import json
import unittest
from academy_runner.cad_report import verify_report

class ReportTests(unittest.TestCase):
    def test_binding_and_tampering(self):
        key = b"k" * 32
        a, b = "a"*64, "b"*64
        raw = json.dumps({"job_id":"job1", "candidate_sha256":a,
                          "artifact_sha256":b, "manifest":"CAD-001-v1",
                          "measurements":{"x_mm":100}}).encode()
        sig = hmac.new(key, raw, hashlib.sha256).hexdigest()
        self.assertEqual(verify_report(raw,sig,key,"job1",a,b)["x_mm"], "passed")
        for payload, job in ((raw+b" ", "job1"), (raw, "job2")):
            with self.assertRaises(ValueError):
                verify_report(payload,sig,key,job,a,b)
        with self.assertRaises(ValueError):
            verify_report(raw,sig,b"short","job1",a,b)
