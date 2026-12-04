#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1g: tohum penceresinde YIĞIN okumalarının sınıflandırması.
GMFNW-2'nin yol tamponu (lpFilename ~0x2f7xxx, 260 bayt) tohum hesabında
okunuyor mu? Yoksa tüm yığın okumaları VM iş-listesi/yığını mı?"""
import json

WORK = '/home/z/my-project/work'
sr = json.load(open(f'{WORK}/v378/v403a_son_okuma.json'))
api = json.load(open(f'{WORK}/v378/v403a_api_insn.json'))

# GMFNW çağrıları ve tampon adresleri
print("=== GMFNW ÇAĞRILARI (v403a) ===")
buf_adresler = []
for a in api:
    if a[1] == 'GetModuleFileNameW':
        lp = a[3][1]
        ns = a[3][2]
        buf_adresler.append((lp, lp + min(ns, 512)))
        print(f"  #{a[0]:,}  lpFilename=0x{lp:08x}  nSize={ns}")

# tohum penceresi: #128,053,000-128,056,240 (seed doğumu #128,055,313 + tüketim #128,056,228)
print("\n=== TOHUM PENCERESİ YIĞIN OKUMALARI ===")
LO, HI = 128_053_000, 128_056_240
hits = []
for r in sr:
    if not (LO <= r[0] <= HI):
        continue
    try:
        adr = int(r[1], 16)
        val = int(r[3], 16) if len(r) > 3 and not isinstance(r[3], int) else r[3]
        eip = r[4] if len(r) > 4 else r[-1]
        eip = int(eip, 16) if isinstance(eip, str) else eip
    except (ValueError, IndexError):
        continue
    if 0x2f6000 <= adr < 0x2f8000:
        hits.append((r[0], adr, val, eip))

print(f"  {len(hits)} yığın okuması")
yol_oku = [h for h in hits if any(lo <= h[1] < hi for lo, hi in buf_adresler)]
print(f"  yol tamponundan: {len(yol_oku)}")
for h in yol_oku[:10]:
    print(f"    #{h[0]:,}  [0x{h[1]:08x}] = 0x{h[2]:08x}")

# yol tamponu OKUMALARI — TÜM KOŞU boyunca ne zaman okundu?
print("\n=== YOL TAMPONU OKUMA ZAMAN ÇİZELGESİ (tüm koşu) ===")
tum_yol = []
for r in sr:
    try:
        adr = int(r[1], 16)
        val = int(r[3], 16) if len(r) > 3 and not isinstance(r[3], int) else r[3]
    except (ValueError, IndexError):
        continue
    if any(lo <= adr < hi for lo, hi in buf_adresler):
        tum_yol.append((r[0], adr, val))
print(f"  toplam {len(tum_yol)} okuma")
# fazlara ayır
fazlar = [(0, 120_550_965, 'GMFNW-1 öncesi'), (120_550_965, 127_477_355, 'GMFNW-1→2'),
          (127_477_355, 128_042_713, 'GMFNW-2→GWOI'), (128_042_713, 128_056_240, 'GWOI→tohum'),
          (128_056_240, 999_999_999, 'tohum-sonrası')]
for lo, hi, ad in fazlar:
    k = [x for x in tum_yol if lo <= x[0] < hi]
    print(f"  {ad:18s}: {len(k):>6} okuma")
    for x in k[:4]:
        print(f"      #{x[0]:,}  [0x{x[1]:08x}] = 0x{x[2]:08x}")

# GMFNW çağrılarının KENDİ argüman okumaları dışında, tampona ilk dokunuş:
if tum_yol:
    ilk = tum_yol[0]
    print(f"\n  ilk yol-tamponu okuması: #{ilk[0]:,} [0x{ilk[1]:08x}] = 0x{ilk[2]:08x}")
