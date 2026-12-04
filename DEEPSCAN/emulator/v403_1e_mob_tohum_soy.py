#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1e: MOB TOHUM-SOYU — v403a REGRING + yazma ring analizi.
Zincir tohumu 0x10615fe0'ı iş-listesine YAZAN kod + hesabın girdileri.
Ayrıca: REGRING ile [F2] şablon-imleci hesabının tam izi."""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

# ---- 1) yazma ringinde 0x10615fe0 yazmaları ----
sw = json.load(open(f'{WORK}/v378/v403a_son_yazma.json'))
print(f"son_yazma: {len(sw)} kayıt  #{sw[0][0]:,} → #{sw[-1][0]:,}")
TOHUM = 0x10615fe0
yazanlar = [w for w in sw if int(w[3], 16) == TOHUM]
print(f"0x{TOHUM:08x} değeri {len(yazanlar)} kez yazılmış:")
for w in yazanlar:
    print(f"  #{w[0]:>11,}  hedef 0x{int(w[1],16):08x}  boyut {w[2]}  yazar 0x{int(w[4],16):08x}")

# ---- 2) ilk yazanın REGRING izi ----
rr = json.load(open(f'{WORK}/v378/v403a_regring.json'))
print(f"\nREGRING: {len(rr)} kayıt #{rr[0][0]:,} → #{rr[-1][0]:,}")
M = {r[0]: r for r in rr}

if yazanlar:
    ilk = yazanlar[0]
    n0, eip0 = ilk[0], int(ilk[4], 16)
    print(f"\n=== İLK YAZMA ÇEVRİSİ #{n0:,} (yazar 0x{eip0:08x}) ===")
    for n in range(max(rr[0][0], n0 - 45), min(rr[-1][0], n0 + 8)):
        if n in M:
            r = M[n]
            g = r[3]
            isaret = '  ← YAZMA' if n == n0 else ''
            print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} "
                  f"ECX=0x{g[2]:08x} EDX=0x{g[3]:08x} ESI=0x{g[4]:08x} EDI=0x{g[5]:08x} "
                  f"EBP=0x{g[6]:08x}{isaret}")

# ---- 3) zincir tohum anı (#128,056,235 mov ebx,esi) öncesi iş-listesi okuması ----
print("\n=== TOHUM ANI ÇEVRİSİ (#128,056,210-240) ===")
for n in range(141_056_210 % 1 + 128_056_210, 128_056_242):
    if n in M:
        r = M[n]
        g = r[3]
        isaret = '  ← mov ebx,esi (TOHUM)' if n == 128_056_235 else ''
        print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EDX=0x{g[3]:08x} ESI=0x{g[4]:08x} "
              f"EDI=0x{g[5]:08x}{isaret}")
