# Regresyon Test Planı

## 1. Fixture Setleri (tests/fixtures/)

| Fixture | Kaynak | Kullanım |
|---|---|---|
| metin2-mobware-v3.dll (orijinal) | MVPALGORITHM repo | canlı/bütünlük testleri |
| mobware…UNPACKED.dll | teslimatlarda mevcut | bayt-karşılaştırma referansı |
| Singularity_final.dll (+9.66MB varyant) | MVPALGORITHM / sandbox | SING yolu |
| SING2, IMGUIM_paketli, IMGUIM_orijinal | TEK_PROJE/work | matris 5/5 |
| test641.vmp.exe (40MB) | sandbox | büyük girdi performans |
| Test_64 MovePlayer oracle | sohbet kaydı (disassembly) | devirt semantik referansı |

## 2. Katman Testleri (her biri Python'daki karşılığıyla eşleşir)

**Unit (Python 163 test'in karşılıkları):**
- pe: başlık/bölüm/RVA çözümleme
- tespit: PACKER_INFO imzası, RSZ=0 kalıbı, ilk-bayt (E9/CC/00)
- lzma: 4-5 akış tespiti, anahtar türetimi (0x7114E936, 0x8083A827, 0xE3AEAD25)
- oep: 0x13B0/0x13F0 yakalama
- crc: ROL7 tablo, seed 0x66d152a1, 4/4 kayıt
- Δk: MOB 0x8a231d78→0x79d9bb98, SING 0x862a063d→0x0702c7c1

**Integration (uçtan uca statik):**
- unpack boru hattı → UNPACKED çıktısı, mevcut Python çıktısıyla **bayt-özdeş** (golden diff).

**Regression (V-iddia kanıtlarının otomatik tekrarı):**
- R1: matris 5/5 teşhis (`Project.py matris` eşdeğeri)
- R2: emulator k4 koşusu — EBX evrimi 0xf3faa6e0→0x79d9bb98, ≥128M talimat, "File corrupted" tetiklenmez
- R3: emulator s4 koşusu — NtRaiseHardError tetiklenmez
- R4: CRC tablo yeniden-kodlama — 4/4 kayıt + SHA doğrulaması
- R5: 2-bayt header yaması tespiti — "File corrupted" ÇIKMALI (negatif test: bütünlük çalışıyor kanıtı)
- R6: kalkan DLL — GSFT-RSMB=0, NQSI-76=0 (Windows/VMware gerekli; işaretli-atlanabilir)

## 3. Kabul Kriterleri (A/B/C disiplini)

- Kod merge edilmesi için: unit+integration yeşil.
- "Çözüldü" diyebilmesi için: ilgili regression koşusu yeşil + kanıt dosyası (log/SS) `reports/`'a kayıtlı + commit SHA referanslı.
- **Bileşen yüzdesi raporlanırken toplam skor ayrıca yazılır** (Ç2'deki çelişkinin önlemi).
- Her ortam değişikliğinde (sandbox↔VMware↔fiziksel) R2-R6 yeniden koşulur.

## 4. CI Düzeni

- her commit: unit + integration
- her gece: regression (emulator koşuları uzun sürer)
- haftalık: dublikat kontrolü + fixture SHA doğrulaması
