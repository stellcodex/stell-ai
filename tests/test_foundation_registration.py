"""Tiny synthetic fixtures only; never contain private archive or customer content."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest

from academy_runner.foundation_registration import (
    SELECTED, OMITTED, register_pending, verify_archive,
)

BASE = ("example/model", "1" * 40, "2" * 64)


class RegistrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "archive"
        self.archive.mkdir()
        for name in SELECTED:
            (self.archive / name).write_text("{}")
        self.write_json("adapter_config.json", {
            "base_model_name_or_path": BASE[0], "peft_type": "LORA",
            "task_type": "CAUSAL_LM", "inference_mode": True, "bias": "none",
            "target_modules": ["q_proj", "v_proj"], "r": 2, "revision": None,
        })
        self.write_json("run.json", {"phase": "completed", "model": BASE[0], "step": 4})
        self.write_json("trainer_state.json", {
            "global_step": 4, "max_steps": 4, "epoch": 2, "num_train_epochs": 2,
        })
        self.write_json("metrics.json", {"model": BASE[0], "step": 4, "epoch": 2})
        self.write_json("eval.json", {"epoch": 2})
        self.header = {}
        offset = 0
        for proj in ("q_proj", "v_proj"):
            for kind, shape in (("A", [2, 4]), ("B", [4, 2])):
                key = f"base_model.model.model.layers.0.self_attn.{proj}.lora_{kind}.weight"
                self.header[key] = {"dtype": "F32", "shape": shape,
                                    "data_offsets": [offset, offset + 32]}
                offset += 32
        self.tensor_bytes = offset
        self.write_tensors()
        self.refresh()

    def write_json(self, name, payload):
        (self.archive / name).write_text(json.dumps(payload))

    def write_tensors(self):
        raw = json.dumps(self.header).encode()
        (self.archive / "adapter_model.safetensors").write_bytes(
            struct.pack("<Q", len(raw)) + raw + bytes(self.tensor_bytes))

    def refresh(self):
        manifest = {name: hashlib.sha256((self.archive / name).read_bytes()).hexdigest()
                    for name in SELECTED}
        manifest.update({name: "f" * 64 for name in OMITTED})
        self.write_json("READY.json", manifest)

    def register(self):
        return register_pending(self.root / "pending.sqlite3", self.archive, "new-session", *BASE)

    def blocked(self):
        with self.assertRaises((ValueError, OSError)):
            self.register()
        self.assertFalse((self.root / "pending.sqlite3").exists())

    def test_fresh_registration_is_not_runnable(self):
        record = self.register()
        self.assertIsNone(record["model_digest"])
        self.assertFalse(record["automatic_training"])
        self.assertFalse(record["certified"])
        self.assertEqual(record["status"], "pending_runtime_verification")
        self.assertEqual(record["evidence"]["adapter_structure"]["tensors"], 4)
        path = self.root / "pending.sqlite3"
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),
                             [("evaluation_registration",)])
            self.assertEqual(db.execute("SELECT model_digest,automatic_training,certified "
                                        "FROM evaluation_registration").fetchone(), (None, 0, 0))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE evaluation_registration SET model_digest=?", ("a" * 64,))

    def test_no_overwrite(self):
        dest = self.root / "pending.sqlite3"
        dest.write_bytes(b"existing checkpoint")
        with self.assertRaises(FileExistsError):
            self.register()
        self.assertEqual(dest.read_bytes(), b"existing checkpoint")

    def test_tampered_file(self):
        self.write_json("metrics.json", {"fake": True})
        self.blocked()

    def test_extra_pickle(self):
        (self.archive / "training_args.bin").write_bytes(b"not safe")
        self.blocked()

    def test_symlink(self):
        path = self.archive / "tokenizer.json"
        target = self.root / "target"
        target.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(target)
        self.blocked()

    def test_missing_tensor(self):
        self.header.pop(next(iter(self.header)))
        self.write_tensors()
        self.refresh()
        self.blocked()

    def test_overlapping_tensor(self):
        key = next(reversed(self.header))
        self.header[key]["data_offsets"] = [0, 32]
        self.write_tensors()
        self.refresh()
        self.blocked()

    def test_wrong_shape(self):
        key = next(iter(self.header))
        self.header[key]["shape"] = [4, 2]
        self.write_tensors()
        self.refresh()
        self.blocked()

    def test_incomplete_training_metadata(self):
        self.write_json("run.json", {"phase": "training", "model": BASE[0], "step": 4})
        self.refresh()
        self.blocked()

    def test_pin_mismatch(self):
        with self.assertRaises(ValueError):
            verify_archive(self.archive, "example/other", BASE[1], BASE[2])

    def test_unpinned_base(self):
        with self.assertRaises(ValueError):
            verify_archive(self.archive, BASE[0], "main", BASE[2])

    def test_duplicate_manifest_key(self):
        path = self.archive / "READY.json"
        raw = path.read_text()
        path.write_text(raw[:-1] + ', "adapter_config.json": "' + "f" * 64 + '"}')
        self.blocked()


if __name__ == "__main__":
    unittest.main()
