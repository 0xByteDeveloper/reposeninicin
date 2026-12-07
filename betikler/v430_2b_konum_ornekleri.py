#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-2: DOĞAL KONUM ÖRNEKLERİ — crc → baytkod-konumu eşlemesi.
f1 kanıtı: doğal crc 0xc47251fc → konum 0x106f141c (bant 0x106f0b88-
0x106f14cd). Yanlış crc → 0x106f1367 (akış sapar).
Bu betik doğal GAP-0/2/3 olay-günlüklerinden aynı bant değerlerini çıkarır
→ (crc, konum) örnek çiftleri → kapalı-form araması.
Çıktı: v430_2b_konum_ornekleri.json
"""
import json

W = '/home/z/my-project/work/v393'
BANT_LO, BANT_HI = 0x106f0b88, 0x106f14ce

GAPLAR = [
    ('GAP0', 'v427u1_olay_yazma.json', (99500997, 99540491), 0x2b4aa0bb, 0x1061a31c),
    ('GAP1', 'v428u1_olay_yazma.json', (100248576, 100288070), 0xc47251fc, 0x107763e3),
    ('GAP2', 'v428u1_olay_yazma.json', (100506091, 100545585), 0x66daaff7, 0x105bf081),
    ('GAP3', 'v429u1_olay_yazma.json', (101042230, 101081724), 0x1de9e7e4, 0x10595fb2),
]

ornekler = []
for ad, dosya, (lo, hi), crc, taban in GAPLAR:
    y = json.load(open(f'{W}/{dosya}'))
    gap = [r for r in y if lo <= r[0] < hi]
    bant_yazmalari = [r for r in gap
                      if BANT_LO <= int(r[3], 16) <= BANT_HI]
    print(f'--- {ad} (crc={hex(crc)} → taban={hex(taban)}): '
          f'{len(bant_yazmalari)} bant-yazması')
    gorusur = {}
    for r in bant_yazmalari:
        gorusur.setdefault(int(r[3], 16), []).append(
            {'insn': r[0], 'yuva': r[1], 'eip': r[4]})
    for v, yerler in sorted(gorusur.items()):
        print(f'    konum {hex(v)}: {len(yerler)} kez · ilk eip '
              f'{yerler[0]["eip"]} @{yerler[0]["insn"]}')
    # en sık konum (aday: akış imleci)
    if gorusur:
        ana = max(gorusur, key=lambda v: len(gorusur[v]))
        ornekler.append({'gap': ad, 'crc': hex(crc), 'taban': hex(taban),
                         'konumlar': {hex(v): len(y) for v, y in gorusur.items()},
                         'ana_konum': hex(ana)})
        print(f'    → ana konum: {hex(ana)}')

# ---- kapalı-form denemeleri: konum = f(crc)? ----
print('\n=== KAPALI-FORM DENEMELERİ (crc → ana konum):')
M32 = 0xFFFFFFFF
ciftler = []
for ad, dosya, (lo, hi), crc, taban in GAPLAR[:4]:
    y = json.load(open(f'{W}/{dosya}'))
    gap = [r for r in y if lo <= r[0] < hi]
    bant = [int(r[3], 16) for r in gap
            if BANT_LO <= int(r[3], 16) <= BANT_HI]
    if not bant:
        print(f'  {ad}: bant yazması yok')
        continue
    from collections import Counter
    say = Counter(bant)
    ana = say.most_common(1)[0][0]
    ciftler.append((ad, crc, ana, taban))
    print(f'  {ad}: crc {hex(crc)} → konum {hex(ana)} · taban {hex(taban)}')

# GAP-1 (f1 kanıtlı 0x106f141c) ile karşılaştır
print()
for ad, crc, konum, taban in ciftler:
    print(f'{ad}: crc={crc:#x} konum={konum:#x} '
          f'konum^crc={(konum ^ crc):#x} konum-crc={(konum - crc) & M32:#x} '
          f'konum&0xffff={konum & 0xFFFF:#x}')

json.dump({'bant': [hex(BANT_LO), hex(BANT_HI)],
           'ornekler': ornekler,
           'ciftler': [{'gap': a, 'crc': hex(c), 'konum': hex(k),
                        'taban': hex(t)} for a, c, k, t in ciftler]},
          open(f'{W}/v430_2b_konum_ornekleri.json', 'w'), indent=1)
print('\n→ v430_2b_konum_ornekleri.json')
