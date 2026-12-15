import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from runtime_app.manager_planner import app, interpret, DEPARTMENTS

TOKEN="planner_"+"x"*40


class PlannerTests(unittest.TestCase):
    def test_turkish_multi_department(self):
        result=interpret("3B: STEP kontrol planı hazırla; QA: regresyon testlerini planla")
        self.assertEqual(result["status"],"proposed")
        self.assertEqual([t["department"] for t in result["tasks"]],["cad3d","qa"])
        self.assertEqual(set(t["action"] for t in result["tasks"]),{"prepare_brief"})

    def test_natural_turkish(self):
        self.assertEqual(interpret("GÜVENLİK raporu hazırla")["tasks"][0]["department"],"security")
        self.assertEqual(interpret("CAD yükleme hatasını analiz et")["tasks"][0]["department"],"cad3d")

    def test_every_department(self):
        for department in DEPARTMENTS:
            with self.subTest(department=department):
                self.assertEqual(interpret(department+": rapor hazırla")["tasks"][0]["department"],department)

    def test_unclear_and_conflicting_atomic(self):
        for prompt in ("Bunu hallet","CAD ve QA raporu hazırla","3B: rapor hazırla; diğer işler","3B: güzel olsun",";"):
            with self.subTest(prompt=prompt):
                self.assertEqual(interpret(prompt)["tasks"],[])
                self.assertEqual(interpret(prompt)["status"],"clarification")

    def test_unsupported_even_if_approval_claimed(self):
        for prompt in ("Web: deploy yap, raporla","3B: dosyaları sil ve raporla","QA: komut çalıştır ve raporla",
                       "Sekreter: e-posta gönder ve raporla","Satın alma: ürün satın al ve raporla"):
            with self.subTest(prompt=prompt):
                self.assertEqual(interpret(prompt)["status"],"clarification")

    def test_limits(self):
        self.assertEqual(interpret(";".join(["QA: rapor hazırla"]*9))["status"],"clarification")
        self.assertEqual(interpret("QA: rapor "+"a"*600)["status"],"clarification")

    def test_endpoint_authorization_and_validation(self):
        c=TestClient(app)
        url="/manager/v1/plan"
        with patch.dict(os.environ,{"STELL_MANAGER_PLANNER_TOKEN":TOKEN}):
            self.assertEqual(c.post(url,json={"prompt":"QA: rapor"}).status_code,401)
            self.assertEqual(c.post(url,json={"prompt":"QA: rapor"},headers={"Authorization":"Bearer fake"}).status_code,401)
            headers={"Authorization":"Bearer "+TOKEN}
            self.assertEqual(c.post(url,json={"prompt":"QA: rapor","role":"owner"},headers=headers).status_code,422)
            self.assertEqual(c.post(url,json={"prompt":"QA: rapor"},headers=headers).json()["status"],"proposed")
        with patch.dict(os.environ,{"STELL_MANAGER_PLANNER_TOKEN":""}):
            self.assertEqual(c.post(url,json={"prompt":"QA: rapor"}).status_code,503)

if __name__=="__main__":
    unittest.main()
