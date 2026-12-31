from pathlib import Path
from datetime import date
import json
root=Path(__file__).resolve().parent
def retrieve(query,as_of=None,limit=4):
    day=date.fromisoformat(as_of) if as_of else date.today()
    def tr(s): return s.replace('İ','i').replace('I','ı').lower()
    hits=[]
    for p in [root/'stell_v5_rag_memory.jsonl',*sorted((root/'curriculum').rglob('*.jsonl'))]:
        if p.name=='template.jsonl': continue
        for line in p.read_text('utf8').splitlines():
            r=json.loads(line)
            if not r.get('id'): continue
            if r.get('t_valid') and date.fromisoformat(r['t_valid'])>day:continue
            if r.get('t_invalid') and date.fromisoformat(r['t_invalid'])<=day:continue
            score=sum(len(k) for k in r.get('keys',[r.get('concept',''),r.get('domain','')]) if k and tr(k) in tr(query))
            if score:hits.append((score,r))
    return [r for _,r in sorted(hits,key=lambda x:-x[0])[:limit]]
