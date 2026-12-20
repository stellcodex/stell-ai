from transformers import Qwen2TokenizerFast
import json,sys,hashlib,difflib,re
from pathlib import Path
s=json.load(open('summary.json'))
g=[]
for split in ['train','validation']:
    raw=Path(split+'.jsonl').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==s['sha256'][split]
    g.append([json.loads(l) for l in raw.splitlines()])
def sim(a,b):
    a,b=[set(re.findall(r'\w+',x.casefold())) for x in (a,b)]
    return len(a&b)/len(a|b)
for j in (1,2):
    print(max((sim(x['messages'][j]['content'],y['messages'][j]['content']),x['id'],y['id']) for x in g[0] for y in g[1]))
results={}
for size in ['1.5','7']:
    model='Qwen/Qwen2.5-'+size+'B-Instruct'
    tok=Qwen2TokenizerFast.from_pretrained(sys.argv[1]+'/'+size if len(sys.argv)>1 else model)
    lens=[]
    for x in g[0]+g[1]:
        m=x['messages']
        p=tok.apply_chat_template(m[:-1],tokenize=True,add_generation_prompt=True)
        ids=tok.apply_chat_template(m,tokenize=True)
        assert ids[:len(p)]==p and tok.eos_token_id in ids[len(p):] and len(ids)<=512
        lens.append(len(ids))
    results[model]=dict(rows=len(lens),max_tokens=max(lens),min_tokens=min(lens),eos=tok.eos_token_id,pad=tok.pad_token_id)
print(results)
Path('token_check.json').write_text(json.dumps(results,indent=2))
