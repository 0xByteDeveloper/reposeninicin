# KALAN İŞLER — Dürüst Envanter (V477 + TEK PROJE v0.6.0 sonrası)

**İlke:** "Çözüldü" her cümle TANIMLI KAPSAMLA okunur (GOD_SSS_TIER_REHBERI
§7). Bu belge kalanları saklamaz, listeler. Ağırlıklı genel ~%94; MVP'ye
kalan ~4-6 puan (universalAllver dışsal; saf teknik ~3-5).

## 1. H4-2c — FULLUNPACK ÇALIŞTIRİLABİLİRLİĞİ (öncelik 1, ~1,5 puan)

`FULLUNPACK_v2.exe` .text farkı 53 bayt (%0,007) ama PE henüz YÜKLEYİCİDE
AÇILMAZ — .rdata meta-veri sıyırması (Y457) geri kurulmalı:

- [ ] DEBUG dizini + PDB RSDS kaydı yeniden-inşa (0xd8690, 244 B + 0xd98fc)
- [ ] TLS dizini taşımasının geri-yazımı (DD[9] → 0xd9148, 24 B)
- [ ] safe-SEH işleyici listesi (~109 .text işaretçisi, 0xd95f0, 436 B)
- [ ] .idata descriptor + hint/name tabloları yeniden yazımı — **isimler
      artık elimizde** (referanssız 262 girdi · OKV aşaması; Ö79 ile 4 örnekte)
- [ ] Kabul kriteri: çıktı PE yükleyicisinde açılır + bölümler malzemeleşmiş

## 2. K-KUYRUĞU %100 (konum 33+, ~0,5 puan)

- [ ] Kayıt-içi NUL-yapısı kısıtıyla kuyruk uzatmasının kesinleştirilmesi
      (tek belirsiz aile: 34+ karakter isimler — `_invalid_parameter_noinfo_noreturn`)
- [ ] MOB/SING/SING2 K'larının referansla doğrulanıp okv.yaml'a altın değer
      olarak işlenmesi (Ö79 devamı — referanssız üretim zaten çalışıyor)

## 3. DÜZ-E8 DEVİRT — kalan 53 bayt .text (H5, ~1 puan)

- [ ] 13 küçük bölge: push'suz VM girişlerinin serimi (L4-referanssız
      fonksiyon-devirt halkası) — emulatu.py + referanssız_envanter temeli hazır

## 4. MOB/SING/SING2 OKV BAĞLAMA ÖLÇÜMÜ (Ö79 devamı, ~0,5 puan)

- [ ] IMGUIM'deki %94,5 ölçümünün (Y459-Y466: deterministik okuma kestirimi
      → koçan↔T eşleme) diğer 3 örnekte koşulması — v477_8/9/10/12 betiklerinin
      yöntemi asama_okv.py'ye ölçüm modu olarak eklenmesi

## 5. SING2 .data ŞİFRELİ STRING TABLOSU (0x75c000+, ~0,5 puan)

- [ ] Kullanıcının .data:1075CD0E sorusu HÂLÂ AÇIK (dürüst kalem): %95,2
      <0x60 tek-parça şifreli tablo; Y66 isim-KDF eşleşmedi, 768 dönüşüm
      bataryası okunabilir çıktı vermedi → Y42-string-emülatör kampanyası

## 6. universalAllver — SÜRÜM EKSENİ (2/12, dışsal girdi, ~1 puan)

- [ ] 10 dış örnek (kullanıcı teslimi) × 12 aşama — motor değişmezleri hazır,
      profil sınıflaması hazır; bekleyen slot: knowledge/imzalar_v2.yaml

## 7. MOB/SING TAM FONKSİYON-DEVİRT (~2 puan)

- [ ] Tohum %100 + ad-bağlama tamam; kalan VM bölümlerinin serimi
      (İ6 serilerinin ötesinde) — "saatler" katmanının derin halkası

## 8. İZLEME-6 + λ=3,0 KAMPANYASI (arıza: süreçler oturum-dönüşümünde durur)

- [ ] s0/s1 restart (scripts/v460_b_kampanya_restart.sh — İ6 akışı, K9) —
      her oturum turunda ilerler; tam uzay 2.606 birim (~2-5 gün arka plan)
- [ ] Hit gelirse: `python3 Project.py izleme` hazır λ=3,0 komut bloğunu
      basar → TEK insan onayı → çalıştır (K10; otomatik restart YOK)
- [ ] Not: bu sandbox'ta ckpt'ler work/v393/ altında; izleme modülü
      monorepo köküne göre okur

## 9. ORİJİNAL DOSYA (dışsal, insan-oturumu)

- [ ] Metin2_Brasil_v23 tam set arşivde MD5'li (8 parça ~2,29 GB); otomatik
      cephe kapalı (Y453: 429 = sandbox egress katmanı, alan-adı düzeyi
      kalıcı) → insan oturumuyla indirme → çatlak-öncesi .UzA0 → SING
      app-check kapısı + Δk atfüzyonu kapanır (motor hazır: v415 replay)

## 10. PAKET DIŞI KALANLAR (arşivde yaşıyor, dürüst liste)

| Bileşen | Nerede | Neden pakette değil |
|---------|--------|---------------------|
| v373_diff.py (Unicorn emülatör harness'i) | monorepo scripts/ | Unicorn bağımlı (K11 stdlib-saf şartı); iz/koşu üretimi araç değil laboratuvar |
| v380_motor.py (saf-python yürüyüş motoru) | monorepo scripts/ | aynı — iz üretimi için; SEMANTİĞİ (14 düzeltme) vmp394/emulatu.py'da yaşıyor |
| SING 3-bayt kampanya tarayıcısı (v418_2c) | monorepo scripts/ | numpy bağımlı; İzleme-6 aracı pakette salt-okur raporlar (K9) |
| İçine-bakma kampanya çıktıları (lisans/menü/envanter) | out/v475/ + raporlar | analiz çıktısı, araç girdisi değil |
| MOB/SING runtime izleri (5-95M satır) | work/v393/ (402MB) | K1: taşınmaz; sha-parmak izleri raporlarda |

**Net durum:** statik unpack hattı (L0→L2.5) 4/4 örnekte TEK KOMUTLA tam;
L3 tohum + L4 referanslı kapalı + referanssız 5,5/6 halka; L5 kapsül TAM.
Kalan kütle yukarıdaki 10 başlıkta — hiçbiri bilgi kaybı değil, ölçülmemiş
veya dışsal-girdi bekleyen sınırlar.
