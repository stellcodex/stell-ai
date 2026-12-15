"""Run an untrusted Python candidate in a bounded disposable container.
Run only on a dedicated test host, never with production Docker credentials.
Exit status alone is not proof of correctness.
"""
import subprocess
import uuid
from pathlib import Path

def run_candidate(path, image_id):
    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Invalid candidate file")
    if not image_id.startswith("sha256:") or len(image_id) != 71 or any(c not in "0123456789abcdef" for c in image_id[7:]):
        raise ValueError("Use a locally verified immutable image ID")
    name = "academy-" + uuid.uuid4().hex
    args = ["docker", "run", "--rm", "--name", name, "--pull=never",
            "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--memory=128m",
            "--memory-swap=128m", "--cpus=0.5", "--pids-limit=32",
            "--log-driver=none", "--ulimit", "fsize=65536:65536",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",
            "--mount", f"type=bind,source={path},target=/submission/candidate.py,readonly",
            image_id]
    if "," in str(path):
        raise ValueError("Unsupported mount path")
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=20, check=False)
        return {"status": "exited", "exit_code": result.returncode}
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "exit_code": None}
    finally:
        subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=10, check=False)
