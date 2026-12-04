#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1k: GMFNW-2 dönüşünün (29) VM akışında izini sürme.
#127,477,386'da EDX'e okundu → sonraki talimatlarda 29 ne oluyor?
Bir sayaç mı? bir ofset mi? anahtara mı karışıyor?"""
import json

rr = json.load(open('/home/z/my-project/work/v378/v403a_regring.json'))
M = {r[0]: r for r in rr}

print("=== 29'UN İZİ (GMFNW-2 dönüşü, #127,477,386 sonrası 80 talimat) ===")
for n in range(127_477_386, 127_477_470):
    if n in M:
        r = M[n]
        g = r[3]
        isaret = ''
        # 29'u taşıyan yazmaçları işaretle
        for i, v in enumerate(g[:4]):
            if v in (29, 0x1d):
                isaret += f' [reg{i}=29!]'
        print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} "
              f"ECX=0x{g[2]:08x} EDX=0x{g[3]:08x} ESI=0x{g[4]:08x}{isaret}")

# GPWS dönüşü (1) izi
print("\n=== GPWS DÖNÜŞÜ (1) İZİ (#128,029,240 sonrası 40) ===")
for n in range(128_029_240, 128_029_285):
    if n in M:
        r = M[n]
        g = r[3]
        isaret = ''
        for i, v in enumerate(g[:4]):
            if v == 1:
                isaret += f' [reg{i}=1!]'
        print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} "
              f"ECX=0x{g[2]:08x} EDX=0x{g[3]:08x}{isaret}")
