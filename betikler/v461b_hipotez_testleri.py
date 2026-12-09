#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461b: #1/#11 hipotez testleri — bit-düzeyi doğrudan denemeler."""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v461_acik_kanallar.json'))
k1 = d['kanal_1']['dizi']
k11 = d['kanal_11']['dizi']
mes = json.load(open(f'{W}/v445u1_ozet.json'))['olay_metin'][:len(k11)]
CH = [ord(c) for c in mes]
print('mesaj ilk 40:', repr(mes[:40]))

# --- #11 hipotezleri ---
H = {}
H['H1: 0x83|(c&0x14)'] = sum(1 for a, c in zip(k11, CH)
                              if a == (0x83 | (c & 0x14)))
H['H2: 0x83|(c&0x10)|(c&0x4)'] = H['H1: 0x83|(c&0x14)']
H['H3: 0x83|((c>>1)&0x14)'] = sum(1 for a, c in zip(k11, CH)
                                   if a == (0x83 | ((c >> 1) & 0x14)))
H['H4: 0x83|(önceki c & 0x14)'] = sum(
    1 for i, (a, c) in enumerate(zip(k11, CH))
    if a == (0x83 | ((CH[i - 1] if i else 0) & 0x14)))
H['H5: 0x83|(sonraki c & 0x14)'] = sum(
    1 for i, (a, c) in enumerate(zip(k11, CH))
    if a == (0x83 | ((CH[i + 1] if i + 1 < len(CH) else 0) & 0x14)))
H['H6: 0x80|(c&0x17)'] = sum(1 for a, c in zip(k11, CH)
                              if a == (0x80 | (c & 0x17)))
for ad, u in H.items():
    print(f'{ad}: {u}/{len(k11)}')

# --- #1 hipotezleri ---
G = {}
G['G1: 0x2|(c&0x4)'] = sum(1 for a, c in zip(k1, CH) if a == (0x2 | (c & 0x4)))
G['G2: 0x2|((c>>1)&0x4)'] = sum(1 for a, c in zip(k1, CH)
                                 if a == (0x2 | ((c >> 1) & 0x4)))
G['G3: 0x2|(önceki c&0x4)'] = sum(
    1 for i, (a, c) in enumerate(zip(k1, CH))
    if a == (0x2 | ((CH[i - 1] if i else 0) & 0x4)))
G['G4: 0x2|(c&0x10)'] = sum(1 for a, c in zip(k1, CH) if a == (0x2 | (c & 0x10)))
G['G5: 0x2|(c&0x14)'] = sum(1 for a, c in zip(k1, CH) if a == (0x2 | (c & 0x14)))
G['G6: 0x2|(t&0x4)'] = sum(1 for t, a in enumerate(k1) if a == (0x2 | (t & 0x4)))
for ad, u in G.items():
    print(f'{ad}: {u}/{len(k1)}')

# --- ham diziler: ilk 30 ---
print('\nk1  ilk30:', [hex(v) for v in k1[:30]])
print('k11 ilk30:', [hex(v) for v in k11[:30]])
print('ch  ilk30:', [hex(c) for c in CH[:30]])
print('k1  son30:', [hex(v) for v in k1[-30:]])
print('k11 son30:', [hex(v) for v in k11[-30:]])
print('ch  son30:', [hex(c) for c in CH[-30:]])

# --- k11 bitlerinin k1 ile ilişkisi ---
uy = sum(1 for a, b in zip(k1, k11) if (a & 0x4) == (b & 0x4))
print(f'\nk1.bit2 == k11.bit2: {uy}/{len(k1)}')
uy = sum(1 for a, b in zip(k1, k11) if (a & 0x4) == (b & 0x10))
print(f'k1.bit2 == k11.bit4: {uy}/{len(k1)}')

# --- k11 = f(k1, c)? ---
k11_from = sum(1 for a, b, c in zip(k1, k11, CH)
               if b == (0x81 | (a & 0x4) | (c & 0x10)))
print(f'k11 = 0x81|(k1&4)|(c&0x10): {k11_from}/{len(k11)}')
