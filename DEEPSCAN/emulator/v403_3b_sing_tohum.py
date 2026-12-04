#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-3b: SING tohum mekanizması — #141,198,249 (EBX=ESI=0x1070e1ff) öncesi.
MOB analojisi: iş-listesi okuması (mov edx,[edi]; mov esi,edx; mov ebx,esi)?"""
import json

rr = json.load(open('/home/z/my-project/work/v379/v402b_regring.json'))
TOHUM = 141_198_249
pencere = [r for r in rr if TOHUM - 60 <= r[0] <= TOHUM + 40]
print(f"tohum çevresi #{pencere[0][0]:,} → #{pencere[-1][0]:,}:\n")
for r in pencere:
    g = r[3]
    isaret = '  ← TOHUM' if r[0] == TOHUM else ''
    print(f"#{r[0]:,} {r[1]:>10s}: {r[2]:32s} "
          f"EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} ECX=0x{g[2]:08x} EDX=0x{g[3]:08x} "
          f"ESI=0x{g[4]:08x} EDI=0x{g[5]:08x}{isaret}")
