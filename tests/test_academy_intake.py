import ast
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
from runtime_app.lib import academy_intake as a
from runtime_app.academy_ledger import initialize as init_ledger, record_verified
from runtime_app.academy_assessment import Outcome
from runtime_app.academy_foundation import foundation_ready, REQUIRED, VERSION

def write_fixture(root, *, version="1.0", record_revision="1.0", text="a fictional lesson", change=None):
    root.mkdir(parents=True,exist_ok=True)
    docs={
        "modules":[{"id":"T01","title":"Synthetic topic","source_ids":["S01"]}],
        "sources":[{"id":"S01","title":"Synthetic source","url":"https://example.invalid/reference"}],
        "knowledge":[{"id":"K01","module_id":"T01","title":"Synthetic title","text":text,"kind":"principles","status":"educational_review_pending","source_ids":["S01"],"revision":record_revision}],
        "qa":[{"id":"Q01","module_id":"T01","question":"Synthetic question","answer":"Synthetic answer","source_ids":["S01"],"status":"educational_review_pending"}],
        "heldout":[{"id":"E01","prompt":"Independent test","expected":"Expected","forbidden":"Forbidden","module_ids":["T01"]}]
    }
    if change:
        change(docs)
    sums={}
    for k,rel in a.PATHS.items():
        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True)
        rows=docs[k]
        raw=("\n".join(json.dumps(x) for x in rows)+"\n" if rel.endswith(".jsonl") else json.dumps(rows)).encode()
        p.write_bytes(raw);sums[rel]=a.sha(raw)
    manifest={"version":version,"counts":{a.COUNTS[k]:len(rows) for k,rows in docs.items()},"sha256":sums}
    raw=json.dumps(manifest).encode();(root/"manifest.json").write_bytes(raw);return a.sha(raw)

