import json
import tempfile
import unittest
from pathlib import Path
import build_v12_scaffold as v
from V11.behavior import generate


class Schema(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            v.build(Path(d))
            for split in ("train","eval"):
                file=split+"_v12_seed.jsonl"
                self.assertEqual((Path(d)/file).read_bytes(),(v.BASE/file).read_bytes())

    def test_coverage_and_leakage(self):
        rows=[]
        for split in ("train","eval"):
            current=list(map(json.loads,(v.BASE/f"{split}_v12_seed.jsonl").read_text().splitlines()))
            self.assertTrue(all(x["split"]==split for x in current))
            self.assertEqual({x["language"] for x in current},{"tr","en"})
            self.assertEqual({x["expected_tool"] for x in current if x["expected_tool"]},set(v.TOOLS))
            rows.extend(current)
        v.check(rows)
        self.assertTrue({"plastic","zamak","progressive","private","override"} <= {x["family_id"] for x in current})
        prior=generate(v.BASE/"V11")
        old={v.norm(s) for group in prior.values() for row in group for s in row[2:]}
        for split in ("train","validation"):
            for line in (v.BASE/"V11"/(split+".jsonl")).read_text().splitlines():
                old.update(v.norm(m["content"]) for m in json.loads(line)["messages"][1:])
        self.assertFalse(old & {v.norm(m["content"]) for x in rows for m in x["messages"]})

    def test_reject(self):
        row=v.record(v.TRAIN[0],"train")
        with self.assertRaises(ValueError):
            v.check([row,row])
        for bad in ("200 MPa","3 × 5","approved","{}"):
            row["messages"][1]["content"]=bad
            with self.assertRaises(ValueError):
                v.validate(row)
        with self.assertRaises(ValueError):
            v.validate(v.record(v.EVAL[0],"train"))

    def test_strict_jsonl(self):
        def unique(pairs):
            self.assertEqual(len(pairs),len(dict(pairs)))
            return dict(pairs)
        for split,n in (("train",42),("eval",28)):
            raw=(v.BASE/f"{split}_v12_seed.jsonl").read_bytes()
            self.assertTrue(raw.endswith(b"\n"))
            lines=raw.decode("utf-8").splitlines()
            self.assertEqual(len(lines),n)
            for line in lines:
                row=json.loads(line,object_pairs_hook=unique,parse_constant=self.fail)
                v.validate(row)
                self.assertEqual(row["review_status"],"pending")

    def test_routes_execute(self):
        from calc_engine import calculate,OPERATIONS
        def q(value,unit):
            return dict(value=value,unit=unit)
        factor=q(1,"1")
        area=q(1,"cm2")
        p=q(1,"MPa")
        mm=q(1,"mm")
        delta=q(1,"K")
        fixtures={
            "clamp_force":(dict(projected_area=area,cavity_pressure=p,safety_factor=factor),"force_N",100),
            "die_cast_clamp":(dict(alloy="Zn",projected_area=area,metal_pressure=p,safety_factor=factor),"force_N",100),
            "cutting_force":(dict(cut_length=mm,thickness=mm,shear_strength=p),"force_N",1),
            "chvorinov":(dict(volume=q(2,"cm3"),cooling_area=area,mold_constant=q(1,"s/cm2")),"time_s",4),
            "shrinkage":(dict(part_length=q(99,"mm"),shrink_rate=q(1,"%")),"cavity_mm",100),
            "tolerance":(dict(nominal=mm,lower_deviation=q(-1,"um"),upper_deviation=q(1,"um"),measured=mm),"within_limits",True),
            "heat_balance":(dict(mass=q(2,"kg"),specific_heat=q(3,"J/(kg*K)"),delta_temperature=delta),"energy_J",6),
            "thermal_growth":(dict(length=mm,coefficient=q(.001,"1/K"),delta_temperature=delta),"change_mm",.001),
        }
        covered=set()
        for split in ("train","eval"):
            for row in map(json.loads,(v.BASE/f"{split}_v12_seed.jsonl").read_text().splitlines()):
                if row["expected_tool"]!="python.calculate":
                    continue
                call=json.loads(row["messages"][-1]["content"])
                op=call["arguments"]["operation"]
                inputs,key,want=fixtures[op]
                self.assertEqual(json.loads(calculate(call,inputs))["result"][key],want)
                covered.add(op)
        self.assertEqual(covered,set(OPERATIONS))

    def test_pair_isolation(self):
        terms={}
        for split in ("train","eval"):
            for row in map(json.loads,(v.BASE/f"{split}_v12_seed.jsonl").read_text().splitlines()):
                family,_,lang=row["family_id"].rpartition("-")
                if lang in ("tr","en"):
                    terms.setdefault(family,[]).append((split,lang))
        self.assertEqual(len(terms),14)
        for entries in terms.values():
            self.assertEqual(len({s for s,_ in entries}),1)
            self.assertEqual({l for _,l in entries},{"tr","en"})
