import tempfile
import unittest
from pathlib import Path
from runtime_app.academy import connect, tick
from runtime_app.academy_archive import stage, pending

class ArchiveTests(unittest.TestCase):
    def test_staging_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = connect(root / "live.db")
            try:
                tick(db, 600)
                manifest = stage(root / "live.db", root / "archive")
                self.assertEqual(list(pending(root / "archive")), [manifest])
                (root / "archive" / manifest["file"]).write_bytes(b"corrupt")
                self.assertEqual(list(pending(root / "archive")), [])
            finally:
                db.close()
