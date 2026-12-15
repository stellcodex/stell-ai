import tempfile
import unittest
from pathlib import Path
from runtime_app.academy import connect, tick
from runtime_app.academy_backup import snapshot, restore

class BackupTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = connect(root/"live.db")
            try:
                tick(db, 600)
                sha = snapshot(root/"live.db", root/"backup.db")
                restore(root/"backup.db", root/"restored.db", sha)
                restored = connect(root/"restored.db")
                try:
                    self.assertEqual(restored.execute("SELECT count(*) FROM jobs").fetchone()[0], 1)
                finally:
                    restored.close()
                with self.assertRaises(FileExistsError):
                    restore(root/"backup.db", root/"live.db", sha)
                with self.assertRaises(ValueError):
                    restore(root/"backup.db", root/"bad.db", "0"*64)
                self.assertFalse((root/"bad.db").exists())
            finally:
                db.close()
