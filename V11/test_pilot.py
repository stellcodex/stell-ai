"""Offline smoke test. Two local Qwen tokenizer folders are required."""
import sys,json,hashlib,base64,gzip,tempfile
from pathlib import Path
from behavior import generate
from transformers import Qwen2TokenizerFast,TrainerCallback
nb=json.loads(Path('T4.ipynb').read_text())
code=''.join(nb['cells'][2]['source'][1:])
compile(code,'pilot','exec')
for j in (1,3):compile(''.join(nb['cells'][j]['source']),'cell','exec')
exec(code[code.index('import shutil'):code.index('digest=hashlib')].split('raw=gzip')[0])
for folder in sys.argv[1:]:
    limit=384
    tok=Qwen2TokenizerFast.from_pretrained(folder)
    exec(code[code.index('raw=gzip'):code.index('digest=hashlib')])
    assert data==generate(Path('.'))
    for split in data.values():
        for i,s,q,a in split:
            if a.startswith('{'): assert json.loads(a)['name'] in ['rag.search','python.calculate','cad.inspect']
    shutil.rmtree(work)
assert len(sys.argv)==3
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    src=root/'src'
    src.mkdir()
    for f in ['adapter_model.safetensors','adapter_config.json','optimizer.pt','scheduler.pt','rng_state.pth','scaler.pt']:
        (src/f).write_bytes(b'test')
    for step in [4,8]:
        (src/'trainer_state.json').write_text(json.dumps(dict(global_step=step)))
        p=publish(src,root,step)
    (p/'optimizer.pt').write_bytes(b'corrupt')
    (root/'checkpoint-12-missing').mkdir()
    assert Path(restore(root,root)).name=='checkpoint-4'
print('OK')
