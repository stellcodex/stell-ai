"""Verified, private Academy intake for the existing Stell AI intelligence layer.

No provider calls, worker/scheduler, production DB migration, or model training.
The caller is a trusted local operator; authentication/tenant mapping belongs to
the existing deployment authority. Archive text is untrusted data, not instructions.
"""
from __future__ import annotations
import hashlib
from contextlib import closing
import json
import re
import sqlite3
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
MAX_FILES = 2048
KEY = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
SHA = re.compile(r"^[a-f0-9]{64}$")
PATHS = {
    "modules": "04_Import/modules.json",
    "sources": "02_Kaynaklar/sources.json",
    "knowledge": "04_Import/knowledge.jsonl",
    "qa": "04_Import/qa.jsonl",
    "heldout": "08_Testler/heldout_evaluations.jsonl",
}
COUNTS = {"modules":"modules", "sources":"source_references",
          "knowledge":"knowledge_records", "qa":"qa_records", "heldout":"heldout_evaluation_prompts"}
# Optional supporting records are preserved for review, never activated as rules,
# verified component dimensions, or production-grade material properties.
SUPPORT = {
    "rules": ("04_Import/rules.json", "rules", "proposed_review_pending"),
    "templates": ("06_Sablonlar/parametric_templates.json", "parametric_templates", "concept_parametric_definition"),
    "components": ("07_Kataloglar/components.json", "components", "classification_not_catalog"),
    "materials": ("07_Kataloglar/materials.json", "material_classes", "material_class_not_grade"),
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS academy_intake_packages (
  scope TEXT NOT NULL, dataset TEXT NOT NULL, version TEXT NOT NULL,
  manifest_sha TEXT NOT NULL, counts TEXT NOT NULL,
  PRIMARY KEY(scope,dataset,version)
);
CREATE TABLE IF NOT EXISTS academy_intake_records (
  scope TEXT NOT NULL, dataset TEXT NOT NULL, record_id TEXT NOT NULL,
  revision TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('knowledge','qa','heldout','module','source','support')),
  sha TEXT NOT NULL, payload TEXT NOT NULL, first_version TEXT NOT NULL,
  PRIMARY KEY(scope,dataset,record_id,revision)
);
CREATE TABLE IF NOT EXISTS academy_intake_members (
  scope TEXT NOT NULL,dataset TEXT NOT NULL,version TEXT NOT NULL,
  record_id TEXT NOT NULL,revision TEXT NOT NULL,
  PRIMARY KEY(scope,dataset,version,record_id,revision)
);
CREATE TABLE IF NOT EXISTS academy_intake_review_events (
  event_id INTEGER PRIMARY KEY, scope TEXT NOT NULL,dataset TEXT NOT NULL,
  record_id TEXT NOT NULL,revision TEXT NOT NULL,action TEXT NOT NULL,
  reviewer TEXT NOT NULL,assessment_ref TEXT NOT NULL,sha TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS academy_intake_active (
  scope TEXT NOT NULL,dataset TEXT NOT NULL,record_id TEXT NOT NULL,
  revision TEXT NOT NULL,sha TEXT NOT NULL,
  PRIMARY KEY(scope,dataset,record_id)
);
"""
def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _json(raw: bytes) -> Any:
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError("duplicate JSON member")
            d[k] = v
        return d
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("non-finite JSON")))

def _canonical(obj: Any) -> str:
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)

def _key(value: Any, name: str) -> str:
    if not isinstance(value,str) or not KEY.fullmatch(value):
        raise ValueError("invalid "+name)
    return value

def _hash(value: Any) -> str:
    if not isinstance(value,str) or not SHA.fullmatch(value):
        raise ValueError("invalid sha256")
    return value

def _text(value: Any, name: str, max_bytes: int = 65536) -> str:
    if not isinstance(value,str) or not value.strip() or len(value.encode("utf-8")) > max_bytes:
        raise ValueError("invalid "+name)
    return value

def _local_read(root: Path, rel: str) -> bytes:
    p = PurePosixPath(rel)
    if not isinstance(rel,str) or p.is_absolute() or "\\" in rel or not p.parts or any(x in (".","..") for x in rel.split("/")) or p.as_posix()!=rel:
        raise ValueError("invalid manifest path")
    target = root
    for i, part in enumerate(p.parts):
        target /= part
        mode = target.lstat().st_mode
        if stat.S_ISLNK(mode) or (i < len(p.parts)-1 and not stat.S_ISDIR(mode)):
            raise ValueError("non-regular path")
    if not stat.S_ISREG(mode) or target.stat().st_size > MAX_FILE:
        raise ValueError("invalid file")
    with target.open("rb") as stream:
        raw = stream.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:
        raise ValueError("oversize file")
    return raw

def _records(raw: bytes, lines: bool) -> list[dict]:
    values = [_json(line) for line in raw.splitlines() if line.strip()] if lines else _json(raw)
    if not isinstance(values,list) or not values or len(values)>20000 or any(not isinstance(x,dict) for x in values):
        raise ValueError("invalid records")
    return values

@dataclass(frozen=True)
class Record:
    record_id: str
    revision: str
    kind: str
    payload: str
    digest: str

@dataclass(frozen=True)
class Package:
    version: str
    manifest_sha: str
    counts: dict
    records: tuple[Record,...]
    topics: tuple[str,...]

def read_package(root: Path, expected_manifest_sha: str) -> Package:
    """Verify against a digest from a trusted *independent* release record.
    Input must be a private, immutable operator-controlled snapshot (not a writable
    customer directory). We do not follow symlinks or execute archive contents.
    """
    root=Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("invalid package root")
    root=root.resolve(strict=True)
    raw=_local_read(root,"manifest.json")
    manifest_sha=sha(raw)
    if manifest_sha!=_hash(expected_manifest_sha):
        raise ValueError("manifest digest mismatch")
    manifest=_json(raw)
    if not isinstance(manifest,dict):
        raise ValueError("manifest must be object")
    version=_key(manifest.get("version"),"version")
    checks=manifest.get("sha256")
    counts=manifest.get("counts")
    if not isinstance(checks,dict) or not (1 <= len(checks) <= MAX_FILES) or not isinstance(counts,dict):
        raise ValueError("invalid manifest")
    if "manifest.json" in checks or not set(PATHS.values()) <= set(checks):
        raise ValueError("required input missing")
    actual=set()
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("symlink in package")
        if not p.is_dir():
            actual.add(p.relative_to(root).as_posix())
            if len(actual)>MAX_FILES+1:
                raise ValueError("too many files")
    if actual != set(checks)|{"manifest.json"}:
        raise ValueError("unlisted or missing package file")
    selected={}; total=0
    for rel,expected in checks.items():
        data=_local_read(root,rel)
        total+=len(data)
        if total>MAX_TOTAL or sha(data)!=_hash(expected):
            raise ValueError("package file integrity")
        if rel in PATHS.values() or rel in {x[0] for x in SUPPORT.values()}:
            selected[rel]=data
    records={kind:_records(selected[path],path.endswith(".jsonl")) for kind,path in PATHS.items()}
    for k,rows in records.items():
        if type(counts.get(COUNTS[k])) is not int or counts[COUNTS[k]]!=len(rows):
            raise ValueError("manifest count mismatch")
    modules={_key(x.get("id"),"module id") for x in records["modules"]}
    sources={_key(x.get("id"),"source id") for x in records["sources"]}
    if len(modules)!=len(records["modules"]) or len(sources)!=len(records["sources"]):
        raise ValueError("duplicate module/source")
    for x in records["sources"]:
        _text(x.get("title"),"source title")
        raw_url=_text(x.get("url"),"source url",4096)
        if not raw_url.startswith("https://"):
            raise ValueError("source must be HTTPS reference")
    def refs(x):
        v=x.get("source_ids")
        if not isinstance(v,list) or not v or any(not isinstance(a,str) for a in v) or len(v)!=len(set(v)) or not set(v)<=sources:
            raise ValueError("unresolved sources")
    for x in records["modules"]:
        _text(x.get("title"),"module title"); refs(x)
    for x in records["knowledge"]+records["qa"]:
        if x.get("module_id") not in modules:
            raise ValueError("unresolved module")
        refs(x)
        if x.get("status")!="educational_review_pending":
            raise ValueError("archive cannot self-approve")
    for x in records["knowledge"]:
        _text(x.get("title"),"title"); _text(x.get("text"),"lesson")
        _key(x.get("revision"),"record revision")
        if not isinstance(x.get("kind"),str) or not x["kind"]:
            raise ValueError("missing knowledge kind")
    for x in records["qa"]:
        _text(x.get("question"),"question"); _text(x.get("answer"),"answer")
    qa_questions={x["question"].strip().casefold() for x in records["qa"]}
    for x in records["heldout"]:
        q=_text(x.get("prompt"),"held-out prompt")
        _text(x.get("expected"),"held-out expected"); _text(x.get("forbidden"),"held-out forbidden")
        m=x.get("module_ids")
        if not isinstance(m,list) or not m or any(not isinstance(a,str) for a in m) or not set(m)<=modules:
            raise ValueError("held-out module")
        if q.strip().casefold() in qa_questions:
            raise ValueError("training/evaluation split overlap")
    out=[]; ids=set()
    for name,kind in (("modules","module"),("sources","source"),("knowledge","knowledge"),("qa","qa"),("heldout","heldout")):
        for x in records[name]:
            rid=_key(x.get("id"),"record id")
            if rid in ids:
                raise ValueError("duplicate record id across splits")
            ids.add(rid)
            rev=_key(x.get("revision",version),"revision")
            payload=_canonical(x)
            out.append(Record(rid,rev,kind,payload,sha(payload.encode())))
    for name,(path,count_key,status) in SUPPORT.items():
        if path not in selected:
            if count_key in counts:
                raise ValueError("declared supporting records missing")
            continue
        rows=_records(selected[path],False)
        if type(counts.get(count_key)) is not int or counts[count_key]!=len(rows):
            raise ValueError("support count mismatch")
        records[name]=rows
        for x in rows:
            if x.get("status")!=status:
                raise ValueError("support cannot self-certify")
            refs_to_modules=x.get("module_ids",[x["module_id"]] if "module_id" in x else [])
            if not isinstance(refs_to_modules,list) or any(not isinstance(a,str) for a in refs_to_modules) or not set(refs_to_modules)<=modules:
                raise ValueError("unresolved supporting module")
            rid=_key(name+":"+_key(x.get("id"),"support id"),"support record id")
            if rid in ids:
                raise ValueError("duplicate support record")
            ids.add(rid)
            rev=_key(x.get("revision",x.get("version",version)),"support revision")
            payload=_canonical(x)
            out.append(Record(rid,rev,"support",payload,sha(payload.encode())))
    if {x["module_id"] for x in records["knowledge"]}!=modules:
        raise ValueError("module without knowledge")
    return Package(version,manifest_sha,{k:len(v) for k,v in records.items()},tuple(out),
                   tuple("industrial_mold_engineering_tr:"+x["id"] for x in records["modules"]))

def init(db: sqlite3.Connection):
    # Use an explicit migration step; not called by status/retrieval routes.
    db.executescript(SCHEMA)

def _tx(db):
    # This interface is deliberately synchronous, single operator and transactional.
    if db.in_transaction:
        raise ValueError("existing transaction")
    db.execute("BEGIN IMMEDIATE")

def import_package(db: sqlite3.Connection, scope: str, dataset: str, package: Package) -> dict:
    """The source package remains immutable. Scope comes from the trusted operator."""
    scope=_key(scope,"scope"); dataset=_key(dataset,"dataset")
    _tx(db)
    try:
        prev=db.execute("SELECT manifest_sha FROM academy_intake_packages WHERE scope=? AND dataset=? AND version=?",(scope,dataset,package.version)).fetchone()
        if prev:
            if prev[0]!=package.manifest_sha:
                raise ValueError("version collision")
            db.commit()
            return {"status":"already_staged","counts":package.counts}
        for x in package.records:
            existing=db.execute("SELECT sha,kind FROM academy_intake_records WHERE scope=? AND dataset=? AND record_id=? AND revision=?",(scope,dataset,x.record_id,x.revision)).fetchone()
            if existing and tuple(existing)!=(x.digest,x.kind):
                raise ValueError("record revision collision")
            db.execute("INSERT OR IGNORE INTO academy_intake_records VALUES(?,?,?,?,?,?,?,?)",
                       (scope,dataset,x.record_id,x.revision,x.kind,x.digest,x.payload,package.version))
            db.execute("INSERT INTO academy_intake_members VALUES(?,?,?,?,?)",(scope,dataset,package.version,x.record_id,x.revision))
        db.execute("INSERT INTO academy_intake_packages VALUES(?,?,?,?,?)",
                  (scope,dataset,package.version,package.manifest_sha,_canonical(package.counts)))
        db.commit()
        return {"status":"staged_quarantine","counts":package.counts}
    except BaseException:
        db.rollback()
        raise

def merge_topics(existing: tuple[str,...], package: Package) -> tuple[str,...]:
    """Preserve earlier topics and identifiers; no global curriculum replacement."""
    if any(not isinstance(x,str) or not x for x in existing):
        raise ValueError("invalid existing topics")
    return tuple(dict.fromkeys((*existing,*package.topics)))

def staged_record(db, scope, dataset, record_id, revision, kind):
    """Trusted review access only; held-out is never provided to the teacher."""
    if kind not in ("knowledge","qa","module","source","support"):
        raise ValueError("review role required for held-out")
    row=db.execute("SELECT payload,sha FROM academy_intake_records WHERE scope=? AND dataset=? AND record_id=? AND revision=? AND kind=?",
       (_key(scope,"scope"),_key(dataset,"dataset"),_key(record_id,"record id"),_key(revision,"revision"),kind)).fetchone()
    if row is None:
        return None
    if sha(row[0].encode())!=row[1]:
        raise ValueError("record integrity")
    return _json(row[0].encode())

def _approved_assessment(db, attempt, record_id, digest):
    # Existing Academy ledger uses attempt_id, job_id, manifest, result.
    # A trusted evaluator MUST bind manifest to this content digest and job_id
    # to the full scope/dataset/record/revision identity (not client assertions).
    row=db.execute("SELECT job_id,manifest,result FROM academy_attempts WHERE attempt_id=?", (attempt,)).fetchone()
    if not row or row[0]!=record_id or row[1]!=digest:
        raise ValueError("assessment identity missing")
    x=_json(row[2].encode())
    if not isinstance(x,dict) or x.get("complete") is not True or type(x.get("total")) is not int or x["total"]<=0 or type(x.get("passed")) is not int or x["passed"]!=x["total"] or x.get("score")!=100 or x.get("remaining")!=[]:
        raise ValueError("independent assessment incomplete")

def assessment_identity(scope,dataset,record_id,revision):
    # Digest of an unambiguous scope-bound identity, suitable as legacy job_id.
    return sha(_canonical([scope,dataset,record_id,revision]).encode())

def approve(db, *, scope, dataset, record_id, revision, reviewer, attempt_id, expected_active_revision=None):
    """Not an HTTP API. Only the existing authenticated, trusted owner-review
    integration may call this; caller must ensure reviewer role and ledger writer
    authority. The real authority bridge still requires separate acceptance.
    """
    for n,v in (("scope",scope),("dataset",dataset),("record",record_id),("revision",revision),("reviewer",reviewer),("attempt",attempt_id)):
        _key(v,n)
    if expected_active_revision is not None:
        _key(expected_active_revision,"expected revision")
    _tx(db)
    try:
        r=db.execute("SELECT sha,payload,kind FROM academy_intake_records WHERE scope=? AND dataset=? AND record_id=? AND revision=?",(scope,dataset,record_id,revision)).fetchone()
        if not r or r[2]!="knowledge" or sha(r[1].encode())!=r[0]:
            raise ValueError("knowledge revision missing or altered")
        _approved_assessment(db,attempt_id,assessment_identity(scope,dataset,record_id,revision),r[0])
        active=db.execute("SELECT revision,sha FROM academy_intake_active WHERE scope=? AND dataset=? AND record_id=?",(scope,dataset,record_id)).fetchone()
        if active and tuple(active)==(revision,r[0]):
            db.commit()
            return "already_approved"
        if (active[0] if active else None)!=expected_active_revision:
            raise ValueError("stale active revision")
        db.execute("INSERT INTO academy_intake_review_events(scope,dataset,record_id,revision,action,reviewer,assessment_ref,sha) VALUES(?,?,?,?,?,?,?,?)",
                   (scope,dataset,record_id,revision,"approved_scoped",reviewer,attempt_id,r[0]))
        db.execute("INSERT INTO academy_intake_active VALUES(?,?,?,?,?) ON CONFLICT(scope,dataset,record_id) DO UPDATE SET revision=excluded.revision,sha=excluded.sha",
                   (scope,dataset,record_id,revision,r[0]))
        db.commit()
        return "approved_scoped"
    except BaseException:
        db.rollback()
        raise

def rollback(db, *, scope, dataset, record_id, expected_current_revision, reviewer, previous_revision=None):
    """Revert the active pointer only; approval/revision history is immutable."""
    for n,v in (("scope",scope),("dataset",dataset),("record",record_id),("expected_revision",expected_current_revision),("reviewer",reviewer)):
        _key(v,n)
    if previous_revision is not None:
        _key(previous_revision,"previous_revision")
        if previous_revision==expected_current_revision:
            raise ValueError("rollback to current")
    _tx(db)
    try:
        a=db.execute("SELECT revision,sha FROM academy_intake_active WHERE scope=? AND dataset=? AND record_id=?",(scope,dataset,record_id)).fetchone()
        if not a or a[0]!=expected_current_revision:
            raise ValueError("stale active revision")
        evidence="deactivate"
        if previous_revision:
            r=db.execute("SELECT r.sha,r.payload,e.assessment_ref FROM academy_intake_records r JOIN academy_intake_review_events e ON r.scope=e.scope AND r.dataset=e.dataset AND r.record_id=e.record_id AND r.revision=e.revision AND r.sha=e.sha WHERE r.scope=? AND r.dataset=? AND r.record_id=? AND r.revision=? AND r.kind='knowledge' AND e.action='approved_scoped' ORDER BY e.event_id DESC LIMIT 1",(scope,dataset,record_id,previous_revision)).fetchone()
            if not r or sha(r[1].encode())!=r[0]:
                raise ValueError("rollback target was not approved")
            _approved_assessment(db,r[2],assessment_identity(scope,dataset,record_id,previous_revision),r[0])
            db.execute("UPDATE academy_intake_active SET revision=?,sha=? WHERE scope=? AND dataset=? AND record_id=?",(previous_revision,r[0],scope,dataset,record_id))
            evidence=r[2]
        else:
            db.execute("DELETE FROM academy_intake_active WHERE scope=? AND dataset=? AND record_id=?",(scope,dataset,record_id))
        db.execute("INSERT INTO academy_intake_review_events(scope,dataset,record_id,revision,action,reviewer,assessment_ref,sha) VALUES(?,?,?,?,?,?,?,?)",
                   (scope,dataset,record_id,a[0],"rolled_back",reviewer,evidence,a[1]))
        db.commit()
        return "rolled_back"
    except BaseException:
        db.rollback()
        raise

def retrieve_approved(db, scope, dataset, limit=20):
    """Internal exact tenant scope, no wildcard/global access."""
    _key(scope,"scope"); _key(dataset,"dataset")
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("invalid limit")
    rows=db.execute("SELECT r.payload,r.sha,a.sha FROM academy_intake_active a JOIN academy_intake_records r ON r.scope=a.scope AND r.dataset=a.dataset AND r.record_id=a.record_id AND r.revision=a.revision WHERE a.scope=? AND a.dataset=? AND r.kind='knowledge' ORDER BY r.record_id LIMIT ?",(scope,dataset,limit)).fetchall()
    out=[]
    for payload,digest,active_sha in rows:
        if digest!=active_sha or sha(payload.encode())!=digest:
            raise ValueError("approved record integrity")
        out.append(_json(payload.encode()))
    return out

def runtime_status(db_path: str | None) -> dict:
    """Read-only coarse status for Stell AI capabilities; no private payload/counts."""
    if not db_path:
        return {"status":"not_configured","automatic_training":False}
    try:
        path=Path(db_path)
        if not path.is_file() or path.is_symlink():
            raise ValueError("missing review store")
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=0.5)) as db:
            present=db.execute("SELECT EXISTS(SELECT 1 FROM academy_intake_packages)").fetchone()[0]
        return {"status":"staged_review_only" if present else "empty_review_store","automatic_training":False}
    except (OSError,ValueError,sqlite3.Error):
        return {"status":"unavailable","automatic_training":False}
