"""Offline registration of an archived q/v LoRA for a *new* Foundation evaluation.

This prepares one isolated, pending record. It never creates a runnable
checkpoint, asserts a loaded model identity, contacts a provider, or starts a
scheduler. A separate trusted runtime admission is required.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import tempfile

from academy_runner.foundation_exam import EXAM_VERSION

SELECTED = frozenset({
    "adapter_config.json", "adapter_model.safetensors", "added_tokens.json",
    "chat_template.jinja", "merges.txt", "special_tokens_map.json",
    "tokenizer.json", "tokenizer_config.json", "vocab.json",
    "run.json", "trainer_state.json", "eval.json", "metrics.json",
})
OMITTED = frozenset({"README.md", "training_args.bin"})
SHA = re.compile(r"[a-f0-9]{64}")
REV = re.compile(r"[a-f0-9]{40}")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SESSION = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
TENSOR = re.compile(
    r"base_model\.model\.model\.layers\.(0|[1-9][0-9]*)\.self_attn\."
    r"(q_proj|v_proj)\.lora_([AB])\.weight"
)
DTYPES = {"F32": 4, "F16": 2, "BF16": 2}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def unique_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key")
        value[key] = item
    return value


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def open_regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "not a regular file")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def read_bounded(path, limit=1024 * 1024):
    with open_regular(path) as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit, "metadata too large")
    return raw


def hash_file(path):
    with open_regular(path) as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect_adapter(path, rank):
    with open_regular(path) as f:
        size = os.fstat(f.fileno()).st_size
        prefix = f.read(8)
        require(len(prefix) == 8, "truncated safetensors prefix")
        header_size = struct.unpack("<Q", prefix)[0]
        require(2 <= header_size <= 1024 * 1024 and header_size <= size - 8,
                "invalid safetensors header size")
        header = parse(f.read(header_size))
    require(isinstance(header, dict), "safetensors header is not an object")
    metadata = header.pop("__metadata__", {})
    require(isinstance(metadata, dict) and all(isinstance(v, str) for v in metadata.values()),
            "invalid safetensors metadata")
    groups, spans, shapes = {}, [], {}
    for name, item in header.items():
        m = TENSOR.fullmatch(name)
        require(m is not None and isinstance(item, dict) and
                set(item) == {"dtype", "shape", "data_offsets"}, "unsupported tensor name or fields")
        layer, proj, kind = int(m[1]), m[2], m[3]
        dtype, shape, offsets = item["dtype"], item["shape"], item["data_offsets"]
        require(isinstance(dtype, str) and dtype in DTYPES and isinstance(shape, list)
                and len(shape) == 2 and all(type(x) is int and 0 < x <= 1000000 for x in shape),
                "invalid tensor dtype or dimensions")
        require(isinstance(offsets, list) and len(offsets) == 2
                and all(type(x) is int for x in offsets)
                and 0 <= offsets[0] < offsets[1] <= size - 8 - header_size
                and offsets[1] - offsets[0] == math.prod(shape) * DTYPES[dtype],
                "invalid tensor byte span")
        require((shape[0] if kind == "A" else shape[1]) == rank, "LoRA rank mismatch")
        key = (layer, proj)
        groups.setdefault(key, {})[kind] = tuple(shape)
        check = (proj, kind)
        require(check not in shapes or shapes[check] == (tuple(shape), dtype),
                "inconsistent tensor shape or dtype across layers")
        shapes[check] = (tuple(shape), dtype)
        spans.append(tuple(offsets))
    layers = {layer for layer, _ in groups}
    require(bool(layers) and len(layers) <= 1024 and layers == set(range(len(layers))),
            "missing or invalid layer indices")
    require(set(groups) == {(layer, proj) for layer in layers for proj in ("q_proj", "v_proj")}
            and all(set(g) == {"A", "B"} for g in groups.values()), "missing adapter tensors")
    require(shapes[("q_proj", "A")][0][1] == shapes[("v_proj", "A")][0][1],
            "inconsistent input dimensions")
    pos = 0
    for a, b in sorted(spans):
        require(a == pos, "tensor payload overlap or gap")
        pos = b
    require(pos == size - 8 - header_size, "unaccounted tensor payload")
    return {"tensors": len(header), "layers": len(layers), "payload_bytes": pos,
            "rank": rank, "file_bytes": size,
            "shapes": {"/".join(key): {"shape": list(value[0]), "dtype": value[1]}
                       for key, value in sorted(shapes.items())}}


def verify_archive(archive_dir, base_repo, base_revision, base_weights_sha256):
    """Verify this staged, offline archive; no code, templates or pickle are executed."""
    require(matches(REPO, base_repo) and matches(REV, base_revision)
            and matches(SHA, base_weights_sha256), "base model pin required")
    root = Path(archive_dir)
    require(root.is_dir() and not root.is_symlink(), "invalid archive directory")
    require({f.name for f in root.iterdir()} == SELECTED | {"READY.json"},
            "staged archive entries do not match safe allowlist")
    raw = read_bounded(root / "READY.json")
    manifest = parse(raw)
    require(isinstance(manifest, dict) and set(manifest) == SELECTED | OMITTED
            and all(matches(SHA, v) for v in manifest.values()), "invalid archive manifest")
    for name in sorted(SELECTED):
        require(hash_file(root / name) == manifest[name], "archive hash mismatch: " + name)
    def meta(name):
        value = parse(read_bounded(root / name))
        require(isinstance(value, dict), "metadata object required: " + name)
        return value
    adapter, run, trainer = (meta(name) for name in
                             ("adapter_config.json", "run.json", "trainer_state.json"))
    metrics, evaluation = meta("metrics.json"), meta("eval.json")
    rank = adapter.get("r")
    require(adapter.get("base_model_name_or_path") == base_repo
            and adapter.get("peft_type") == "LORA" and adapter.get("task_type") == "CAUSAL_LM"
            and adapter.get("bias") == "none" and adapter.get("inference_mode") is True
            and adapter.get("revision") in (None, base_revision)
            and isinstance(adapter.get("target_modules"), list)
            and sorted(adapter["target_modules"]) == ["q_proj", "v_proj"]
            and type(rank) is int and 0 < rank <= 1024, "unsupported adapter configuration")
    require(all(not adapter.get(k) for k in (
        "rank_pattern", "alpha_pattern", "modules_to_save", "layer_replication",
        "layers_to_transform", "layers_pattern", "exclude_modules", "target_parameters",
        "trainable_token_indices", "auto_mapping", "fan_in_fan_out", "lora_bias",
        "use_dora", "use_qalora", "use_rslora", "megatron_config", "corda_config",
        "eva_config", "loftq_config")), "unsupported adapter feature")
    step = run.get("step")
    epoch = trainer.get("epoch")
    require(run.get("phase") == "completed" and run.get("model") == base_repo
            and metrics.get("model") == base_repo and type(step) is int and step > 0
            and trainer.get("global_step") == trainer.get("max_steps") == metrics.get("step") == step
            and type(epoch) in (float, int) and math.isfinite(epoch) and epoch > 0
            and epoch == trainer.get("num_train_epochs") == metrics.get("epoch") == evaluation.get("epoch"),
            "training completion metadata mismatch")
    info = inspect_adapter(root / "adapter_model.safetensors", rank)
    return {"base_repo": base_repo, "base_revision": base_revision,
            "expected_base_weights_sha256": base_weights_sha256,
            "historical_base_revision": adapter.get("revision"),
            "archive_manifest_sha256": digest(raw),
            "adapter_sha256": manifest["adapter_model.safetensors"],
            "verified_archive_files": len(SELECTED),
            "omitted_archive_files": sorted(OMITTED),
            "archived_training_steps": step, "archived_training_epoch": epoch,
            "adapter_structure": info}


def register_pending(db_path, archive_dir, session_id, base_repo, base_revision,
                     base_weights_sha256):
    """Atomically create a fresh pending record at an unused destination.

    Caller owns the isolated staging directory. No existing DB is opened for
    writing, including historical checkpoints. The actual loaded model digest
    remains NULL until independently verified by a trusted runtime.
    """
    require(matches(SESSION, session_id), "invalid session ID")
    dest = Path(db_path)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(str(dest))
    evidence = verify_archive(archive_dir, base_repo, base_revision, base_weights_sha256)
    record = {"session_id": session_id, "exam_version": EXAM_VERSION,
              "status": "pending_runtime_verification", "model_digest": None,
              "automatic_training": False, "certified": False, "evidence": evidence}
    fd, temporary = tempfile.mkstemp(prefix=".pending-", dir=dest.parent)
    os.close(fd)
    try:
        db = sqlite3.connect(temporary)
        try:
            with db:
                db.execute("""CREATE TABLE evaluation_registration (
                    session_id TEXT PRIMARY KEY, exam_version TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status='pending_runtime_verification'),
                    model_digest TEXT CHECK(model_digest IS NULL),
                    automatic_training INTEGER NOT NULL CHECK(automatic_training=0),
                    certified INTEGER NOT NULL CHECK(certified=0),
                    evidence TEXT NOT NULL)""")
                db.execute("INSERT INTO evaluation_registration VALUES (?,?,?,?,?,?,?)",
                           (session_id, EXAM_VERSION, record["status"], None, 0, 0, canonical(evidence)))
        finally:
            db.close()
        # Same-directory atomic no-overwrite publication; existing DB unchanged.
        os.link(temporary, dest)
    finally:
        os.unlink(temporary)
    return record
