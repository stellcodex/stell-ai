import sqlite3
import tempfile
import unittest
from pathlib import Path
from academy_runner.foundation_checkpoint import save, load
from academy_runner.foundation_exam import EXAM_VERSION

class CheckpointTests(unittest.TestCase):
    def test_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"exam.sqlite"
            db = sqlite3.connect(path)
            save(db,"session","model",EXAM_VERSION,{"p1":"A"})
            db.close()
            db = sqlite3.connect(path)
            try:
                self.assertEqual(load(db,"session","model",EXAM_VERSION),{"p1":"A"})
                with self.assertRaises(ValueError):
                    load(db,"session","other",EXAM_VERSION)
                with self.assertRaises(ValueError):
                    save(db,"session","model",EXAM_VERSION,{"p1":"B"})
                save(db,"session","model",EXAM_VERSION,{"p1":"A","p2":"B"})
                self.assertEqual(len(load(db,"session","model",EXAM_VERSION)),2)
            finally:
                db.close()
