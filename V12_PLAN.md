# V12 eğitim ve değerlendirme planı

[Stell AI V4 manifestosu](https://drive.google.com/open?id=1Jbxr5d-tV0-baCTTXEMX1r8KrZNBfRrW), özellikle §1, §3 ve §5–8 esas alınır. Aşağıdaki sayılar önerilen kabul ölçütleridir. Ölçülmüş sonuç yoktur.

## Veri sözleşmesi

|Katman|İçerik|Doğrulama|
|---|---|---|
|QLoRA|Yanıt yapısı, TR/EN terimler, izinli araç isteği, eksik kanıtı belirtme|Sadece assistant hedefleri. Sayısal teknik cevap, sonuç tablosu, hesap adımı ve araç çıktısına kayıp uygulanmaz.|
|RAG ve bilgi grafiği|Çelik ve polimer föyleri, tolerans standartları, onaylı proje kayıtları|Belge kimliği, revizyon, sayfa/tablo, birim, geçerlilik, lisans ve rol filtresi zorunlu. Çelişkide doğrulama iste.|
|Python ve CAD/CAE|Tonaj, çekme, termal analiz, tolerans zinciri, geometri ve B-Rep|Girdi şeması, boyut analizi, sürümlü motor, bağımsız referans ve kayıtlı tolerans. Eksik girdide çalıştırma.|
|Kural motoru|Yetki, kabul ve ret|Motor kararı ve kanıt kimliği olmadan STELL.AI sonuç açıklayamaz. Orkestratör izinli çağrıyı yürütür. Kritik işlem insan onayı gerektirir.|

V11 arşivi dondurulur. Pilot notebook, soruları kaynak olarak kullanıp sayısal cevapları davranış hedefleriyle değiştirir. V12 için bu otomatik hedefler insan incelemesinden geçmeden kabul edilmez. V11 doğrulama örnekleri yeni kör teste taşınmaz.

## Önerilen örnekleme

1. Her biri 250 örneklik dört ana sınıf oluşturun. Biçim, TR/EN terim, araç çağrısı ve eksik/çelişkili kanıt sınıflarına eşit ağırlık verin. Her sınıfta 125 TR, 125 EN örnek hedefleyin. Kod, matematik, fizik, kalıp, malzeme, CAD ve yönetim için ayrı etiketler tutun.
2. Her satırda id, family_id, language, role, task, messages, expected_tool, required_inputs, evidence_ids ve review_status saklayın. Yalnızca messages ve izinli şema modele girer. Gerçek sayısal değerleri ayrı, sürümlü eval fixture'larına koyun. Gizli veri ve lisans denetiminden sonra iki değerlendiriciyle etiketleyin.
3. Araç örneği için “Tonajı hesapla” isteğinde alan ve basınç yoksa hedef “İzdüşüm alanı ve kalıp içi basınç eksik. Sonucu doğrulayamadım.” olur. Tam girdide hedef `{"name":"python.calculate","arguments":{"operation":"clamp_force","input_ref":"request"}}` olur. Sunucu referansı çözer, birimleri denetler. Başarısız araç çağrısında değer üretilmez. Ziyaretçiye iç proje kayıtları gösterilmez.
4. Çeviri, aynı çizim, proje, kaynak revizyon ailesi ve sayıları maskelenmiş şablonları birlikte gruplayın. Normalize hash ve sözcük benzerliğiyle adayları çıkarın, embedding kosinüsü ≥0,90 olan çiftleri elle inceleyin. Grup bazında yaklaşık 800/100/100 train/dev/kör test ayırın. Çakışma sıfır olmalı. Test yanıtlarını RAG dizinine koymayın. Kaynak belgeleri ayrı izinli koleksiyonda sabitleyin.

## Sürüm kapısı

Aynı sorgularda taban model, V11 ve V12 adaptörlerini aynı retrieval anlık görüntüsü ve araç sürümleriyle karşılaştırın. Dev üzerinde ayar yapın, kilitli testi sürüm başına bir kez açın. Ek olarak eğitimden bağımsız 200 stres vakası kullanın. Matematik/fizik, CAD/imalat, izole kod testi, araç/yetki ve kanıtsız istekler için 40'ar vaka ayırın.

|Araç|Önerilen eşik|Ölçüm|
|---|---|---|
|RAGAS|Faithfulness ≥0,95, context precision ≥0,90, context recall ≥0,90, answer relevancy ≥0,90|Kanıt bulunan sorularda metrik başına ortalama. Atıf ve belge revizyonu ayrıca birebir doğrulanır.|
|DeepEval|Tool Correctness ≥0,98, Answer Relevancy ≥0,90, Hallucination ≤0,02|Araç adı, argüman ve sıra kontrolü. Kanıt yokken doğru çekimserlik ≥%98.|
|Promptfoo|Genel geçiş ≥%95, TR ve EN ayrı ≥%95, JSON şeması ve kritik yetki testleri %100|JSON Schema, özel Python doğrulayıcıları ve beklenen terim listesi. Komut enjeksiyonu, rol ihlali ve araç hatası örnekleri dahil.|

Ölçümleri dil, rol ve görev kırılımında pay/payda ile raporlayın. Değerlendirici sürümünü ve istemini sabitleyin. Üç tekrarın en düşük başarı ve en yüksek hata oranını kullanın. Eksik ölçüm sürümü durdurur. Uydurulmuş teknik sayı/atıf, yetkisiz işlem, motor kararı taklidi veya veri sızıntısı için izin verilen hata sıfırdır. Sayısal testlerde birim ve önceden kaydedilmiş mutlak/bağıl tolerans, CAD geçerliliği ve izole kod testleri %100 geçmelidir. Eşikler geçilmezse aday bekletilir, hata örnekleri ayrı geliştirme ailesiyle düzeltilir. Onaylı önceki adaptör korunur.

## Çalıştırılabilir başlangıç kümesi

Kök dizinde `python build_v12_scaffold.py` çalıştırıldığında 42 eğitim adayı ve 28 altın değerlendirme taslağı üretilir. `python -m unittest discover -v` için FastAPI ve TestClient bağımlılıkları gerekir. Şema kapalı örnek kataloğuyla sınırlıdır. Yeni aile eklenirken dil, kaynak, hedef araç ve yanıt gözden geçirilmelidir. pending etiketli örnekler uzman onayı almamıştır. Eğitimde yalnızca onaylanan train örneklerinin assistant dizileri kayba girer. Eval dosyası eğitim girdisi veya retrieval kaynağı olamaz. Test, V11 ve V12 arasında normalize tam eşleşme ve V12 içinde aile ayrımını denetler. Anlamsal sızıntı ve performans eşikleri için ayrı değerlendirme gerekir.

## Durum sözleşmesi

`python academy_status.py` varsayılan olarak V11 klasörünü okur. FastAPI taslağında `app.include_router(make_router(root))` mevcut yetki kontrolleri arkasına bağlanır. root güvenilir yerel V11 dizinidir. Drive'daki runs dizini bu klasör altında erişilebilir olmalıdır. Sohbet entegrasyonu için chat_template(root) kullanılabilir. Servis bu PR ile dağıtılmaz.

runs altında READY.json özetleriyle eşleşen run.json, trainer_state.json ve adaptör doğrulanır. Tamamlanan koşuda metrics.json ve eval.json da gereklidir. Eski veya eksik kayıtlardan eğitim iddiası üretilmez. Özet kontrolü kaynağın kimliğini kanıtlamaz. Yalnızca güvenilir çalışmaları içe aktarın. Checkpoint yazıldığında heartbeat.json güncellenir. 120 saniye sonra canlılık bilinmiyor olarak gösterilir. En yeni doğrulanmış koşunun eval.json dosyası kullanılır. Koşu yoksa V11/eval.json bağımsız değerlendirme için okunur. RAGAS alanları ragas altında faithfulness, context_precision, context_recall ve answer_relevancy, Promptfoo alanı promptfoo altında pass_rate şeklinde 0–1 aralığında beklenir. Colab yalnızca Trainer ölçümlerini üretir. Harici eval puanlarını oluşturmaz.

## V12 hesap ve referans sözleşmesi

Hesaplar Python standart kütüphanesiyle çalışır. Şema testleri için jsonschema 4.18 veya üzeri gerekir. Proje kökünde `python -B -m unittest test_calc_engine test_materials test_v12_schema` çalıştırın. Ağ, GPU ve canlı servis gerektirmez.

`calc_engine.calculate(call, request)` yalnızca python.calculate ile sabit operasyon listesini kabul eder. Orkestratör input_ref alanını çözer ve kaynağı doğrulanmış girdileri request sözlüğünde ayrı verir. Örneğin shrinkage çağrısı için part_length ve shrink_rate gerekir. Her değer value ve unit alanlarını taşır. Birimsiz katsayı için "1", yüzde için "%" kullanılır. Geçersiz girdiler ValueError üretir. Model eksik alanı istemelidir. Doğrulanmamış sayıyı tahmin etmemelidir.

- Kilitleme kuvvetinde toplam izdüşüm ve kalıp içi basınç kullanılır. Yolluk ve ilgili taşma ceplerini dahil edin. Al, Zn ve Mg için pik metal basıncını ayrıca sağlayın. Kuvvet N, kN ve metrik ton-kuvvet olarak döner. Makine seçiminde diğer kapasite sınırları ayrıca kontrol edilir.
- Sac kesme kuvveti aynı anda kesilen toplam uzunluğu esas alır. Chvorinov hesabı için üs iki ve metal-kalıp çiftine özgü kalibre edilmiş sabit gerekir.
- Tolerans kontrolü işaretli sapmaları ve dahil sınırları kullanır. Ölçüm belirsizliği ayrıca değerlendirilir. Çekme oranı kalıp boyu üzerinden tanımlanmıştır. Kalıp ölçüsü bitmiş boyun (1 − oran) değerine bölümüdür.
- JSON şeması CAMPUS ve ISO 10350-1 için sınırlı bir veri profilidir. Kaynak, revizyon ve konum zorunludur. Ölçümü olmayan alan null kalır. Amorf malzemede Tm null olmalıdır. Çelik tanımları malzemelerin koşulsuz birbirinin yerine kullanılabileceği anlamına gelmez.
- 14 yeni çift yönlü terim ailesi bölüm bazında ayrıldı. Hesap işlemleri iki kümenin birleşiminde kapsanır. Bazı işlem adları yalnızca değerlendirmede bulunur. Bu küçük küme araç yönlendirme ve genelleme denemesidir. Tüm kayıtlar uzman incelemesi bekler.
