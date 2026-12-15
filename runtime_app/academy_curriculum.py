"""Load versioned engineering topics without silently dropping legacy subjects."""
import json
from pathlib import Path

def load_topics(path, legacy):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("version") != 1:
        raise ValueError("Unsupported curriculum version")
    domains = data["domains"]
    if not isinstance(domains, dict) or not domains:
        raise ValueError("Missing domains")
    topics = list(legacy)
    for domain, entries in domains.items():
        if not isinstance(entries, list) or not entries:
            raise ValueError("Invalid domain")
        for entry in entries:
            if not isinstance(entry, str) or not entry.strip():
                raise ValueError("Invalid topic")
            topics.append(domain + ":" + entry)
    return tuple(dict.fromkeys(topics))
