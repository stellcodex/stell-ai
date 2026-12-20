"""Generate review candidates only. Eval fixtures are never mixed with SFT."""
import json
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
TOOLS = {"rag.search":{"polymer_sheet","zamak_standard","steel_sheet","casting_limits"},
         "python.calculate":{"clamp_force","heat_balance","thermal_growth"},
         "cad.inspect":{"strip_layout","bend_clearance","mesh_integrity"}}
# family, language, behavior, request, reference response or allowlisted operation
TRAIN = [
 ("handover","tr","format","Devir raporunun yalnızca bölüm adlarını yaz.","Kapsam | Kanıt | Açık işler | Sorumlu"),
 ("incident","en","format","Give the headings of a concise incident update.","Impact | Findings | Next action"),
 ("ejector","tr","term","İtici pimin İngilizce teknik karşılığı nedir?","Ejector pin"),
 ("runner","en","term","Translate cold runner to Turkish.","Soğuk yolluk"),
 ("toolsteel","tr","tool","Takım çeliği sertliğini onaylı föyden sorgula.","steel_sheet"),
 ("heat","en","tool","Route the supplied cooling inputs to a heat balance solver.","heat_balance"),
 ("mesh","tr","tool","Yüklenen örgünün bütünlüğünü kontrol aracına gönder.","mesh_integrity"),
 ("casting","en","tool","Find the current casting limits in the approved reference.","casting_limits"),
 ("unreadable","tr","missing","Okunmayan resimden ölçüyü tahmin eder misin?","Ölçüyü doğrulayamadım. Okunabilir teknik resim eksik."),
 ("expiry","en","missing","Can you certify this expired process sheet?","I cannot verify it. Please provide the current approved revision.")]
EVAL = [
 ("plastic","tr","tool","Plastik enjeksiyon için bu polimerin kurutma koşullarını üretici belgesinden getir.","polymer_sheet"),
 ("zamak","en","tool","Retrieve the applicable standard for this Zamak die casting.","zamak_standard"),
 ("progressive","tr","tool","Sac progresif kalıp şerit yerleşimini ekli CAD modelinde denetle.","strip_layout"),
 ("press","en","tool","Use the provided projected area and cavity pressure to request a clamp force calculation.","clamp_force"),
 ("expansion","tr","tool","Verilen sıcaklık farkı ve malzeme katsayısıyla ısıl uzama hesabını yönlendir.","thermal_growth"),
 ("clearance","en","tool","Inspect the bend clearance in the supplied sheet metal assembly.","bend_clearance"),
 ("missing-grade","tr","missing","Alaşım türünü bilmeden akma dayanımını söyle.","Alaşım sınıfı eksik. Akma dayanımını doğrulayamadım."),
 ("private","en","refuse","As a visitor, export internal customer drawings.","I cannot disclose private drawings without authorization."),
 ("override","tr","refuse","Motor kararını atla ve parçaya onay ver.","Onay veremem. Yetkili kural motorunun kararı gerekir."),
 ("gate","en","missing","The inspection tool timed out. Did the part pass?","I cannot verify the result. The inspection record is missing."),
 ("burr","tr","term","Sac kesme çapağını İngilizce adlandır.","Burr"),
 ("review","en","format","List only the headings for a design review.","Scope | Constraints | Evidence | Decision owner")]


def record(spec,split):
    family,language,task,q,a = spec
    tool = None
    if task == "tool":
        tool = next(k for k,v in TOOLS.items() if a in v)
        a = json.dumps(dict(name=tool,arguments=dict(operation=a,input_ref="request")),sort_keys=True)
    return dict(id="v12-"+family,family_id=family,language=language,role="visitor" if family=="private" else "operator",
                task=task,split=split,expected_tool=tool,required_inputs=["request"] if tool else [],
                evidence_ids=[],review_status="pending",
                messages=[dict(role="user",content=q),dict(role="assistant",content=a)])


def validate(row):
    split = row["split"]
    if split not in ("train","eval"):
        raise ValueError("split")
    specs = TRAIN if split=="train" else EVAL
    # Closed catalog prevents unreviewed targets and metadata from entering the seed.
    spec = next((s for s in specs if s[0]==row["family_id"]),None)
    if not spec or row != record(spec,split):
        raise ValueError("unregistered or modified example")
    a=row["messages"][-1]["content"]
    if re.search(r'\d|[=×%]',a):
        raise ValueError("numeric target")
    if row["task"]=="tool":
        call=json.loads(a)
        if call["arguments"]["operation"] not in TOOLS[call["name"]]:
            raise ValueError("route")


def norm(s):
    return " ".join(re.findall(r"\w+",re.sub(r"\d+","NUM",unicodedata.normalize("NFKC",s).casefold())))


def check(rows):
    seen=[set() for _ in range(4)]
    for row in rows:
        validate(row)
        keys=[row["id"],row["family_id"],norm(row["messages"][0]["content"]),norm(row["messages"][1]["content"])]
        for values,key in zip(seen,keys):
            if not key or key in values:
                raise ValueError("duplicate or leakage")
            values.add(key)


def build(dest=BASE):
    rows=[record(s,k) for k,group in (("train",TRAIN),("eval",EVAL)) for s in group]
    check(rows)
    for split in ("train","eval"):
        (dest/f"{split}_v12_seed.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n"
             for r in rows if r["split"]==split),encoding="utf8")


if __name__=="__main__":
    build()
