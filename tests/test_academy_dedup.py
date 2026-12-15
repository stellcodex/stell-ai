import sqlite3
import unittest
from runtime_app.academy_dedup import register, fingerprint

class DedupTests(unittest.TestCase):
    def test_duplicate(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.assertTrue(register(db, "abc\r\ndef"))
        self.assertFalse(register(db, "abc\ndef"))
        self.assertTrue(register(db, "abc\n def"))
        with self.assertRaises(ValueError):
            fingerprint(" ")
        with self.assertRaises(ValueError):
            fingerprint("x"*65537)
