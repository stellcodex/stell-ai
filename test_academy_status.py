"""Only isolated synthetic fixtures. No test telemetry is persisted in the project."""
import ast
import hashlib
import json
import os
import shutil
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
import academy_status as a

NB=json.loads((a.ROOT/"T4.ipynb").read_text())
def extract(cell,names,skip=0):
    tree=ast.parse("".join(NB["cells"][cell]["source"][skip:]))
    tree.body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    scope=dict(globals(),time=Mock())
    exec(compile(tree,"notebook","exec"),scope)
    return scope


class Status(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.remote=self.root/"runs"/"fixture"
        self.remote.mkdir(parents=True)

    def test_api(self):
        app=FastAPI()
        app.include_router(a.make_router(self.root))
        response=TestClient(app).get("/academy/status")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json(),a.status(self.root))
        self.assertIn(a.NO_LOG,a.chat_template(self.root))
        self.assertTrue(a.dataset(self.root)["eksikler"])

    def test_real_data(self):
        self.assertEqual(a.dataset(a.ROOT)["temiz"],196)
        self.assertEqual(a.dataset(a.ROOT)["eksikler"],[])

    def test_retry(self):
        mount=extract(1,["mount_drive"])["mount_drive"]
        (self.root/"MyDrive").mkdir()
        drive=Mock()
        drive.mount.side_effect=[OSError(),RuntimeError(),None]
        mount(drive,self.root)
        self.assertEqual(drive.mount.call_count,3)
        drive.mount.side_effect=OSError()
        with self.assertRaises(OSError):
            mount(drive,self.root)
        self.assertEqual(drive.mount.call_count,6)

    def fixture(self,phase="completed"):
        src=self.root/"test"
        src.mkdir()
        (src/"adapter_model.safetensors").write_bytes(b"test fixture")
        state=Mock()
        state.save_to_json.side_effect=lambda path:Path(path).write_text(json.dumps(
            dict(global_step=4,max_steps=4,log_history=[dict(step=3,loss=1.0)])))
        info=dict(phase=phase,device="cuda",gpu="test fixture",model=a.MODELS[0],
                  step=4,timestamp=time.time()-2,run_id="test")
        ev=dict(eval_loss=1.0,ragas=dict(faithfulness=0.5),promptfoo=dict(pass_rate=0.5))
        export=extract(2,["hashes","export_results"],1)["export_results"]
        return export(src,self.remote,state,dict(step=4,model=a.MODELS[0],eval_loss=1.0),ev,info)

    def test_export_and_integrity(self):
        p=self.fixture()
        data,run,metrics=a.status(self.root).values()
        self.assertEqual(run["durum"],"tamamlandı")
        self.assertEqual(metrics["ragas"]["faithfulness"],0.5)
        self.assertEqual(metrics["promptfoo"]["pass_rate"],0.5)
        (p/"metrics.json").write_text("{}")
        self.assertIn(a.NO_LOG,a.chat_template(self.root))

    def test_signal(self):
        p=self.fixture("checkpoint")
        self.assertIn("bilinmiyor",a.evidence(p)["durum"])
        (self.remote/"heartbeat.json").write_text(json.dumps(dict(run_id="test",timestamp=time.time(),phase="running")))
        self.assertIn("çalışıyor",a.evidence(p)["durum"])
        self.assertEqual(a.evidence(p)["kayıp_adımı"],3)

    def test_no_cpu_claim(self):
        p=self.fixture()
        info=a.read(p/"run.json")
        info["device"]="cpu"
        (p/"run.json").write_text(json.dumps(info))
        marker=a.read(p/"READY.json")
        marker["run.json"]=a.sha(p/"run.json")
        (p/"READY.json").write_text(json.dumps(marker))
        self.assertIsNone(a.evidence(p))

    def test_eval_only(self):
        (self.root/"eval.json").write_text('{"ragas":{"faithfulness":0.0},"promptfoo":{"pass_rate":4}}')
        _,run,m=a.status(self.root).values()
        self.assertEqual(m["ragas"]["faithfulness"],0)
        self.assertEqual(m["promptfoo"],"ölçüm yok")
        self.assertEqual(run["kanıt"],a.NO_LOG)
