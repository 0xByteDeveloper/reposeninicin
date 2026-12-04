#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-3c: SING tohum DEĞERİNİN doğuşu — #141,197,208 (yazar 0x105d0a39).
0x1070e1ff nereden geliyor? Hesabın girdileri: dosya? yığın? API?"""
import json

rr = json.load(open('/home/z/my-project/work/v379/v402b_regring.json'))
M = {r[0]: r for r in rr}

# yazma anı çevresi
print("=== 0x105d0a39 YAZAR ÇEVRİSİ (#141,197,208) ===")
for n in range(141_197_150, 141_197_260):
    if n in M:
        r = M[n]
        g = r[3]
        print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} "
              f"ECX=0x{g[2]:08x} EDX=0x{g[3]:08x} ESI=0x{g[4]:08x} EDI=0x{g[5]:08x} EBP=0x{g[6]:08x}")
