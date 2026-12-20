"""Structural fixtures only, never certified material values."""
import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator

SCHEMA=json.loads((Path(__file__).parent/"schemas/materials_and_steels.json").read_text())
validator=Draft202012Validator(SCHEMA)
source=dict(document_id="fixture",publisher="test",revision="test",locator="table")
def temp(prop,method,**extra):
    return dict(property=prop,method=method,value=1,unit="degC",conditions="test",**extra)

poly=dict(kind="plastic",source=source,grade="fixture",polymer="test",data_system="CAMPUS",
          morphology="semi_crystalline",Tg=temp("Tg","ISO 11357-2"),Tm=temp("Tm","ISO 11357-3"),
          Vicat=temp("Vicat","ISO 306",variant="B50"),molding_shrinkage=None)


class MaterialSchema(unittest.TestCase):
    def test_meta(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_morphology(self):
        validator.validate(poly)
        validator.validate(dict(poly,morphology="amorphous",Tm=None,data_system="ISO 10350-1"))
        for bad in [dict(poly,morphology="amorphous"),dict(poly,morphology="unknown"),
                    {k:v for k,v in poly.items() if k!="morphology"}]:
            self.assertFalse(validator.is_valid(bad))

    def test_thermal(self):
        for a in ("Tg","Tm","Vicat"):
            for b in ("Tg","Tm","Vicat"):
                if a!=b:
                    self.assertFalse(validator.is_valid(dict(poly,**{a:poly[b]})))
            for bad in ({"method":"other"},{"unit":"K"},{"value":-300},{"conditions":""}):
                self.assertFalse(validator.is_valid(dict(poly,**{a:dict(poly[a],**bad)})))

    def test_directional_shrinkage(self):
        s=dict(method="ISO 294-4",unit="%",parallel=1,normal=2,conditions="test")
        validator.validate(dict(poly,molding_shrinkage=s))
        self.assertFalse(validator.is_valid(dict(poly,molding_shrinkage=dict(s,normal=100))))

    def test_steels(self):
        for system,grades in [("EN",["1.2344","1.2083","1.2312","1.2379"]),("AISI",["H13","P20","D2"])]:
            for grade in grades:
                item=dict(kind="steel",source=source,grade=grade,designation_system=system,
                          supplier="test",condition="fixture",hardness=None)
                validator.validate(item)
                self.assertFalse(validator.is_valid(dict(item,designation_system="EN" if system=="AISI" else "AISI")))
                self.assertFalse(validator.is_valid(dict(item,hardness={"value":1,"unit":"HB","method":"ISO 6508-1"})))

    def test_elements(self):
        for maker in ("HASCO","DME","MISUMI"):
            item=dict(kind="standard_element",source=source,manufacturer=maker,part_number="test",
                      series="test",dimensions={"diameter":{"value":1,"unit":"mm"}})
            validator.validate(item)
            for invalid in [dict(item,manufacturer="other"),dict(item,dimensions={}),dict(item,part_number=" ")]:
                self.assertFalse(validator.is_valid(invalid))

    def test_traceability(self):
        for item in [dict(poly,source={}),dict(poly,source=dict(source,revision=" ")),dict(poly,extra=1)]:
            self.assertFalse(validator.is_valid(item))
