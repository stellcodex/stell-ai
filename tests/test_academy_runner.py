import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from academy_runner.run_python import run_candidate

class RunnerTests(unittest.TestCase):
    def test_isolation_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.py"
            path.write_text("print(1)")
            with patch("academy_runner.run_python.subprocess.run", return_value=Mock(returncode=0)) as run:
                result = run_candidate(path, "sha256:" + "a"*64)
                args = run.call_args_list[0].args[0]
                for flag in ("--network=none", "--read-only", "--cap-drop=ALL", "--memory=128m", "--pids-limit=32"):
                    self.assertIn(flag, args)
                self.assertEqual(result["status"], "exited")
                self.assertEqual(run.call_args_list[1].args[0][:3], ["docker", "rm", "-f"])
    def test_reject_mutable_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.py"
            path.write_text("pass")
            with self.assertRaises(ValueError):
                run_candidate(path, "python:latest")