class Intake(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"p"
        self.pin=write_fixture(self.root)
        self.p=a.read_package(self.root,self.pin)
        self.db=sqlite3.connect(":memory:");self.addCleanup(self.db.close)
        a.init(self.db);init_ledger(self.db)
    def stage(self,scope="owner",p=None):
        return a.import_package(self.db,scope,"d",p or self.p)
    def receipt(self,scope="owner",rev="1.0",attempt="a1",outcome="passed"):
        d=self.db.execute("SELECT sha FROM academy_intake_records WHERE scope=? AND dataset='d' AND record_id='K01' AND revision=?",(scope,rev)).fetchone()[0]
        record_verified(self.db,attempt,a.assessment_identity(scope,"d","K01",rev),d,["t"],[Outcome("t",outcome)])
    def approve(self,scope="owner",rev="1.0",attempt="a1",expected=None):
        return a.approve(self.db,scope=scope,dataset="d",record_id="K01",revision=rev,reviewer="reviewer",attempt_id=attempt,expected_active_revision=expected)
    def read(self,scope="owner"):
        return a.retrieve_approved(self.db,scope,"d")
    def changed(self,root,**kw):
        pin=write_fixture(root,**kw);return a.read_package(root,pin)
    def test_01_verified_package_and_topics(self):
        self.assertEqual(len(self.p.records),5)
        self.assertEqual(a.merge_topics(("old","old"),self.p),("old","industrial_mold_engineering_tr:T01"))
        self.assertEqual(a.merge_topics(a.merge_topics(("old",),self.p),self.p),("old","industrial_mold_engineering_tr:T01"))
    def test_supporting_rows_are_never_active(self):
        path,count_key,status=a.SUPPORT["rules"]
        target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True)
        raw=json.dumps([{"id":"R01","status":status,"module_ids":["T01"]}]).encode()
        target.write_bytes(raw)
        manifest=self.root/"manifest.json";m=json.loads(manifest.read_text())
        m["sha256"][path]=a.sha(raw);m["counts"][count_key]=1
        pin=json.dumps(m).encode();manifest.write_bytes(pin)
        package=a.read_package(self.root,a.sha(pin));self.stage(p=package)
        self.assertEqual(package.counts["rules"],1)
        self.assertEqual(a.staged_record(self.db,"owner","d","rules:R01","1.0","support")["status"],status)
        with self.assertRaises(ValueError):
            a.approve(self.db,scope="owner",dataset="d",record_id="rules:R01",revision="1.0",reviewer="r",attempt_id="a")
        self.assertEqual(self.read(),[])
    def test_02_manifest_pin(self):
        with self.assertRaises(ValueError):a.read_package(self.root,"0"*64)
    def test_03_changed_file(self):
        (self.root/a.PATHS["knowledge"]).write_text("bad")
        with self.assertRaises(ValueError):a.read_package(self.root,self.pin)
    def test_04_extra_file(self):
        (self.root/"extra.txt").write_text("extra")
        with self.assertRaises(ValueError):a.read_package(self.root,self.pin)
    def test_05_missing_file(self):
        (self.root/a.PATHS["knowledge"]).unlink()
        with self.assertRaises(ValueError):a.read_package(self.root,self.pin)
    def test_06_symlink(self):
        path=self.root/a.PATHS["knowledge"];real=path.with_name("outside")
        path.rename(real);path.symlink_to(real)
        with self.assertRaises(ValueError):a.read_package(self.root,self.pin)
    def test_07_manifest_traversal(self):
        path=self.root/"manifest.json";m=json.loads(path.read_text());m["sha256"]["../escape"]="0"*64
        data=json.dumps(m).encode();path.write_bytes(data)
        with self.assertRaises(ValueError):a.read_package(self.root,a.sha(data))
    def test_08_missing_source(self):
        with self.assertRaises(ValueError):
            self.changed(Path(self.tmp.name)/"second",change=lambda d:d["knowledge"][0].update(source_ids=["absent"]))
    def test_09_self_approval_refused(self):
        with self.assertRaises(ValueError):
            self.changed(Path(self.tmp.name)/"second",change=lambda d:d["knowledge"][0].update(status="approved_scoped"))
    def test_10_duplicate_id(self):
        with self.assertRaises(ValueError):
            self.changed(Path(self.tmp.name)/"second",change=lambda d:d["qa"][0].update(id="K01"))
    def test_11_split_overlap(self):
        with self.assertRaises(ValueError):
            self.changed(Path(self.tmp.name)/"second",change=lambda d:d["heldout"][0].update(prompt=d["qa"][0]["question"]))
    def test_12_wrong_count(self):
        path=self.root/"manifest.json";m=json.loads(path.read_text());m["counts"]["knowledge_records"]=2
        data=json.dumps(m).encode();path.write_bytes(data)
        with self.assertRaises(ValueError):a.read_package(self.root,a.sha(data))
    def test_13_quarantine_idempotent_and_legacy_preserved(self):
        self.db.execute("CREATE TABLE jobs(slot INTEGER PRIMARY KEY,topic TEXT,status TEXT,evidence TEXT)")
        self.db.execute("INSERT INTO jobs VALUES(1,'old','awaiting_model',NULL)");self.db.commit()
        self.assertEqual(self.stage()["status"],"staged_quarantine")
        self.assertEqual(self.stage()["status"],"already_staged")
        self.assertEqual(self.db.execute("SELECT count(*) FROM academy_intake_records").fetchone()[0],5)
        self.assertEqual(self.read(),[])
        self.assertEqual(self.db.execute("SELECT topic FROM jobs").fetchone()[0],"old")
    def test_14_version_collision(self):
        self.stage();q=self.changed(Path(self.tmp.name)/"second",text="different")
        with self.assertRaises(ValueError):self.stage(p=q)
        self.assertEqual(self.db.execute("SELECT count(*) FROM academy_intake_packages").fetchone()[0],1)
    def test_15_revision_collision_atomic(self):
        self.stage();q=self.changed(Path(self.tmp.name)/"second",version="2.0",text="different")
        with self.assertRaises(ValueError):self.stage(p=q)
        self.assertEqual(self.db.execute("SELECT count(*) FROM academy_intake_records").fetchone()[0],5)
    def test_16_no_assessment_no_approval(self):
        self.stage()
        with self.assertRaises(ValueError):self.approve()
        self.assertEqual(self.read(),[])
    def test_17_failed_assessment_no_approval(self):
        self.stage();self.receipt(outcome="failed")
        with self.assertRaises(ValueError):self.approve()
        self.assertEqual(self.read(),[])
    def test_18_approved_scope_and_receipt_binding(self):
        self.stage();self.stage("other");self.receipt()
        self.assertEqual(self.approve(),"approved_scoped")
        self.assertEqual(self.approve(),"already_approved")
        self.assertEqual(len(self.read()),1);self.assertEqual(self.read("other"),[])
        with self.assertRaises(ValueError):self.approve("other")
    def test_19_heldout_never_teaching(self):
        self.stage()
        with self.assertRaises(ValueError):a.staged_record(self.db,"owner","d","E01","1.0","heldout")
        self.assertIsNone(a.staged_record(self.db,"owner","d","E01","1.0","qa"))
        self.assertEqual(a.staged_record(self.db,"owner","d","Q01","1.0","qa")["id"],"Q01")
    def test_20_revision_compare_and_swap_and_rollback(self):
        self.stage();self.receipt();self.approve()
        q=self.changed(Path(self.tmp.name)/"second",version="2.0",record_revision="2.0",text="new lesson")
        self.stage(p=q);self.receipt(rev="2.0",attempt="a2")
        with self.assertRaises(ValueError):self.approve(rev="2.0",attempt="a2")
        self.approve(rev="2.0",attempt="a2",expected="1.0")
        self.assertEqual(self.read()[0]["text"],"new lesson")
        with self.assertRaises(ValueError):a.rollback(self.db,scope="owner",dataset="d",record_id="K01",expected_current_revision="wrong",reviewer="r")
        a.rollback(self.db,scope="owner",dataset="d",record_id="K01",expected_current_revision="2.0",reviewer="r",previous_revision="1.0")
        self.assertEqual(self.read()[0]["text"],"a fictional lesson")
        a.rollback(self.db,scope="owner",dataset="d",record_id="K01",expected_current_revision="1.0",reviewer="r")
        self.assertEqual(self.read(),[])
        self.assertEqual(self.db.execute("SELECT count(*) FROM academy_intake_review_events").fetchone()[0],4)
    def test_21_tampered_approved_record_blocked(self):
        self.stage();self.receipt();self.approve()
        self.db.execute("UPDATE academy_intake_records SET payload='{}' WHERE record_id='K01'");self.db.commit()
        with self.assertRaises(ValueError):self.read()
    def test_22_runtime_status_read_only(self):
        path=Path(self.tmp.name)/"state.db"
        self.assertEqual(a.runtime_status(str(path))["status"],"unavailable")
        self.assertFalse(path.exists())
        db=sqlite3.connect(path);a.init(db)
        self.assertEqual(a.runtime_status(str(path))["status"],"empty_review_store")
        a.import_package(db,"owner","d",self.p);db.close()
        original=path.read_bytes();result=a.runtime_status(str(path))
        self.assertEqual(result,{"status":"staged_review_only","automatic_training":False});self.assertEqual(path.read_bytes(),original)
    def test_23_foundation_requires_full_independent_assessment(self):
        self.assertFalse(foundation_ready(VERSION,[]))
        self.assertFalse(foundation_ready("wrong",[Outcome(x,"passed") for x in REQUIRED]))
        self.assertTrue(foundation_ready(VERSION,[Outcome(x,"passed") for x in REQUIRED])) # synthetic fixture only
    def test_24_capabilities_backward_compatible_and_opt_in(self):
        # Execute actual function body without importing unavailable production DB config.
        tree=ast.parse((Path(__file__).resolve().parents[1]/"runtime_app/main.py").read_text())
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="capabilities")
        fn.decorator_list=[]
        cfg={}
        g={"os":SimpleNamespace(environ=cfg),"academy_runtime_status":a.runtime_status,"_now":lambda:datetime.now(timezone.utc)}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),"<capabilities>","exec"),g)
        self.assertNotIn("academy",g["capabilities"]())
        cfg["STELL_ACADEMY_REVIEW_DB"]=str(Path(self.tmp.name)/"not-created")
        result=g["capabilities"]()
        self.assertEqual(result["academy"],{"status":"unavailable","automatic_training":False})
        self.assertEqual(result["mode"],"ACTIVE")

if __name__=="__main__":
    unittest.main()
