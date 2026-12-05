#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1f: BOZUK-YOL GİRİŞİ — MessageBox dize-çözme döngüsüne (0x1056291f)
giden dallanma zinciri. Halka #128,138,500-#128,141,480 penceresinde:
  - 0x1056291f'e ilk giriş (jmp/call ile) ve o talimatı atlayan koşul
  - karar noktasına geriye doğru bağlam
"""
import re
from collections import Counter

RING = '/home/z/my-project/work/v393/v411k1_olay_ring.txt'
ring = []
for ln in open(RING):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))

LO, HI = 128_136_000, 128_141_480
win = [(i, e, t) for i, e, t in ring if LO <= i <= HI]
print(f'pencere: {len(win):,} talimat')

# 1) 0x1056291f'e girişler
giris = [k for k, (i, e, t) in enumerate(win) if e == 0x1056291f]
print(f'0x1056291f (dize-çözme girişi) sayısı: {len(giris)}')
for k in giris[:5]:
    print('  bağlam:')
    for i, e, t in win[max(0, k-14):k+2]:
        print(f'   #{i:,} 0x{e:08x}: {t}')
    print('  ---')

# 2) 0x105629xx bölgesinde ilk dönüş noktası: karar hangi talimatla geldi?
# dize-çözme bloğu 0x1056291f..0x10562993 arası; ilk talimatın ÖNCEKİ talimat:
if giris:
    k0 = giris[0]
    print('İLK GİRİŞ öncesi 40 talimat:')
    for i, e, t in win[max(0, k0-40):k0+1]:
        print(f'  #{i:,} 0x{e:08x}: {t}')

# 3) koşullu zıplama istatistiği (karar adayları)
jcc = [(i, e, t) for i, e, t in win if re.match(r'^j(a|be|b|ae|e|ne|g|ge|l|le|s|ns|c|nc|o|no|z|nz)\b', t)]
print(f'\nkoşullu zıplama: {len(jcc)}')
for i, e, t in jcc[-30:]:
    print(f'  #{i:,} 0x{e:08x}: {t}')
