import hashlib
import unittest
from email.message import Message
from unittest.mock import MagicMock
from runtime_app.academy_research import fetch_source, SOURCES, MAX_BYTES

class ResearchTests(unittest.TestCase):
    def test_unknown_source(self):
        with self.assertRaises(KeyError):
            fetch_source("https://example.com")

    def test_metadata_and_limits(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = SOURCES["python"]
        response.headers = Message()
        response.headers["Content-Type"] = "text/html"
        response.read.return_value = b"example"
        result = fetch_source("python", opener)
        self.assertEqual(result["sha256"], hashlib.sha256(b"example").hexdigest())
        self.assertEqual(result["status"], "awaiting_review")
        response.read.return_value = b"x" * (MAX_BYTES + 1)
        with self.assertRaises(ValueError):
            fetch_source("python", opener)
        response.geturl.return_value = "https://example.com/"
        with self.assertRaises(ValueError):
            fetch_source("python", opener)
