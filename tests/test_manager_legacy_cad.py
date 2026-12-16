"""Run against the repo's real unchanged main.py; standalone ZIP has no legacy app."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

MAIN=Path(__file__).resolve().parents[1]/"runtime_app"/"main.py"
FID="11111111-2222-4333-8444-555555555555"


@unittest.skipUnless(MAIN.exists(),"Existing Stell AI main.py not included in standalone package")
class LegacyCADTests(unittest.TestCase):
    def setUp(self):
        def module(name,**exports):
            m=types.ModuleType(name);m.__dict__.update(exports);return m
        meta={"geometry_meta_json":{"units":"mm","holes":[{"diameter":10}],"bbox":{"x":40,"y":30,"z":10}},
              "assembly_tree":[{"name":"part"}],"dfm_findings":{"status_gate":"NEEDS_APPROVAL","findings":[]}}
        context={"file_id":FID,"kind":"3d","status":"ready","gltf_key":"sample.glb","meta":meta}
        stubs={
            "sqlalchemy":module("sqlalchemy",text=lambda x:x),
            "runtime_app.lib.backend_client":module("runtime_app.lib.backend_client",
                    get_file_context=lambda *a,**kw:context,get_rule_config=lambda **kw:{"rule_version":"v1"}),
            "runtime_app.lib.db":module("runtime_app.lib.db",db_session=lambda:None),
            "runtime_app.lib.ids":module("runtime_app.lib.ids",normalize_scx_id=lambda x:"scx_"+x),
            "runtime_app.lib.mfg_classifier":module("runtime_app.lib.mfg_classifier",classify_manufacturing_process=lambda x:None),
            "runtime_app.lib.web_knowledge":module("runtime_app.lib.web_knowledge",search_technical_references=lambda *a,**kw:[]),
        }
        spec=importlib.util.spec_from_file_location("legacy_stell_ai_main", MAIN)
        self.main=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,stubs):
            spec.loader.exec_module(self.main)
        self.client=TestClient(self.main.app)

    def test_legacy_plan_approval_and_geometry_contract(self):
        r=self.client.post("/plan",json={"prompt":"CAD test","file_id":FID})
        self.assertEqual(r.status_code,200)
        data=r.json()
        self.assertEqual(data["analysis"]["geometry"]["hole_count"],1)
        self.assertEqual(data["analysis"]["geometry"]["units"],"mm")
        self.assertEqual(data["analysis"]["assembly"]["node_count"],1)
        self.assertTrue(any("Hold for approval" in step for step in data["plan"]))

    def test_legacy_routes_and_input_validation(self):
        paths={route.path for route in self.main.app.routes}
        self.assertTrue({"/health","/plan","/analyze","/decide","/memory/write","/memory/search","/capabilities"}<=paths)
        self.assertEqual(self.client.post("/analyze",json={"file_id":"../../secret"}).status_code,422)
        self.assertEqual(self.client.post("/analyze",json={"file_id":FID}).json()["geometry"]["hole_count"],1)
        self.assertNotIn("/manager/v1/plan",paths)

if __name__=="__main__":
    unittest.main()
