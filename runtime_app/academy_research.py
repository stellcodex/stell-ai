"""Bounded official-source retrieval. Retrieved content is untrusted evidence."""
import hashlib
import urllib.request
from datetime import datetime, timezone

SOURCES = {
    "python": "https://docs.python.org/3/whatsnew/index.html",
    "llvm": "https://llvm.org/docs/ReleaseNotes.html",
    "mathematics": "https://dlmf.nist.gov/",
    "rust": "https://doc.rust-lang.org/reference/",
    "cad": "https://help.solidworks.com/",
    "science": "https://ocw.mit.edu/",
    "materials": "https://www.nist.gov/materials-science",
}
MAX_BYTES = 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def fetch_source(source_id, opener=None):
    url = SOURCES[source_id]
    opener = opener or urllib.request.build_opener(
        urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(url, headers={
        "User-Agent": "StellAcademyResearch/1.0",
        "Accept": "text/html,text/plain",
        "Accept-Encoding": "identity"})
    with opener.open(request, timeout=20) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected source URL")
        if response.headers.get_content_type() not in ("text/html", "text/plain"):
            raise ValueError("Unsupported content type")
        raw = response.read(MAX_BYTES + 1)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError("Invalid content size")
    return {"source_id": source_id, "url": url,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size": len(raw), "status": "awaiting_review",
            "license_status": "unverified",
            "version_status": "unverified"}
