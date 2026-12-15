import tempfile
import unittest
from pathlib import Path
from runtime_app.academy import connect, tick

class AcademyTests(unittest.TestCase):
    def test_dedup_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "academy.sqlite"
            db = connect(path)
            first = tick(db, 600)
            self.assertEqual(first, tick(db, 699))
            db.close()
            db = connect(path)
            self.assertEqual(first, tick(db, 700))
            self.assertNotEqual(first, tick(db, 1200))
            self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0], 2)
            self.assertEqual(first[2], "awaiting_model")
            db.close()

if __name__ == "__main__":
    unittest.main()
