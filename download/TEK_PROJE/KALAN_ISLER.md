# KALAN İŞLER — Dürüst Envanter (V481 sonrası)

**İlke:** "Çözüldü" her cümle TANIMLI KAPSAMLA okunur (GOD_SSS_TIER_REHBERI
§7). Bu belge kalanları saklamaz, listeler. Ağırlıklı genel ~%96;
MVP'ye kalan ~2-3 saf teknik puan (universalAllver dışsal).

## 0. .DATA STRING ŞİFRESİ (V487 · İş-1 — model düzeltmesi uygulandı)

**Model KANITLANDI (V485) ve DÜZELTİLDİ (V487):** `havuz[i] = F(düzmetin[i])`
— mono-F tek-alfabetik ikame. V481'in `S ⊕ CYCLE[(i+φ)%8]` modeli V485'te
ÇÜRÜTÜLDÜ (Δ20/Δ194/Δ30 bayt-tekrarları 8'in katı değil; '14 06 2b 01' 8
hizanın tümünde). F 18/74 kanıtlı çift (Tohum-A 'Name: %s', 'DriveName',
'generic', '3.11.3'). `--stage strings` v2 entegre (v0.9.0, 17 yeni test).
Kalan:

- [ ] **F-tamamlama (~20 giriş)** — ?sName×16 / ri?s×9 / ??e :?ea?s×6
      satırları muhtemelen çok-dil menü tablosu (.rdata'da en/fr/de/it/pt/
      ru/nl/ar kodları var); satır-satır şablon çözümü (F_ogren hazır)
- [ ] **Oyun-içi döküm** — menü inşası havuzu yerinde çözer; F'yi tek
      geçişte tamamlar (V487 panel + imza-bahçesi zinciri bunu hedefler)
- [x] ~~S-tamamlama (V481 planı)~~ — model değişti; F planına dönüştü

## 1. H4-2c — FULLUNPACK ÇALIŞTIRILABİLİRLİĞİ (öncelik 1 · dilim-1 ✅ V479)

**Dilim-1 TAMAM (V479, asama_idata.py):** .idata descriptor + hint/name +
OFT + IAT yeniden-inşası (163/168 referanssız · 168/168 kabul %100) · TLS
dizisi (Y471) · LoadConfig çerez düzeltmesi (Y472) · DD[6]=0 dürüst
sıfırlama · DD[1]/DD[12] yönlendirme. FULLUNPACK_v3 üretildi; v2
bayt-özdeşliği korunur. Kalan:

- [ ] **Gerçek Windows yükleyicisi testi** — sandbox'ta Windows yok:
      v3'ü insan oturumunda çift tıklayıp açılış/çalışma gözlemi (tek
      onaylık iş; kabul: işlem başlar + ImGui pencere çıkmalı)
- [x] **V480 Y474 (yöntem-kapandı):** 5 boşluk isminin referanssız
      türetme yöntemi TANIMLANDI ve kanıtlandı — çağrı-bağlam semantiği:
      _wassert (UTF-16 ImGui assert stringleri: 'DrawList ==
      &DrawListInst', imgui_sdk yolu) · _purecall (.rdata vftable
      işaretçisi @0x4b9f84) · fclose (fflush→fclose aynı-FILE* ikilisi)
      kanıtlı; TranslateMessage/__std_terminate sözlük-kanıtlı.
      OFT şifresi VM-kilitli (per-koçan) — Y474 bu kilidi aşar.
      Kalan: asama_idata'ya otomatik entegrasyon (~0,2 puan)
- [ ] .rsrc farkı (Ö34 — VMP kaynakları yeniden kurar; yüklemeyi
      engellemez, ikon/versiyon bilgisi kaybı)
- [ ] DEBUG/PDB içeriği: derleme arte-faktı — referanssız geri
      getirilemez (DD[6]=0 ile dürüst kapatıldı)
- [ ] H4-2c dilim-2: MOB/SING/SING2 profilleri `.idata` bölüm adı
      taşımıyor — import bölümlerinin profil-bazlı keşfi

## 2. K-KUYRUĞU %100 (V479: büyük ölçüde KAPANDI · ~0,2 puan kaldı)

