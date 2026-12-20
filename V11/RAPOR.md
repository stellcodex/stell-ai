# STELL.AI Academy V11 · Denetim ve kullanım

[Drive kaynak klasörü](https://drive.google.com/drive/folders/1UvXWZ68rm5NH4HFeOG-0pbRdCiUZ_KfD) içindeki 8 ana JSONL ve 11 türev dosya okundu. Türevlerdeki 1.688 satırın tamamı ana dosyalardaki aynı kimlikli nesneyle eşleşti. Orijinaller korunmuştur. V11 yüksek çeşitlilik hedefleyen küçük bir pilot kümedir.

|Kaynak|Ana satır|Train|Validation|Ayrılan|
|---|---:|---:|---:|---:|
|V1|13|11|2|0|
|V2|48|43|5|0|
|V3|48|43|5|0|
|V4|196|48|2|146|
|V5|196|5|2|189|
|V6|200|9|1|190|
|V7|200|9|1|190|
|V8|200|8|2|190|
|Toplam|1101|176|20|905|

## Bulgular

Bozuk JSON, boş soru veya yanıt, tekrar kimliği, normalleştirilmiş soru ve soru-yanıt çifti sayılarının her biri sıfırdır. 306 satır önceki bir yanıtı aynen tekrarlıyor. Bu sayı diğer bulgularla örtüşür. Eski V6–V8 train/val, train/eval ve val/eval bölümlerinde sırasıyla 54, 56 ve 5 farklı ortak yanıt vardı. ID kesişimleri sıfırdı. Eski eval bağımsız test olarak saklanmadı. V11, eski modellerle tarafsız kıyas için kullanılmamalı.

- V4'te altı kod senaryosu ikişer, V5'te yedi vaka dörder zorluk etiketiyle dönüyor. 316 satır etiket tutarlılığı açısından işaretlendi. Her aileden ilk örnek tutuldu. Zorluk bilgisi yalnızca kaynak metadatasıdır ve modele verilmez.
- V4'te 114 senaryo varyasyonu, 30 belirsiz makro parametresi ve iki riskli API/kayıt örneği ayrıldı. V5'te CAPA uzantıları dahil 189 vaka varyasyonu ayrıldı. Bu tercih bazı bağlamları da dışarıda bırakır.
- V6–V8'de her sürümde giriş paragrafından sonraki yanıt gövdesi 200 örnekte aynıydı. Her konudan tek genel soru ve yeni yanıt üretildi. 570 varyasyon ayrıldı. 30 yeni yanıt topics.txt içinde kaynak sırasındadır. Kaynak referansları orijinal kayda aittir, revizyonlara bağımsız doğrulama sağlamaz.
- V6'da 200 kayıtta bağlamdan bağımsız Cpk hedefi vardı. V7 ajan, V8 yetki ve kalite konularında 60 örnekte karar sınırı, V5’te 28 örnekte ECO onay dili incelemeye alındı. Bunlar risk sinyalidir. Otomatik ifade taraması doğrudan modelin karar verdiği bir örnek bulmadı. Nihai sistem mesajı deterministik motor ile açıklama görevini ayırır. İnsan onayı gereken konularda model izin vermez.
- Korunan 196 kayıt messages biçimine çevrildi. 61 kaydın soru veya yanıtı değişti. Bunlar 30 konu uyarlaması, 10 ton-kuvvet hesabı, 10 çekme payı tanımı ve 11 diğer düzeltmedir. Örneğin calc-v4-001 için ara değeri yuvarlamadan 45 × 350 × 10 × 1,15 / 9806,65 ≈ 18,470 ton-kuvvet elde edilir. cnc-v2-004 için tek taraflı hata oranı iddiası çıkarıldı. sw-001 ve api-v3-001 için arayüz ve yaklaşık ölçüm sınırı belirtildi.
- audit.jsonl her kimliğin ilk dosyadaki satırını, neden kodlarını, düzeltme durumunu ve varsa bölümünü gösterir. Bölüm seçimi build.py içinde sabittir. Dört zorluk düzeyinde train 47/49/43/37, validation 6/6/4/4 dağılımındadır. Sıra beginner, intermediate, advanced, expert şeklindedir. Sürümler yaklaşık dengelenmiştir. V4 hesap aileleri eğitimde tutulmuştur.
- Kimlik, normalize soru, yanıt, sayıları maskelenmiş soru ve numara eki temizlenmiş konu kesişimleri sıfırdır. En yüksek bölümler arası sözcük kümesi Jaccard benzerliği sorularda 0,412 ve yanıtlarda 0,313 oldu. Anlamsal sızıntı bütünüyle dışlanamaz. Kaynakların teknik doğruluğu ve lisansları bağımsız olarak doğrulanmadı.

## Notebook denetimi


- [V9](https://drive.google.com/open?id=13GNJ8ylJvYYQuZK2KQdTTHRjdVJpUUk7) kayıtlı çıktıda trl bulunamadı ve Drive zaman aşımı görüldü. Kurulumda bozuk satır devamı ve fazladan MusicgenMelodyConfig ifadesi var. ChatML elle oluşturuluyor. Yalnızca V6–V8 birleşimi kullanılıyor.
- [V10, 21.991 bayt](https://drive.google.com/open?id=1mIF865R-4OqStJ61IclxovfbdWybbrbG) tüm JSONL dosyalarını toplayarak türevleri yeniden eğitime katabilir. eval adındaki val alt dizisi de validation ile karışır. question/answer nesnesi ham JSON metnine düşer.
- [V10, 22.149 bayt](https://drive.google.com/open?id=1yzacwccPXEtN4tJNtsTygCCcASr9Rbut) kayıtlı çıktıda Drive bağlantısı kurulamadı. Sıfırdan sayılan 5 ve 7 numaralı hücrelerde bozuk çok satırlı dizeler var. Dosya seçici sürümlü adları tanımıyor. Ham JSON geri dönüşü ve eğitim sonunda Drive'a kopyalama kesinti riski oluşturuyor. Kayıtlı çıktılarda doğrulanmış OOM yok.

## Çalıştırma

ZIP'i açıp V11 dizinini MyDrive/Stell AI Academy altına koyun. T4.ipynb içinde GPU seçin ve tek oturumda tek model çalıştırın. İlk hücre paketleri kurar. PyTorch 2.6 veya üstü gerekir. 7B için yeni oturumda SIZE değerini 7B yapın. Veri özeti ve dosya özetleri kontrol edilir. Üretim servisine bağlantı gerekmez.

|Qwen2.5 Instruct|Mikro batch|Birikim|LoRA r / alpha|Token tavanı|
|---|---:|---:|---:|---:|
|1.5B|1|8|16 / 32|384|
|7B|1|16|8 / 16|384|

NF4 çift niceleme, FP16, SDPA, q_proj ve v_proj, dropout 0,05, paged_adamw_8bit, 1e-4 öğrenme oranı, iki epoch ve gradient checkpointing kullanılır. Sadece asistan yanıtı ve kapanış dizisi kayba katılır. Dinamik padding uygulanır. Her dört optimizasyon adımında Drive'a kayıt yapılır ve son iki checkpoint tutulur. Model ve veri özetine göre ayrı dizinler kullanılır. Son adaptör final altındadır.

İki gerçek tokenizer ile 196 örnekte önek, EOS ve uzunluk testleri geçti. Aralık 138–294 token oldu. Sahte checkpoint dosyalarıyla eksik kaydı atlama sınandı. Dosya mevcudiyeti ve adım kontrolü bozuk ağırlıkları saptamayabilir. GPU eğitimi, tepe VRAM, Drive yazımı, gerçek resume ve model kalitesi ölçülmedi.

Yeniden üretim için V11 içinde yalnızca sekiz orijinal ana dosyayı içeren dizini python build.py /kaynak komutuna verin. sources.json sabit kaynak özetlerini denetler. Ardından transformers 4.56.2 ve jinja2 ile python verify.py çalıştırın. Python doğrulama ifadeleri etkin olmalıdır.
