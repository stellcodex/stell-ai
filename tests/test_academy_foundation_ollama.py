import json
import unittest
from unittest.mock import MagicMock, patch
from academy_runner.foundation_ollama import candidate_adapter

class OllamaExamTests(unittest.TestCase):
    def test_reject_remote(self):
        for url in ("https://example.com","http://localhost@evil.example","http://localhost/path","http://localhost?x=1"):
            with self.assertRaises(ValueError):
                candidate_adapter(url,"model")
    @patch("academy_runner.foundation_ollama.urllib.request.build_opener")
    def test_request(self, build):
        opener = build.return_value
        response = opener.open.return_value.__enter__.return_value
        response.read.return_value = json.dumps({"done":True,"response":"{}"}).encode()
        candidate = candidate_adapter("http://localhost:11434","model")
        self.assertEqual(candidate("test"),"{}")
        request = opener.open.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["options"]["num_thread"],2)
        self.assertEqual(payload["options"]["num_predict"],128)
        self.assertEqual(opener.open.call_args.kwargs["timeout"],60)
        response.read.return_value = b"x"*65537
        with self.assertRaises(ValueError):
            candidate("test")
        response.read.return_value = b'{"done":false,"response":"{}"}'
        with self.assertRaises(ValueError):
            candidate("test")
        with self.assertRaises(ValueError):
            candidate("x"*8193)
