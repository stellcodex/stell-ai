"""Local-only candidate adapter; no certification or knowledge promotion."""
import json
import urllib.request
import urllib.parse

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def candidate_adapter(base_url, model):
    url = urllib.parse.urlsplit(base_url)
    if (url.scheme != "http" or url.hostname not in {"localhost","127.0.0.1","ollama","host.docker.internal"}
        or url.username or url.password or url.query or url.fragment or url.path not in ("","/")):
        raise ValueError("Expected trusted local endpoint")
    if not isinstance(model,str) or not model.strip() or len(model)>200:
        raise ValueError("Model required")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def candidate(prompt):
        if not isinstance(prompt,str) or len(prompt.encode("utf-8"))>8192:
            raise ValueError("Prompt too large")
        payload = json.dumps({"model":model,"prompt":prompt,"stream":False,"format":"json",
            "options":{"num_ctx":2048,"num_predict":128,"temperature":0,"num_thread":2},
            "keep_alive":"30s"}).encode()
        req = urllib.request.Request(base_url.rstrip("/")+"/api/generate",data=payload,
                                     headers={"Content-Type":"application/json"})
        with opener.open(req,timeout=60) as response:
            raw=response.read(65537)
        if len(raw)>65536:
            raise ValueError("Response too large")
        result=json.loads(raw)
        if not isinstance(result,dict) or result.get("done") is not True or not isinstance(result.get("response"),str):
            raise ValueError("Incomplete response")
        return result["response"]
    return candidate
