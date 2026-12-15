import unittest
from runtime_app.academy_model import generate

class ModelTests(unittest.TestCase):
    def test_reject_external_endpoint(self):
        for url in ("https://example.com", "http://localhost@example.com", "http://localhost/path"):
            with self.assertRaises(ValueError):
                generate("python", url, "test")

    def test_requires_model(self):
        with self.assertRaises(ValueError):
            generate("python", "http://localhost:11434", "")
