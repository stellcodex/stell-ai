"""Bounded local model adapter; generated text is never executed here."""
import json
import urllib.request
import urllib.parse

def generate(topic, base_url, model):
    url = urllib.parse.urlsplit(base_url)
    if url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "ollama", "host.docker.internal"} or url.username or url.password or url.query or url.fragment or url.path not in {"", "/"}:
        raise ValueError("Expected a trusted local Ollama endpoint")
    if not model or not topic:
        raise ValueError("Model and topic required")
    payload = json.dumps({"model": model, "stream": False,
        "prompt": "Produce one educational coding exercise with solution and edge cases for " + topic + ". Do not claim tests were run.",
        "options": {"num_predict": 1024, "num_ctx": 2048, "temperature": 0.2}}).encode()
    request = urllib.request.Request(base_url.rstrip("/") + "/api/generate", data=payload, headers={"Content-Type": "application/json"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(request, timeout=120) as response:
        raw = response.read(262145)
    if len(raw) > 262144:
        raise ValueError("Response too large")
    result = json.loads(raw)
    if result.get("done") is not True or not isinstance(result.get("response"), str) or not result["response"].strip():
        raise ValueError("Incomplete model response")
    return {"status": "awaiting_validation", "model": model, "candidate": result["response"]}
