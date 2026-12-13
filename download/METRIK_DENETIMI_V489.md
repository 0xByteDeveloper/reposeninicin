# METRİK DENETİMİ — V489 (2026-12-13)

## Ölçülen (araç çıktısı — yeniden üretilebilir)
- Test: `pytest tests/` → **177 geçti + 1 atlandı + 6 alt-test** (206.43 sn) — yeşil
- S-kutusu saldırısı (`python3 scripts/v489_10_s_saldiri.py`):
  - sayfa: 152 · segment: 695 (V488'in penceresiyle: 70 tablo/500 segment üst kümesi)
  - S: 17 çift (9 kanıtlı + 7 aday) · karakter kapsamı: **5243/15625 = %33.6**
- ImHashStr portu doğrulaması (`scripts/v489_2_imhash_test.py`): **30/30 OK**
  (LUT varyantı zlib.crc32 ile bağımsız eşleşti; ### sıfırlama dahil)
- Kalkan V489 derleme: zig 0.14.1 (PyPI ziglang) `x86-windows-gnu` →
  kalkan_v489.dll 266752 B PE32 i386 (derleme temiz, 0 uyarı)
- VM/PC kanıt dosyaları (scripts/v489_kanit/):
  - kalkan_2348.log (10223 B — teshis koşusu), kalkan_1592.log, kalkan_2112.log,
    kalkan_4348.log, kalkan_896.log, kalkan_1816.log (Mobware)
  - havuz_tam_2348.bin 295496 B (72 sayfa — **%100 sıfır kanıtı**)
  - havuz_delta_1816.bin 127224 B + havuz_tam_1816.bin 135440 B (Mobware,
    **31 sayfa değişim = decryptor çalıştı**, 1868 ASCII string)
  - kalkan_taradi.txt (çökme anı kayıt dökümleri), imgui_pencere.txt
  - ss_mob489f_son.png
- Dış kaynak bütünlüğü: kozdbg.zip 277645 B · umvp.zip 253362575 B ·
  vmp_src.zip 21182531 B (üçü de indirildi, VMP kaynağı /tmp/vmpsrc'ta incelendi)

## Dürüstlük denetimi
- "Menüyü SS al" (x2): MENÜ GÖRÜNTÜLENEMEDİ — Singularity kök nedeni kanıtlandı
  (formatlayıcı NULL, oyun istemcisi yok; VMware PC'de kurulu değil: vm.count=0),
  Mobware Themida fast-fail (kancalar=kapali temiz modda bile öldü).
  18 V488 SS'si + ss_mob489f_son.png mevcut; menü içeriği YOK.
- "Stringleri çöz" (x1): KISMEN — %33.6 karakter kapsamı (V488: %23.2), S 17 çift;
  TAM çözüm menü-temelli decryptor'a bağımlı (havuz %100 sıfır kanıtıyla kesinleşti).
  'n'→0x33 (2231 oy) ve 'b'→0x15 (798 oy) ADAY — bağımsızlık sıkılaştırması gerekir.
- "Kapanmayı engelle" (x3): dokuz çıkış yolu park edildi; süreç yine öldü —
  teşhis modunda da ölüm sürdüğü için sistematik/istisna-kökenli olduğu KANITLANDI;
  yakalanamayan yol (fast-fail/direkt syscall) A15/A16 ile kapatılamadı (fs:[0xC0]
  bu sistemde geçiş değil — dürüst başarısızlık kaydı).
- A14 bahçe: 3-8 blok dikilebildi (işgal); tarama-bahçe eşleşmesi KANITLANAMADI.
- Mobware adayı kanıtları (Detours API adları) sadece çözülmüş .data dökümünden —
  bunlar Themida'nın değil DLL'İN kendi çözülmüş içeriği.

## Sürüm disiplini
- kalkan_v489.c: v488 tabanlı + A9-A16 (birleştirici: scripts/v489_1_birlestir.py)
- Deney zinciri: v489_3 (a) → düzeltme → v489_7 (e) → v489d (teshis) → v489_9 (f/Mobware)
- Her deneyin bat çıktısı + kalkan logu scripts/v489_kanit/ altında arşivlendi.