- [x] Y467 sözlük-düzeltmesi: K[33]/K[34] 4'er oyla düzeltildi; K 35→43
      bayt; _invalid_parameter_noinfo_noreturn +
      _register_thread_local_exe_atexit_callback çözüldü (V479)
- [ ] Kalan 5 boşluk ismi (Yukarıdaki 1. maddeyle aynı kök: .idata
      isim-tablosu şifresi) — MOB/SING/SING2 K'larının okv.yaml'a altın
      işlenmesi (Ö79 devamı)

## 3. DÜZ-E8 DEVİRT — kalan 53 bayt .text (H5, ~1 puan)

- [ ] 13 küçük bölge: push'suz VM girişlerinin serimi (L4-referanssız
      fonksiyon-devirt halkası) — emulatu.py + referanssız_envanter temeli hazır

## 4. MOB/SING/SING2 OKV BAĞLAMA ÖLÇÜMÜ (Ö79 devamı, ~0,5 puan)

- [ ] IMGUIM'deki %94,5 ölçümünün (Y459-Y466) diğer 3 örnekte koşulması —
      v477_8/9/10/12 betiklerinin yöntemi asama_okv.py'ye ölçüm modu
      olarak eklenmesi

## 5. SING/SING2 .data ŞİFRELİ STRING TABLOLARI (~0,5 puan → V480 büyük ilerleme)

- [x] **V480 (yapı çözüldü):** Singularity.vmp.UNPACKED.dll .data'sında
      70 menü/config tablosu keşfedildi (01-xx-00 imza + ofset dizisi +
      havuz); 0x01=ayraç; 8-bayt anahtar döngüsü 32 16 14 06 22 26 34 36
      (dolgu koşularında faz-kanıtlı); tam menü sözlüğü .rdata'dan düzmetin
      çıkarıldı (Metin2 hilesi: Wall Hack · Wait Damage · Extrapolate ·
      Clone…); anahtar türetmesi VM bölümünde (tam çözüm VM RE gerektirir).
      Teslimler: SIFRELI_STRINGLER_SINGULARITY.md + STRING_SIFRE_COZUM_ANALIZI.md
- [ ] 0x1075CD0E bölgesi (KALAN_ISLER §5 eski madde): %95,2 <0x60 tek-parça
      şifreli tablo; `fe` ayraçlı farklı şema — V480'de tarandı, tablo
      imzası taşımıyor; Y42-string-emülatör kampanyası sürer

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
L3 tohum + L4 referanslı kapalı + referanssız 5,5/6 halka; L5 kapsül TAM;
**H4-2c dilim-1: .idata+TLS+çerez yeniden-inşası TAM (v3 — %100 kabul)**.
Kalan kütle yukarıdaki 10 başlıkta — hiçbiri bilgi kaybı değil, ölçülmemiş
veya dışsal-girdi bekleyen sınırlar.

## V485 (2026-12-13)
- [x] String şifresi MODELİ: tek-alfabetik ikame kanıtlandı (V481 S-modeli çürütüldü)
- [x] .data başlangıç tablosu: ASLR rebase (delta=taban>>16) — çözüldü, şifre değil
- [x] Koşu-zamanı anlık-görüntü araçları (dump_host/dump_host2) + 4 canlı koşu
- [x] V-Rapor tam taraması (154 rapor) + katmanlı-algılama doğrulaması
- [ ] **F tablosu** (kullanıcı 15'in tam düzmetini) — yol: oyun-içi döküm / kriptogram
- [ ] İş-3 devirt derinleşmesi (RVAlar hazır)
- [ ] offs (sayfa ofset-dizisi) işlevi

## V486 (2026-12-13)
- [x] F tablosu: 18 kanıtlı çift (Name: %s, DriveName, generic, 3.11.3 imzaları)
- [x] kalkan cikis_guard modu + kalkan-önce enjeksiyon sırası kanıtı (VMP yükleme bozulmadan)
- [x] D3D panel koşuları (kal8/9/10) — havuzların oyun-dışı çözülmediği + +0x75361 VEH'i aşıyor
- [ ] F kalanı (~20): ?sName, ri?s, ??e :?ea?s, ??D?%? — çok-dil tablosu / oyun-içi döküm
- [ ] VEH +0x75361 sessiz-ölüm nedeni (çifte-hata şüphesi)
