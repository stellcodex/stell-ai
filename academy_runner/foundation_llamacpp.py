"""Optional local llama.cpp server adapter; no Ollama or Docker required."""
import json
import urllib.request
from academy_runner.foundation_ollama import NoRedirect

def candidate_adapter(model="local", port=8080):
    if type(port) is not int or not 1<=port<=65535 or not isinstance(model,str) or not model.strip():
        raise ValueError("Invalid local model configuration")
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def candidate(prompt):
        if not isinstance(prompt,str) or len(prompt.encode("utf-8"))>8192:
            raise ValueError("Invalid prompt")
        payload=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],
            "temperature":0,"max_tokens":128,"stream":False,
            "response_format":{"type":"json_object"}}).encode()
        req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",data=payload,
                                   headers={"Content-Type":"application/json"})
        with opener.open(req,timeout=60) as response:
            raw=response.read(65537)
        if len(raw)>65536:
            raise ValueError("Response too large")
        choice=json.loads(raw)["choices"][0]
        answer=choice["message"]["content"]
        if choice.get("finish_reason")!="stop" or not isinstance(answer,str):
            raise ValueError("Incomplete response")
        return answer
    return candidate
