#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1c: yürüyüş-deseni izleyici — verdict anahtar soyunun TAM kökeni.
Keylog'ta yürüyüş desenini tespit et (ESI küçük adımlar ±1/±4 + dword/bayt
xor dönüşümü) → yürüyüş segmentlerini zincirle → tohumun kaynağını bul."""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v400b_keylog.json'))

# ---- yürüyüş deseni tespiti ----
# ardışık kayıtlar arasında ESI farkı: -1 (bayt adımı) veya -4 (dword adımı)
# (aşağı-yürüyüş) ya da +1/+4 (yukarı-yürüyüş)
def esi_farki(a, b):
    d = b - a
    if d in (-1, -4, 1, 4):
        return d
    return None

# segment oluştur: ardışık keylog kayıtları ESI-farkı bağlantılıysa aynı segment
segments = []
cur = [kl[0]]
for i in range(1, len(kl)):
    d = esi_farki(kl[i-1][3], kl[i][3])
    if d is not None and (kl[i][0] - kl[i-1][0]) < 500:
        cur.append(kl[i])
    else:
        if len(cur) >= 8:
            segments.append(cur)
        cur = [kl[i]]
if len(cur) >= 8:
    segments.append(cur)

print(f"toplam {len(segments)} yürüyüş segmenti (≥8 kayıt, ESI ±1/±4)")
print("\n=== ZAMAN SIRASINDA SEGMENTLER (ilk 30) ===")
for s in segments[:30]:
    esi_lo, esi_hi = min(r[3] for r in s), max(r[3] for r in s)
    yon = '↓' if s[0][3] > s[-1][3] else '↑'
    print(f"  #{s[0][0]:>11,} → #{s[-1][0]:>11,}  ({len(s):>4} adım)  "
          f"ESI 0x{esi_lo:08x}-0x{esi_hi:08x} {yon}  "
          f"EBX 0x{s[0][2]:08x} → 0x{s[-1][2]:08x}")

print("\n=== SON 12 SEGMENT (zincir-başı öncesi) ===")
for s in segments[-12:]:
    esi_lo, esi_hi = min(r[3] for r in s), max(r[3] for r in s)
    yon = '↓' if s[0][3] > s[-1][3] else '↑'
    print(f"  #{s[0][0]:>11,} → #{s[-1][0]:>11,}  ({len(s):>4} adım)  "
          f"ESI 0x{esi_lo:08x}-0x{esi_hi:08x} {yon}  "
          f"EBX 0x{s[0][2]:08x} → 0x{s[-1][2]:08x}")

# ---- kritik segment: zincir-başına bağlanan ----
print("\n=== ZİNCİR-BAŞI SEGMENTİ DETAYI (0xefe87a30'u üreten) ===")
hedef_idx = None
for si, s in enumerate(segments):
    if any(abs(r[0] - 128_056_701) < 300 for r in s):
        hedef_idx = si
        break
if hedef_idx is not None:
    s = segments[hedef_idx]
    print(f"segment #{hedef_idx}: {len(s)} adım, #{s[0][0]:,} → #{s[-1][0]:,}")
    # ilk 15 adım
    for r in s[:15]:
        print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")
    print("    ...")
    for r in s[-6:]:
        print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")

# ---- zincir-başı segmentinden önceki segmentler (tohum zinciri) ----
if hedef_idx is not None and hedef_idx >= 1:
    print("\n=== TOHUM ZİNCİRİ (zincir-başı segmentinden geriye 4 segment) ===")
    for si in range(max(0, hedef_idx - 4), hedef_idx):
        s = segments[si]
        esi_lo, esi_hi = min(r[3] for r in s), max(r[3] for r in s)
        print(f"  seg#{si}: #{s[0][0]:>11,} → #{s[-1][0]:>11,}  ({len(s):>4} adım)  "
              f"ESI 0x{esi_lo:08x}-0x{esi_hi:08x}  EBX 0x{s[0][2]:08x} → 0x{s[-1][2]:08x}")
        for r in s[:4]:
            print(f"      #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")

# ---- segmentler arası EBX sürekliliği kontrolü: tohum değerleri ----
print("\n=== SEGMENT BAŞLANGIÇ EBX DEĞERLERİ (son 20 segment — tohum sıçramaları) ===")
for si in range(max(0, len(segments) - 20), len(segments)):
    s = segments[si]
    print(f"  seg#{si}: başlangıç EBX=0x{s[0][2]:08x}  (#{s[0][0]:,}, ESI=0x{s[0][3]:08x})")
