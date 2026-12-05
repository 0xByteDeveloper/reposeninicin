#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1h: MessageBoxW çözümlemesi SONRASI nihai karar (#128,125,400-#128,141,565).
İhracat yürüyüşü bitti; MessageBoxW adresi ECX'te. ŞİMDİ: hangi kontrol
"bozuk" kararını veriyor? Kalan koşullu zıplamalar + değer akışı.
"""
import re
from collections import Counter

T = '/home/z/my-project/work/v393/v412k1_tamiz.txt'
iz = []
for ln in open(T):
    p = ln.split()
    if len(p) >= 10:
        iz.append((int(p[0]), int(p[1], 16), [int(x, 16) for x in p[2:10]]))

ring = {}
for ln in open('/home/z/my-project/work/v393/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring[int(m.group(1))] = (int(m.group(2), 16), m.group(3))

win = [(n, e, r) for n, e, r in iz if n >= 128_125_400]
print(f'pencere: {len(win):,} talimat [#128,125,400 .. #{win[-1][0]:,}]')

# koşullu zıplamalar (ring'den tespit)
jcc = re.compile(r'^j(a|be|b|ae|e|ne|g|ge|l|le|s|ns|c|nc|o|no|z|nz)\b')
seen = {}
for n, e, r in win:
    if n in ring and jcc.match(ring[n][1]):
        seen.setdefault(e, []).append((n, r))

print('\n== koşullu EIP''leri (sayı) ==')
for e, v in sorted(seen.items(), key=lambda kv: -len(kv[1])):
    print(f'  0x{e:08x}: {len(v)}  örnek: {ring[v[0][0]][1][:40]}')

# 0x10be9676 (ihracat-döngüsü) ve 0x1076d2d6 (VM-koruma) DIŞINDAKİLERİ yazdır
print('\n== DİĞER koşullu zıplamalar (tam liste) ==')
for n, e, r in win:
    if n in ring and jcc.match(ring[n][1]) and e not in (0x10be9676, 0x1076d2d6):
        ea, eb, ec, ed, es, ed2, ebp, esp = r
        print(f'#{n:,} 0x{e:08x}: {ring[n][1][:42]:42s} EAX={ea:08x} EBX={eb:08x} ECX={ec:08x} EDX={ed:08x} ESI={es:08x} EDI={ed2:08x} EBP={ebp:08x}')
