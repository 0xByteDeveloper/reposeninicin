#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-0: SING mevcut v396a sayfa-sayaç analizi (yeni koşu ÖNCESİ hazırlık).
Soru: SING'de MOB paraleli özet-süpürme izi var mı? (tam-4096 katı sayfalar,
bölge dağılımı, aday soğuk bant ring2 filtresi seçimi, .UzA0 ikiz-hipotezi)
"""
import json
from collections import Counter

SING_BOL = {
    '.text': (0x10001000, 0x84f64),
    '.rdata': (0x10086000, 0xd29c8),
    '.data': (0x10159000, 0x5c23c),
    '.UzA0': (0x101b6000, 0x34e883),
    '.UzA1': (0x10505000, 0x764),
    '.UzA2': (0x10506000, 0x6f01b0),
    '.reloc': (0x10bf7000, 0x2000),
}

def bolum_of(pg):
    for ad, t in SING_BOL.items():
        if t is None:
            continue
        va, vs = t
        if va <= pg < va + vs:
            return ad
    if pg >= 0x10bf7000:
        return '.reloc/.rsrc+'
    return '?'

# PE başlığı
BASE = 0x10000000

d = json.load(open('/home/z/my-project/work/v379/v396a_sayfa_okuma.json'))
sayfa = {int(k, 16): v for k, v in d.items()}
print(f'toplam sayfa: {len(sayfa):,} · toplam okuma: {sum(sayfa.values()):,}')

# tam-4096 katı dağılımı
kat = {p: c for p, c in sayfa.items() if c and c % 4096 == 0}
print(f'tam-4096 katı sayfa: {len(kat):,}')
bol_dist = Counter(bolum_of(p) for p in kat)
print('bölge dağılımı:', dict(bol_dist))
# kat çarpanı dağılımı (1×, 2×, ...)
carp = Counter(c // 4096 for c in kat.values())
print('çarpan dağılımı (4096×n → sayfa):', dict(sorted(carp.items())[:12]))

# .UzA2 sayfa sayısı vs tam-4096 olanlar
uza2_tum = [p for p in sayfa if bolum_of(p) == '.UzA2']
uza2_4096 = [p for p in kat if bolum_of(p) == '.UzA2']
print(f'.UzA2: okunan sayfa {len(uza2_tum)} · tam-4096 katı {len(uza2_4096)}')
uza2_1x = [p for p in kat if bolum_of(p) == '.UzA2' and kat[p] == 4096]
print(f'.UzA2 tam-1× (4096): {len(uza2_1x)}')
uza2_2x = [p for p in kat if bolum_of(p) == '.UzA2' and kat[p] == 8192]
print(f'.UzA2 tam-2× (8192): {len(uza2_2x)}')

# .UzA0 durum (ikiz-uyku hipotezi)
uza0 = [(p, c) for p, c in sayfa.items() if bolum_of(p) == '.UzA0']
print(f'.UzA0 okunan sayfa: {len(uza0)} · toplam okuma: {sum(c for _, c in uza0):,}')
print('  .UzA0 en çok 10:', sorted(uza0, key=lambda x: -x[1])[:10])
# bilinen V377 S-kutusu sayfası 0x1048c704
print('0x1048c000 okuma:', sayfa.get(0x1048c000, 0))
print('0x10564000 okuma:', sayfa.get(0x10564000, 0), '· 0x10563000:', sayfa.get(0x10563000, 0))

# aday soğuk bant: 0x10b20000-0x10b60000 (yalnız süpürme beklenir)
bant = [(hex(p), sayfa.get(p, 0)) for p in range(0x10b20000, 0x10b60000, 0x1000)]
tek = [b for b in bant if b[1] == 4096]
print(f'bant 0x10b20000-0x10b60000: {len(bant)} sayfa · tam-1× olan {len(tek)}')
print('  örnek:', bant[:6])
# alternatif bant 0x10960000-0x109a0000
bant2 = [(hex(p), sayfa.get(p, 0)) for p in range(0x10960000, 0x109a0000, 0x1000)]
tek2 = [b for b in bant2 if b[1] == 4096]
print(f'bant 0x10960000-0x109a0000: {len(bant2)} sayfa · tam-1× olan {len(tek2)}')

# 0x10aa1000 (V397-2 erken yürüyüş sayfası)
print('0x10aa1000 okuma:', sayfa.get(0x10aa1000, 0))
# MOB özet kapsamı karşılığı: PE-başlık + .UzA2 + .reloc + .rsrc mı?
ilk = min(sayfa)
print('en düşük okunan sayfa:', hex(ilk), sayfa[ilk])
