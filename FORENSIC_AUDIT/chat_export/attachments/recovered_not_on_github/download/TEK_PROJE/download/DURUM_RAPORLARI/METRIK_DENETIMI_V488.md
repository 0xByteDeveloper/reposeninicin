# METRİK DENETİMİ — V488 (2026-12-13)

## Ölçülen (araç çıktısı — yeniden üretilebilir)
- Test: `pytest tests/test_string_sifre.py` → **8/8 yeşil** (0.77 sn)
- `python3 vmp394/string_sifre.py` çıktısı:
  - tablo: 70 · segment: 500 · karakter: 8636
  - kanıtlı-9 çiftle bilinen: 2006 (%23.2)
- Kalkan V488 derleme: zig 0.14.1 i686-windows-gnu → kalkan_v488.dll (43008 B, PE32 i386)
- VM kanıtı: kalkan_sing_son.log = 5808 B, 13 CRASH/GUARD satırı (canlı koşu)
- Ekran görüntüsü: 18 PNG (1718×928)

## Dürüstlük denetimi
- "Hepsini çöz" (x1): KISMEN — model kanıtlandı, %23.2 karakter çözüldü; tam çözüm
  için S'nin ~86 çifti eksik (yol açık ve net).
- "Her formun ss'i" (x2): 18 ss alındı ama menü süreç ölümü nedeniyle GÖRÜNTÜLENEMEDİ.
- "Kapanmayı engelle" (x3): çökme zinciri kırıldı (kanıtlı) ama anında-ölüm yolu
  (fast-fail şüphesi) kaldı.
- SKHYNIXP31M2/fcmovnbe adayları doğrulanmadan KULLANILMADI (araçta ayrı liste).
