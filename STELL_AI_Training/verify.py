from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
m=json.loads((root/'checksums.json').read_text('utf8'))
for p,h in m.items():
    if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h:raise ValueError(p)
print('OK',len(m))
