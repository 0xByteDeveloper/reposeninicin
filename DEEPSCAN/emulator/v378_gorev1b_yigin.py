#!/usr/bin/env python3
"""V378 Görev 1b: 291-döngünün YIĞIN girdileri + keylog yazar profili.
Döngü sınırlarını keylog'dan (yazar 0x10b77b24/0x10b77b3c) kesinleştir,
sonra yığın okuma/girdi akışını çıkar."""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
print(f"keylog: {len(kl)} kayıt, #{kl[0][0]:,}..#{kl[-1][0]:,}")

# keylog formatı: [insn, yazar_eip, yeni_ebx, esi, ebp] (kodu doğrula)
# 0x10b77b24 ve komşularını bul
hedef_yazarlar = {0x10b77b24, 0x10b77b33, 0x10b77b3c}
zar_records = [r for r in kl if r[1] in hedef_yazarlar or (0x10b77b00 <= r[1] <= 0x10b77b60)]
print(f"\n0x10b77b00-60 bölgesindeki yazarların kayıtları: {len(zar_records)}")
if zar_records:
    print(f"  aralık: #{zar_records[0][0]:,}..#{zar_records[-1][0]:,}")
    # yazar dağılımı
    yc = Counter(f"0x{r[1]:08x}" for r in zar_records)
    for y, n in yc.most_common(10):
        print(f"  yazar {y}: {n} kez")

# EBX'in 0xf3faa6e0'a İLK dönüş anı + öncesi/sonrası 30 kayıt
hedef = 0xf3faa6e0
ilk_idx = None
for i, r in enumerate(kl):
    if r[2] == hedef:
        ilk_idx = i; break
print(f"\nEBX=0x{hedef:08x} ilk kez keylog kaydı #{ilk_idx} (insn #{kl[ilk_idx][0]:,})")
print("\n=== DOĞUŞ ÖNCESİ 25 KAYIT ===")
for r in kl[max(0, ilk_idx-25):ilk_idx+3]:
    print(f"  #{r[0]:,}: yazar=0x{r[1]:08x} EBX←0x{r[2]:08x} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}")

# döngü penceresindeki TÜM yazarların profili (#128,058,000-#128,067,500)
LO, HI = 128058000, 128067500
pencere = [r for r in kl if LO <= r[0] <= HI]
print(f"\n=== DÖNGÜ PENCERESİ #{LO:,}..#{HI:,}: {len(pencere)} EBX değişimi ===")
yc = Counter(r[1] for r in pencere)
for y, n in yc.most_common(20):
    print(f"  yazar 0x{y:08x}: {n}")
# zaman dağılımı: ilk/son kayıt
print(f"  pencere içi ilk: #{pencere[0][0]:,} yazar 0x{pencere[0][1]:08x}")
print(f"  pencere içi son: #{pencere[-1][0]:,} yazar 0x{pencere[-1][1]:08x}")

# X deltaları (ardışık EBX farkları XOR) — en sık gelen deltalar
print("\n=== PENCEREDEKİ EN SIK 12 EBX DEĞERİ ===")
vc = Counter(f"0x{r[2]:08x}" for r in pencere)
for v, n in vc.most_common(12):
    print(f"  EBX={v}: {n} kez")
