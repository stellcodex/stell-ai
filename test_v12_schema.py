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
