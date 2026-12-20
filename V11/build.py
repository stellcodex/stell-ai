from pathlib import Path
import json,sys,re,hashlib,math,unicodedata
from collections import Counter
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold().replace('\u0307','')))
def strict(pairs):
    assert len(dict(pairs))==len(pairs)
    return dict(pairs)
def dump(name,x):Path(name).write_text(json.dumps(x,ensure_ascii=False,indent=2))
def lines(name,x):Path(name).write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in x))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted(Path(sys.argv[1]).glob('stell_ai_academy_*full.jsonl'))
files.insert(0,Path(sys.argv[1])/'stell_ai_academy_dataset_v1.jsonl')
assert len(files)==8
manifest={p.name:sha(p) for p in files}
if Path('sources.json').exists():assert manifest==json.load(open('sources.json'))
dump('sources.json',manifest)
system='STELL.AI teknik bilgiyi ve kanıtları açıklar. STELLCODEX kararlarını deterministik kural motoru verir. Karar kaydı yoksa sonuç uydurma, gereken girdileri belirt. İşlem yürütme veya onay verme.'
topics=Path('topics.txt').read_text().splitlines()
assert len(topics)==30
edits={
'sw-001':'Aktif belgenin parça olduğunu doğrula ve IPartDoc üzerinden GetPartBox(True) çağır. 438 hatasında nesnenin desteklediği arayüzü kontrol et. İlk üç değer alt, son üç değer üst koordinatlardır. Eksen farklarını 1000 ile çarparak metreyi mm’ye çevir. Bu sınırlar yaklaşık olduğundan nihai işleme ölçüsünü ayrıca doğrula.',
'api-v3-001':'IPartDoc.GetPartBox(True) yaklaşık sınırlar için altı değer döndürür. Sıra xmin, ymin, zmin, xmax, ymax, zmax şeklindedir. Birim metredir. Tek gövde için IBody2.GetBodyBox kullanılır.',
'cnc-v2-004':'Kararlı bir süreçte en yakın spesifikasyon sınırı ortalamadan 3 × 1,33 = 3,99 süreç standart sapması uzaktadır. Hata oranı için dağılım ve diğer sınır da bilinmelidir. Kabul kararı ilgili şartnameye bağlıdır.',
'ai-v3-001':'Düşük sıcaklık örnekleme çeşitliliğini sınırlar. Çıktının doğruluğunu veya JSON geçerliliğini garanti etmez. Şemayı kodla doğrula. Deterministik kural motoru kararı verir, STELL.AI yalnızca mevcut kararı ve dayanağını açıklar.',
'ops-v5-006':'CMM sapmasını, proses denemelerini ve simülasyon sonuçlarını karşılaştır. Revizyon maliyetini, teslim süresini ve geçici çözüm riskini ECO kaydına ekle. STELL.AI seçenekleri açıklar, yetkili kişinin onayı olmadan değişiklik başlatılmaz.',
'code-v4-082':'Evrensel güvenli bir hareket bloğu yoktur. Kontrolcü ve tezgâh kılavuzundan birim, düzlem, koordinat sistemi, modal durum ve telafi iptallerini doğrula. Takım boyu, bağlama ve referans konumu bilinmeden Z hareketi önerme. Programı simülasyon ve yetkili operatör kontrolünden geçir.',
'ops-v5-001':'Önce gerçek enjeksiyon basıncı, hız profili, dozaj ve yastık değerlerini doğrulanmış prosesle karşılaştır. Ardından gaz tahliye kanallarını kontrol et. Son olarak eriyik ve kalıp sıcaklıklarını, giriş kesitini ve akış kısıtlarını incele.',
'ops-v5-005':'Anahtarı derhal iptal et ve olay kaydını aç. Yeni anahtarı yetkili sır yöneticisi üzerinden dağıt. Erişim kayıtlarını ve diğer kopyaları incele, geçmiş temizliğini ekip ve kanıt saklama politikasıyla koordine et.'}
validation=set('fmt-003 math-001 ai-v2-001 comm-003 mold-v2-004 ops-004 sec-v2-002 cad-v3-004 prog-v3-002 mgmt-v3-001 sec-v3-002 comm-v3-002 macro-v4-043 code-v4-081 ops-v5-003 ops-v5-004 ACAD-V6-0005 ACAD-V7-0002 ACAD-V8-0009 ACAD-V8-0010'.split())
audit=[];kept=[];seen=set();qs=set();pairs=set();ids=set();flags=Counter();diff=Counter()
for v,p in enumerate(files,1):
    data=p.read_text().splitlines()
    assert len(data)==[13,48,48,196,196,200,200,200][v-1]
    for n,l in enumerate(data,1):
        x=json.loads(l,object_pairs_hook=strict,parse_constant=lambda s:int(s))
        i,q,a,t,d=[x[k].strip() for k in ('id','question','answer','topic','difficulty')]
        assert all((i,q,a,t,x['domain'],x['sources'])) and i not in ids and d in ['beginner','intermediate','advanced','expert']
        assert not re.search(r'<\|(?:im_start|im_end|endoftext)\|>',q+a)
        ids.add(i);qs.add(norm(q));pairs.add((norm(q),norm(a)))
        f=[]
        if a in seen:f.append('answer_repeat')
        seen.add(a)
        if re.search(r'(?:stell\.?ai|llm|model|ben)\s+(?:nihai )?karar ver(?:ir|dim)|onaylıyorum|reddediyorum',a,re.I):f.append('authority_claim')
        reason=None
        if v>=6:
            assert x['version']==f'V{v}' and q.startswith(f"[{x['subdomain']} | {d}]")
            f.append('generic_body')
            if v==6:f.append('unqualified_cpk')
            if x['subdomain'] in ['Yetki Yönetimi','Ajan Sistemleri','Kalite Denetimi']:f.append('authority_boundary')
            if n>10:reason='topic_template'
            else:
                q=f'{t} konusunda nasıl bir yöntem izlenir ve neler doğrulanır?'
                a=topics[(v-6)*10+n-1]
        if v==4 and n>=77:f.append('scenario_difficulty_drift')
        if v==5:f.append('case_difficulty_drift')
        if v==4 and 47<=n<=76:reason='ambiguous_parameter'
        if v==4 and n>82:reason='scenario_template'
        if v==4 and n in [41,42]:reason='unsafe_api_or_save'
        if v==5 and n>7:reason='case_template'
        if v==5 and (n-1)%7==5:f.append('eco_approval')
        if v==4 and n<=10:
            A,P=map(int,re.search(r'(\d+) cm².*?(\d+) bar',q).groups())
            force=A*P*10/9806.65
            a=f'1 bar × 1 cm² = 10 N. Toplam izdüşüm alanının {A} cm² olduğu varsayımıyla kuvvet {A} × {P} × 10 / 9806,65 ≈ {force:.3f} ton-kuvvettir. %15 payla yaklaşık {force*1.15:.3f} ton-kuvvet gerekir. Makine seçimi için diğer kapasite sınırları da doğrulanmalıdır.'
            f.append('premature_rounding')
        if v==4 and 11<=n<=20:
            D,V=map(float,re.search(r'Ø([\d.]+).*?Vc = ([\d.]+)',q).groups())
            assert abs(float(re.search(r'≈ (\d+)',a)[1])-1000*V/(math.pi*D))<1
        if v==4 and 21<=n<=30:
            z1,z2,z3,z4,z5=map(float,re.findall(r'= ([\d.]+)',q))
            assert abs(z1*z2*z3*z4*z5/1000-float(a.split()[-2]))<.006
        if v==4 and 31<=n<=40:
            q=q.replace('çekme payı','bitmiş ölçüye eklenecek doğrusal çekme payı')
            f.append('shrinkage_basis')
        if i=='inj-v3-003':a=a.replace('çok temiz iz bırakır','iz boyutunu azaltabilir').replace('riskini ortadan kaldırır','riskini azaltabilir')
        if i=='api-002':a=a.replace('her zaman','çoğu geometri çağrısında').replace('Belge ayarı','Metodun birim sözleşmesini doğrula. Belge ayarı')
        if i=='code-v4-077':a=a.replace('if not line.strip(): continue','if not line.strip(): raise ValueError(i)').replace("assert obj['id'] not in ids, f'Tekrar ID: {obj[\"id\"]} (satir {i})'","if obj['id'] in ids: raise ValueError(i)")
        if i in edits:a=edits[i];f.append('manual_revision')
        changed=q!=x['question'] or a!=x['answer']
        row=dict(id=i,version=v,line=n,domain=x['domain'],difficulty=d,topic=t,flags=f,excluded=reason,edited=changed)
        flags.update(f);audit.append(row)
        if reason:continue
        split='validation' if i in validation else 'train'
        row.update(split=split)
        kept.append(dict(id=i,version=v,domain=x['domain'],difficulty=d,topic=t,source_references=x['sources'],messages=[dict(role=r,content=s) for r,s in zip(('system','user','assistant'),(system,q,a))]))
