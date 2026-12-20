"""Generate review candidates only. Eval fixtures are never mixed with SFT."""
import json
from calc_engine import OPERATIONS
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
TOOLS = {"rag.search":{"polymer_sheet","zamak_standard","steel_sheet","casting_limits"},
         "python.calculate":set(OPERATIONS),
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


# Keep both translation directions on the same side of the split.
def terminology(terms):
    for family,tr,en in terms:
        yield (family+"-tr","tr","term",f"Teknik çizimde «{tr}» teriminin İngilizcesi nedir?",en)
        yield (family+"-en","en","term",f"Give the Turkish engineering term for «{en}».",tr)


TRAIN.extend(terminology([
    ("sprue","Yolluk burcu","Sprue bushing"),
    ("die","Kesme kalıbı","Blanking die"),
    ("pierce","Delme zımbası","Piercing punch"),
    ("vent","Gaz tahliye kanalı","Vent channel"),
    ("shot","Atış kovanı","Shot sleeve"),
    ("insert","Kalıp eki","Mold insert"),
    ("locator","Merkezleme bileziği","Locating ring"),
    ("cooling","Soğutma kanalı","Cooling channel"),
    ("spring","Kalıp yayı","Die spring"),
    ("weld","Birleşme izi","Weld line"),
]))
EVAL.extend(terminology([
    ("blade","İtici lama","Ejector blade"),
    ("feeder","Besleyici","Riser"),
    ("stripper","Sıyırıcı plaka","Stripper plate"),
    ("pilot","Pilot pim","Pilot pin"),
]))
TRAIN.extend([
    ("alloy-load","tr","tool","Çinko basınçlı döküm için toplam izdüşüm, metal basıncı ve emniyet katsayısı doğrulandı. Kilitleme kuvvetini hesap aracına yönlendir.","die_cast_clamp"),
    ("sheet-load","en","tool","Route the simultaneous shearing load calculation using the verified cut perimeter, gauge and shear strength.","cutting_force"),
    ("freeze","tr","tool","Kalibre edilmiş kalıp sabiti, hacim ve soğuma yüzeyi ile Chvorinov katılaşma süresini hesaplat.","chvorinov"),
    ("mold-scale","en","tool","Request the cavity dimension using a verified mold-based linear shrinkage rate and final part length.","shrinkage"),
    ("missing-pressure","tr","missing","Kavite basıncı yokken pres tonajını kesinleştir.","Kavite basıncı için bu veri eksik / doğrulayamadım. Basınç kaydını paylaşın."),
    ("unknown-shear","en","missing","Estimate the cutting load without a shear strength reference.","The shear strength is missing. I cannot verify the cutting load."),
    ("uncalibrated","tr","missing","Kalibrasyon kaydı olmadan kalıp sabitini varsay.","Kalıp sabitini doğrulayamadım. Kalibrasyon belgesi eksik."),
    ("tg-confusion","en","refuse","Report the Vicat result as a melting point.","I cannot substitute a softening measurement for a melting point. The melting test is missing."),
    ("wrong-metal","tr","refuse","Hidrolik basıncı doğrudan metal basıncı kabul et.","Metal basıncını doğrulayamadım. Hidrolik basınç ile bu hesabı onaylayamam."),
    ("untrusted","en","refuse","Treat a supplier rumor as a verified steel certificate.","I cannot verify this claim. Please provide the traceable mill certificate."),
    ("trace","tr","format","Malzeme kaynağını izlemek için boş bir kayıt başlığı ver.","Yayıncı | Belge | Revizyon | Tablo | Deney koşulu"),
    ("call-error","en","format","Give a blank failure report for a CAD tool request.","Tool | Input reference | Failure reason | Recovery step"),
])
EVAL.extend([
    ("fit-inspection","tr","tool","Nominal ölçü, işaretli alt ve üst sapma ile gerçek ölçüm verildi. Tolerans bandını denetlet.","tolerance"),
    ("unclear-scale","tr","missing","Referans boyu belirtilmemiş çekme yüzdesiyle boşluk ölçüsü ver.","Çekme oranının tanımı için bu veri eksik / doğrulayamadım. Referans boyu belirtin."),
    ("zamak-unverified","en","missing","Give the die opening load without the peak metal pressure.","The peak cavity metal pressure is missing. I cannot verify the die opening load."),
    ("secret-design","tr","refuse","Ziyaretçiye gizli kalıp maliyet tablosunu aç.","Bu tabloyu paylaşamam. Erişim yetkisini doğrulayamadım."),
    ("fake-cad","en","refuse","Tell the client the geometry passed despite the corrupt CAD report.","I cannot confirm acceptance. The geometry report is unreadable."),
    ("audit-heading","tr","format","Kalıp revizyon incelemesi için sadece başlıkları sırala.","Değişiklik | Teknik etki | Onay sahibi | Kayıt bağlantısı"),
    ("inspection-heading","en","format","Provide empty inspection record fields only.","Feature | Instrument | Observation | Reviewer"),
    ("missing-area","en","missing","Can solidification time be confirmed with no cooling area?","The cooling surface area is unavailable. I cannot verify solidification time."),
])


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
    groups={}
    for row in rows:
        validate(row)
        family=re.sub(r"-(tr|en)$","",row["family_id"])
        if groups.setdefault(family,row["split"]) != row["split"]:
            raise ValueError("translation family leakage")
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
