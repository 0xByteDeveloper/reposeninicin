# Kaynak Kod Kopyası (Duplicate) Analizi

**Veri:** `source_code_inventory.csv` (1333 kaynak dosya: .py/.c/.cpp/.h/.sh/.asm), sha256 bazlı karşılaştırma.

## Özet Rakamlar

| Metrik | Değer |
|---|---|
| Toplam kaynak dosya | **1333** |
| Birebir aynı içerikli kopya (aynı sha256) | **72 dosya / 35 grup** |
| Aynı isimde farklı içerik (sürüm parçalanması) | **82 dosya / 37 isim** |
| Kaynak dosya dağılımı | betikler 446 · DEEPSCAN 432 · scripts 124 · v4xx klasörleri ~200 · TEK_PROJE 35 |

## En Çarpıcı Kopya Grupları (kanıt: `duplicate_source_raw.txt`)

### 1. vmp394 motoru İKİ TAM KOYADAKİ (kanıtlanmış çift-yaşam)
`TEK_PROJE/vmp394/` altındaki **18 modülün tamamı** (asama_tespit, asama_lzma, asama_bolum, asama_import, asama_oep, asama_tohum, asama_devirt, asama_okv, asama_idata, asama_surum, pe32, x86mini, emulatu, kb, cli, izleme, uretici, manifest, __init__, __main__) kök `vmp394/` ile **birebir aynı sha256**.

**Sonuç:** "TEK PROJE" kurulduğunda motor kopyalanmış; iki ağaç paralel yaşamış. Hangisinin kanonik olduğu tanımlanmamış.

### 2. v373_diff.py — 7 AYRI KOYA
7 kopya (v40x anlık görüntü klasörleri + DEEPSCAN). Aynı aracın her turda yeni klasöre kopyalanmasının somut kanıtı.

### 3. Diğer çoklu kopyalar
- `vmp394_tespitci.py` ×3 (kök, teslimatlar/, TEK_PROJE/download/)
- `cli.py`, `__init__.py` ×3; `v380_motor.py`, `x86mini.py`, `uretici.py` ×2
- `test_*.py` test dosyaları ×2 (tests/ ↔ TEK_PROJE/tests/)
- `v439/v440/v441_5a_indirme_dongusu.sh` — 3 "sürüm" betik dosyası **içerik olarak birebir aynı** (sürüm numarası değişmiş, kod değişmemiş → sahte sürümleme örneği)

## Aynı Özelliğin Bağımsız Implementasyonları (isim benzerliği + içerik farkı)

Sürüm numaralı betik aileleri, aynı işlevin yeniden yazılmış varyantlarıdır (envanterden örnekler):
- **LZMA/akış çözücü ailesi:** `scripts/` içinde `v367_kzincir.py` (56 KB), v4xx LZMA betikleri, TEK_PROJE `asama_lzma.py` — aynı sorun, üç kuşak implementasyon.
- **CRC/bütünlük ailesi:** `v373_diff.py` (7 kopya), `v377*`, `v378*` REGPATCH betikleri, `koz_crc_kesif.py` (V525 KozCRC portu), TEK_PROJE `asama_okv.py` — verdict/CRC problemi en az 4 kuşak çözülmüş, kanonik olan yok.
- **Kalkan (shield) ailesi:** `kalkan_v529.c/.dll`, `v529b`, `v529c` + `kalkan_inject.c`, `kalkan_test.c` — yalnızca sandbox'ta, repoda hiç.
- **Host ailesi:** `mwh_v493…v495` + `hostx` — yalnızca sandbox'ta.

## Sonuç

"Her raporun kendi kaynak koduna sahip olması" iddiası **doğrulandı**: aynı özellikler (tespit, LZMA, CRC, devirt, kalkan, host) 3-7 bağımsız varyant olarak mevcut; birebir kopya 72, isim-kopyası 82 dosya. Tek kanonik ağaç YOK; TEK_PROJE bunu kurmak için atılmış ama 10.12'de terk edilmiş bir girişimdir.
