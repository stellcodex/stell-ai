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

## Colab Pro T4 üzerinde çalıştırma

Yeni bir T4 GPU oturumunda bu daldaki **T4.ipynb** dosyasını açın. **Runtime → Run all** seçin ve istenirse Drive erişimini onaylayın. Eski ZIP içindeki notebook önceki sürümdür. Yeni notebook ayrı veri yüklemesi gerektirmez. Google hesabı, erişilebilir Hugging Face ve PyPI, yeterli disk/Drive kotası ve CUDA destekli PyTorch ≥2.6 gerekir. Aynı deneyi eşzamanlı iki oturumda başlatmayın.

Notebook Drive'ı bağlar, paketleri kurar ve yeni bir Python sürecinde çalışır. behavior.py ile üretilen gömülü JSON’un SHA-256 özeti doğrulanır ve yerel geçici dizine açılır. Arşivdeki sayısal cevaplar eğitime girmez. 176/20 ayrımında istekler korunur veya görev yönergesiyle genişletilir. Sadece terim, biçim, eksik kanıt bildirimi ve JSON araç önerileri hedeflenir. Araçlar çalıştırılmaz. Öneriler otomatik olarak oluşturulduğu için bağımsız uzman değerlendirmesi gerekir. token_check.json arşivdeki özgün mesajları ölçer. Davranış hedeflerinde iki tokenizer için ölçülen maksimum 292 tokendır.

|Qwen2.5 Instruct|Mikro batch|Birikim|LoRA r / alpha|Token tavanı|
|---|---:|---:|---:|---:|
|1.5B varsayılan|1|8|16 / 32|384|
|7B ayrı oturum|1|16|8 / 16|384|

NF4 çift niceleme, FP16, SDPA, q_proj ve v_proj, dropout 0,05, paged_adamw_8bit, öğrenme oranı 1e-4, iki epoch ve gradient checkpointing kullanılır. Dinamik padding ve assistant maskesi etkindir. 7B için temiz oturumda SIZE seçimini değiştirin.

## Kaydetme ve kurtarma

Her dört güncellemede yerel kayıt tamamlanır. Drive altında MyDrive/Stell AI Academy/V11/runs/model/deney-özeti dizinine geçici kopya yazılır. SHA-256 kontrolü ardından READY.json oluşturulur ve dizin tek yeniden adlandırmayla yayımlanır. Drive FUSE uzak kalıcılık ve atomiklik garantisi vermez. Okuyucu yalnızca tam ve doğrulanmış kayıtları yerelde atomik olarak etkinleştirir. Eksik veya bozuk kayıtta bir öncekine döner. Hiç sağlam kayıt yoksa durur. Yalnızca güvenilir kişisel Drive kullanın. Yerelde son iki kayıt, Drive’da yayımlanan tüm sürümler tutulur. Kotayı izleyin.

Kesintiden sonra aynı ayarlarla Run all seçin. Son hücrede Tamamlandı mesajını ve final dizininde READY.json, adapter_model.safetensors ve metrics.json dosyalarını kontrol edin. Kayıp, adım ve tepe GPU kullanımı raporlanır. Devam edilen çalışmada süre son oturuma aittir.

### OOM kontrol listesi

1. T4 seçimini doğrulayın. Eski model ve başka notebook süreçlerini temizlemek için oturumu silip yenisini açın.
2. 1.5B ile başlayın. Mikro batch ve eval batch 1, NF4, FP16, use_cache=False ve checkpointing etkin kalmalı.
3. 7B sığmazsa ayrı bir koşuda rank değerini 4 yapın veya 1.5B kullanın. Birikimi artırmak tek örneğin bellek ihtiyacını düşürmez. Dinamik padding nedeniyle tavanı 292 altına indirmek veri kontrolünü durdurur.
4. Drive kota veya yetkilendirme hatasında yazma erişimini düzeltip yeniden başlatın. Yarım kayıtları elle hazır işaretlemeyin.

### Test kapsamı

İki yerel tokenizer diziniyle python test_pilot.py /path/1.5 /path/7 komutu notebook kodunu, gömülü veriyi, önekleri ve eksik/bozuk kayıt seçimlerini sınar. Küçük rastgele Qwen2 modeliyle CPU üzerinde LoRA Trainer kayıt ve devam akışı iki adımda denendi. Colab bağlantısı, T4 belleği, CUDA optimizasyonu ve gerçek model performansı sınanmadı.

Arşivi yeniden üretmek için V11 içinde python build.py /kaynak ve python verify.py çalıştırın. Sekiz orijinal dosya ve etkin Python assert kontrolleri gerekir. Gömülü davranış verisinin değişmediğini test_pilot.py ile kontrol edin.
