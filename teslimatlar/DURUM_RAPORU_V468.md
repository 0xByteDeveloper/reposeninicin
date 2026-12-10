# DURUM RAPORU — V468 (2026-12-10) — UNPACKER ARAÇLAŞTIRMASI: vmp394 v0.1.0 + DEV PROJECT GUIDE

## Yönetim Devri ve 15 Kararın Kilidi
Kullanıcı tüm mimari kararları araca bıraktı ("sen karar ver"); 15 karar
gerekçeleriyle **DEV_PROJECT_GUIDE.md §2**'de kilitlendi: monorepo · ana+detay
rehber · MD+YAML bilgi tabanı · tohumlu kapsam · tek komut CLI · salt-okur ·
altın+fikstür testleri · zincirli kanıt izi · izleme ayrı aksın · yarı-oto λ ·
stdlib saf · semver+V · karma hata modu · çift çıktı (PE+manifest) · aşamalı
teslim.

## Turun Kanıtlanmış Başlıkları

### 1) KEŞİF: 5-ADIM REÇETENİN TAM CANLI DOĞRULAMASI (V468-0a..0d)
- **PACKER_INFO Src = RVA uzayı** (her iki dosyada tablo bulundu: MOB
  @0x22f86c, SING @0x255789 — Y16'daki Src tanımı netleştirildi);
- LZMA decode: MOB+SING 8 akış — **tamamı altın bölüm boyutlarıyla birebir**
  (1.088.512/161.792/125.440/4.177.920 · 544.768/862.720/375.296/3.467.776 B);
- **Tam akış eşitliği 8/8 TRUE** (bayt-bayt, tüm uzunluk);
- Başlık difi: packed→altın yalnız **8 alan** değişir → malzemeleştirme
  kuralı çözüldü (RSZ=akış uzunluğu · sıralı append · EP dokunulmaz).

### 2) ARAÇ: vmp394 v0.1.0 — 27/27 TEST YEŞİL
- `python3 -m vmp394 unpack <dosya>` → teşhis → LZMA → malzemeleştirme →
  import → OEP → manifest (kanıt izli) + unpacked.exe;
- **ALTIN SONUÇ: MOB ve SING yeniden-inşası sha256 ALTINLA BAYT-ÖZDEŞ**
  (4bbc8e5c… / a5f7a7bf…) — "dakikalar" katmanı bayt düzeyinde kanıtlandı;
- Tespit 7/7 (V467 devamlılığı); OEP 32/32 ×2; sbiedll/ntdll tespiti;
  SING .UzA1 IAT dword raporu;
- Güvenlik: girdiye tek bayt dokunulmaz, out/<sha256>/ kum havuzu, 512MB
  decode üst sınırı, katı hata raporu (ne/nerede/neden).

### 3) YENİ BİLİMSEL BULGULAR (Ö13-Ö15)
- **DllMain prologu İKİ varyant:** MOB `83 6D` (sub) / SING `83 7D` (cmp) →
  maskeli desen `55 8B EC 83 ?? 0C 01 75`; MOB taramasında 2 aday (0x9EB0 ✓ +
  0xCF901) → çoklu-aday + aile-bilinen-değer protokolü gerekliliği KANITLEDİ;
- **Y17 çapa hatası:** şifreli metin düz-metin baytıyla aranamaz
  (enc[0]=pt[0]^key[0]) — tam ofset taraması zorunlu (keşif turündeki "ham
  dosyada bulunamadı" sonucumun gerçek nedeni: hatalı çapa, tablo konumu değil);
- **Y17 kısa-kayıt belirsizliği (yeni teorem):** tüm kayıtlar <24 bayt ise
  key[1]'in altı biti temelden belirsizdir — rotl32 LSB penceresi j=24'e kadar
  bits 8-13'e ulaşamaz; eşdeğer key sınıfı tabloyu ÖZDEŞ çözer; ≥25 baytlık
  tek kayıt belirsizliği kaldırır. Zincir-filtre (V334) 3-dilimde zorunlu.

### 4) PROJE YAPISI (monorepo, 15 karar)
```
DEV_PROJECT_GUIDE.md  CHANGELOG.md
doc/        BL_01_LZMA · BL_02_Bolumler · BL_03_Import_IAT · BL_04_OEP · BL_05_Tespit
knowledge/  imzalar · lzma · bolumler · import · oep · altin  (mini-YAML, sıfır bağımlılık)
vmp394/     pe32 · kb · asama_tespit · asama_lzma · asama_bolum · asama_import ·
            asama_oep · manifest · cli  (python3 -m vmp394)
tests/      test_altin · test_tespit · test_fikstur · test_kb  (27 test)
+ mevcut download/ (V-rapor arşivi) · scripts/ (V-betikleri) · work/ (ikililer)
```

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0** · SING **100,0** · GENEL **%99,3** · kampanya %16,7 · çatlak yok.
Seriler korundu + yeniler: **altın bayt-özdeşlik 2/2 · test 27/27 · reçete
canlı 8/8 akış**.

## Canlı
- kampanya SING: izleme-5 ölçümünde s0 427/1303 (ağır birim) · λ=0,50 ·
  P(0)=%60,5 · hit 0 — izleme-6 protokolü rehberde (K9: ayrı aksın);
- hit gelirse yarı-oto λ=3,0 (K10): rapor + hazır komut + tek onay.

## Sırada (V469+ — rehber §6 yol haritası)
- **B (V469):** devirt TOHUM raporu — dispatch-site taraması (MOB 2.822 /
  SING 2.106 siteye %±5 yakınsama), VIP=RETADDR+1 işaretler, DFG L1/L2
  sözlük eşleşme oranı → "saatler" katmanına girdi listesi;
- **C (V470):** karşı-üretim kapsülü (yamalı motorla bilinen-ayarlı test
  dosyaları → regresyon havuzu, Y25 kapalı döngü);
- **D (V471):** sürüm matrisi (3.5.1-3.9.4, 12 resmî örnek);
- **E (V472):** BL_06-08 belgeleri (devirt/mutation/ULTRA yöntem kataloğu).

## Teslimatlar
DEV_PROJECT_GUIDE.md (repo kökü) · CHANGELOG.md · doc/×5 · knowledge/×6 ·
vmp394/×10 modül · tests/×5 · DURUM_RAPORU_V468.md — tek commit.

---
*Kullanım: `cd /home/z/my-project && python3 -m vmp394 unpack work/binaries/metin2-mobware-v3.dll`
→ out/<sha256>/unpacked.exe + manifest.json + rapor.txt (ALTIN: sha256 BİREBİR ✓)*