parts={s:[r for r in kept if (r['id'] in validation)==(s=='validation')] for s in ('train','validation')}
assert len(parts['validation'])==len(validation)
def keys(x):
    q,a=[norm(m['content']) for m in x['messages'][1:]]
    return dict(id=x['id'],prompt=q,answer=a,numeric_template=re.sub(r'\d+','#',q),topic=norm(x['topic'].split('#')[0]))
overlap={k:len(set(keys(r)[k] for r in parts['train'])&set(keys(r)[k] for r in parts['validation'])) for k in keys(kept[0])}
assert not any(overlap.values()),overlap
for k in ('id','prompt','answer'):assert len({keys(x)[k] for x in kept})==len(kept)
for s,g in parts.items():lines(s+'.jsonl',g)
lines('audit.jsonl',audit)
summary=dict(rows=len(ids),invalid_json=0,missing_pair=0,duplicate_id=0,duplicate_prompt=len(ids)-len(qs),duplicate_pair=len(ids)-len(pairs),flags=flags,excluded=Counter(r['excluded'] for r in audit if r['excluded']),edited_kept=sum(r['edited'] for r in audit if not r['excluded']),exported=True,overlap=sum(overlap.values()),checks=overlap,counts={s:len(g) for s,g in parts.items()},distribution={s:{k:Counter(x[k] for x in g) for k in ['version','difficulty','domain']} for s,g in parts.items()},sha256={s:sha(Path(s+'.jsonl')) for s in parts})
dump('summary.json',summary)
print(str(summary)[:990])
