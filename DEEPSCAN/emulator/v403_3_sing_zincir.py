#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-3: SING zincir yapısı — tohum + akış (MOB analojisi).
v401b keylog (#131.19M→#141.31M, 232K kayıt) + v402b REGRING ile:
  - SING zincir-yürüyüş segmentleri (ESI ±1/±4)
  - tohum: EBX←ESI (adres-tohum) anı
  - akış aralığı (tüketilen baytlar)
  - verdict öncesi anahtar evrimi"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'

kl = json.load(open(f'{WORK}/v379/v401b_keylog.json'))
print(f"v401b keylog: {len(kl)} kayıt #{kl[0][0]:,} → #{kl[-1][0]:,}")

# ---- yürüyüş segmentleri (tüm keylog) ----
def segmentler(kayitlar):
    segs, cur = [], [kayitlar[0]]
    for i in range(1, len(kayitlar)):
        d = kayitlar[i][3] - kayitlar[i-1][3]
        if d in (-1, -4, 1, 4) and kayitlar[i][0] - kayitlar[i-1][0] < 500:
            cur.append(kayitlar[i])
        else:
            if len(cur) >= 8:
                segs.append(cur)
            cur = [kayitlar[i]]
    if len(cur) >= 8:
        segs.append(cur)
    return segs

segs = segmentler(kl)
print(f"\n{len(segs)} yürüyüş segmenti")
print("\n=== SON 15 SEGMENT (verdict'e giden) ===")
for s in segs[-15:]:
    yon = '↑' if s[-1][3] > s[0][3] else '↓'
    print(f"  #{s[0][0]:>11,}→#{s[-1][0]:>11,} ({len(s):>4} adım) "
          f"ESI 0x{min(r[3] for r in s):08x}-0x{max(r[3] for r in s):08x} {yon} "
          f"EBX 0x{s[0][2]:08x}→0x{s[-1][2]:08x}")

# ---- adres-tohum araması: segment başında EBX==ESI ----
print("\n=== ADRES-TOHUM ANLARI (EBX←ESI, segment başı) ===")
tohumlar = []
for si, s in enumerate(segs):
    for r in s[:6]:
        if r[2] == r[3]:
            tohumlar.append((si, r))
            break
for si, r in tohumlar[-12:]:
    print(f"  seg#{si}: #{r[0]:,}  EBX=ESI=0x{r[2]:08x}  yazar 0x{r[1]:08x}  EBP=0x{r[4]:08x}")

# ---- verdict zinciri: son parça ----
# SING verdict dispatch #141,307,692-706; doğal k=0x8128c1fc @#141,307,690
print("\n=== VERDICT'A BAĞLANAN ZİNCİR (geriye iz) ===")
hedef = 0x8128c1fc
idx = None
for i in range(len(kl) - 1, -1, -1):
    if kl[i][2] == hedef and kl[i][0] >= 141_300_000:
        idx = i
        break
if idx:
    print(f"0x{hedef:08x} son görülme: #{kl[idx][0]:,} (yazar 0x{kl[idx][1]:08x}, ESI=0x{kl[idx][3]:08x})")
    print("  önceki 12 kayıt:")
    for j in range(max(0, idx - 12), idx + 3):
        r = kl[j]
        isaret = ' <<<' if j == idx else ''
        print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}  EBP=0x{r[4]:08x}{isaret}")

# ---- uzun faz sınırı: 4.117-iter hash döngüsü öncesi/sonrası ----
print("\n=== UZUN FAZ ÇEVRİSİ (#141,220,521 → #141,306,993) ===")
uzun = [r for r in kl if 141_215_000 <= r[0] <= 141_310_000]
print(f"  {len(uzun)} EBX değişimi")
for r in uzun[:6]:
    print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")
print("    ...")
for r in uzun[-8:]:
    print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")

# ---- SING akış-yürüyüşünün toplam kapsamı (verdict'a giden son 200K) ----
print("\n=== VERDICT ÖNCESİ 200K TALİMATTA AKIŞ YÜRÜYÜŞÜ ===")
son = [r for r in kl if r[0] >= 141_107_000]
print(f"  kayıt: {len(son)}")
esi_min = min(r[3] for r in son if r[3] > 0x10000000)
esi_max = max(r[3] for r in son if r[3] < 0x11000000)
print(f"  ESI görüntü-aralığı: 0x{esi_min:08x} - 0x{esi_max:08x}")

# yazar-EIP dağılımı (SING zincirinde hangi handler'lar çalışıyor)
c = Counter(r[1] for r in son)
print("  en sık 10 yazar-EIP:")
for e, n in c.most_common(10):
    print(f"    0x{e:08x}: {n}")
