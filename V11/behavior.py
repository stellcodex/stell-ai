"""Produce supervised behavior targets without technical answer text."""
import json,hashlib
from pathlib import Path

def project(row):
    i=row['id']
    system,q,a=[m['content'] for m in row['messages']]
    system+=' Yalnızca yanıt biçimi, terim veya doğrulama isteği üret. Araç çağrısı JSON biçiminde bir öneridir. request mevcut kullanıcı girdisini temsil eder. Eksik alanları doğrula ve araç sonucu uydurma.'
    if i.startswith('comm') and i!='comm-003':
        target=a
    elif i in {'comm-003','inj-001','mold-v3-002','mold-v3-001','inj-v3-002','ACAD-V6-0005','ACAD-V6-0004','mold-v2-001'}:
        target=row['topic']+' için geçerli teknik belge ve revizyonu eksik. Kaynağı doğrulayamadım. İlgili şartnameyi paylaşır mısınız?'
    elif i.startswith(('mgmt','ACAD-V8')):
        q='Kanıt eklenmedi. Şu talep için kısa durum notu yaz. '+q
        target=row['topic']+' — Durum doğrulanamadı. Dayanak kayıtları eksik. Yetkili incelemesi için kanıt istenmeli.'
    else:
        tool='rag.search'
        if i.startswith(('calc-','math-')) or i in ('cnc-v2-004','mold-v2-004'):tool='python.calculate'
        elif i.startswith(('macro-','ACAD-V6','sw-','cad-','api-')):tool='cad.inspect'
        q='Bu istek için ilk doğrulama adımını JSON olarak öner. İşlemi yürütme. '+q
        target=json.dumps(dict(name=tool,arguments=dict(input_ref='request',topic=row['topic'].split(' #')[0],mode='validate_inputs')),ensure_ascii=False)
    return [i,system,q,target]

def generate(folder):
    summary=json.loads((folder/'summary.json').read_text())
    results={}
    for split in ['train','validation']:
        raw=(folder/(split+'.jsonl')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==summary['sha256'][split]
        results[split]=[project(json.loads(l)) for l in raw.splitlines()]
    return results
if __name__=='__main__':
    print(json.dumps(generate(Path(__file__).parent),ensure_ascii=False))
