#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1f: MOB tohum soyunun DERİN izi — akümülatör 0xc69fde07'nin kökeni.
Yazma ringinde ara → REGRING'de yazma anı → girdileri (imaj okuması mı?)."""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

sw = json.load(open(f'{WORK}/v378/v403a_son_yazma.json'))
rr = json.load(open(f'{WORK}/v378/v403a_regring.json'))
M = {r[0]: r for r in rr}

def ara(deger, maks=6):
    bul = [w for w in sw if int(w[3], 16) == deger]
    return bul[:maks]

# ---- akümülatör 0xc69fde07 kökeni ----
AKUM = 0xc69fde07
print(f"=== 0x{AKUM:08x} (akümülatör) yazmaları ===")
for w in ara(AKUM):
    print(f"  #{w[0]:>11,}  hedef 0x{int(w[1],16):08x}  yazar 0x{int(w[4],16):08x}")

# yazılardan REGRING kapsamındakilerin çevresini göster
for w in ara(AKUM, 3):
    n0 = w[0]
    if n0 not in M:
        continue
    print(f"\n--- #{n0:,} çevresi (yazar 0x{int(w[4],16):08x}) ---")
    for n in range(max(rr[0][0], n0 - 30), min(rr[-1][0], n0 + 4)):
        if n in M:
            r = M[n]
            g = r[3]
            isaret = '  ← YAZMA' if n == n0 else ''
            print(f"#{n:,} {r[1]:>10s}: {r[2]:28s} EAX=0x{g[0]:08x} ECX=0x{g[2]:08x} "
                  f"EDX=0x{g[3]:08x} EDI=0x{g[5]:08x}{isaret}")
    break  # ilk yeterli

# ---- işaretçi 0x106d4d51'nin kökeni ----
ISARETCI = 0x106d4d51
print(f"\n=== 0x{ISARETCI:08x} (işaretçi) yazmaları ===")
for w in ara(ISARETCI, 8):
    print(f"  #{w[0]:>11,}  hedef 0x{int(w[1],16):08x}  yazar 0x{int(w[4],16):08x}")

# ---- [0x106d4d51] imaj okuması img2 kanalında ----
img2 = json.load(open(f'{WORK}/v378/v403a_img2_okuma.json'))
print(f"\nimg2_okuma: {len(img2)} kayıt")
OKU = 0x106d4d51
hits = [r for r in img2 if int(r[1], 16) == OKU]
print(f"[0x{OKU:08x}] okumaları: {len(hits)}")
for r in hits[:6]:
    print(f"  #{r[0]:,}  değer 0x{int(r[3],16):08x}  eip 0x{int(r[4],16):08x}")

# ---- tohum penceresindeki TÜM imaj okumaları (son 2K talimat) ----
print("\n=== TOHUM ÖNCESİ SON 2K TALİMATTA İMAJ OKUMALARI ===")
son_img = [r for r in img2 if 128_054_000 <= r[0] <= 128_056_240]
print(f"  {len(son_img)} okuma — ilk 12:")
for r in son_img[:12]:
    print(f"  #{r[0]:,}  [0x{int(r[1],16):08x}] = 0x{int(r[3],16):08x}  eip 0x{int(r[4],16):08x}")

# ---- tohum penceresinde YIĞIN okumaları (yol baytları vs) ----
sr = json.load(open(f'{WORK}/v378/v403a_son_okuma.json'))
print(f"\nson_okuma: {len(sr)} kayıt")
# GMFNW-2'nin yazdığı yol tamponu: 0x2f6e1c-0x2f6f20 civarı (nSize=260)
# tohum penceresinde yığın okuması var mı?
stack_hits = [r for r in sr if 128_054_000 <= r[0] <= 128_056_240
              and 0x2f6000 <= int(r[1], 16) < 0x2f8000]
print(f"tohum penceresinde yığın okuması: {len(stack_hits)}")
for r in stack_hits[:15]:
    print(f"  #{r[0]:,}  [0x{int(r[1],16):08x}] = 0x{int(r[3],16):08x}  eip 0x{int(r[4],16):08x}")
