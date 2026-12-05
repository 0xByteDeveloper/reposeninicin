#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1j: 4 GEÇ YÜRÜYÜŞÜN SONUCU (tamiz izinde) + IAT turu yürüyüşlerinin
mod_reads ile isim rekonstrüksiyonu.
Geç yürüyüşler: #128,123,575 / #128,124,509 / #128,126,599 / #128,129,647.
Her yürüyüş sonunda ECX/ESI'de kalan değer = bulunan hedef (0x77aXXXXX=başarı).
"""
import re

T = '/home/z/my-project/work/v393/v412k1_tamiz.txt'
iz = {}
for ln in open(T):
    p = ln.split()
    if len(p) >= 10:
        iz[int(p[0])] = (int(p[1], 16), [int(x, 16) for x in p[2:10]])

ring = {}
for ln in open('/home/z/my-project/work/v393/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring[int(m.group(1))] = (int(m.group(2), 16), m.group(3))

gruplar = [(128_123_575, 128_124_100), (128_124_509, 128_126_194),
           (128_126_599, 128_128_942), (128_129_647, 128_130_803)]
for gbas, gson in gruplar:
    print(f'\n===== YÜRÜYÜŞ #{gbas:,}-#{gson:,} SONUCU =====')
    # yürüyüş bitiminden sonraki 45 talimat: ECX/ESI 0x77aXXXXX'e oturuyor mu?
    for n in range(gson + 1, min(gson + 700, 128_141_564)):
        if n not in iz:
            continue
        e, r = iz[n]
        ea, eb, ec, ed, es, ed2, ebp, esp = r
        metin = ring.get(n, (0, '?'))[1]
        # başarı sinyali: ECX veya EAX 0x77aXXXXX (modül içi adres)
        if (0x77a00000 <= ec < 0x77b00000 or 0x77a00000 <= ea < 0x77b00000) and \
           ('mov' in metin or 'call' in metin or 'je' in metin or 'jne' in metin):
            print(f'  #{n:,} 0x{e:08x}: {metin[:44]:44s} EAX={ea:08x} ECX={ec:08x} ESI={es:08x}')
            if n > gson + 400:
                break
    # yürüyüşün SON yinelemesinin hemen sonrası (25 talimat)
    print('  --- bitiş sonrası ilk 25 ---')
    s = 0
    for n in range(gson + 1, gson + 200):
        if n in iz and n in ring:
            e, r = iz[n]
            ea, eb, ec, ed, es, ed2, ebp, esp = r
            print(f'  #{n:,} 0x{e:08x}: {ring[n][1][:40]:40s} EAX={ea:08x} EBX={eb:08x} ECX={ec:08x} EDX={ed:08x}')
            s += 1
            if s >= 25:
                break
