#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1i: HÜKÜM YUVASI AVCISI — M2/M3 alanının değer evrimi.
İzlenecek: [0x2f70f4..0x2f7110] yuvalarının gizemli faz boyunca değer akışı.
Hedef: (a) faz-sonu değerleri (GMFN#2'ye giden durum), (b) ADD-biriktirici
  desenleri (M2/M3 ailesi: [slot+4] = [slot] + [slot+4]), (c) hangi yuva
  'bozuk' işaretini taşıyor olabilir.
"""
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
yaz = json.load(open(f'{W}/v413k1_yaz_pencere.json'))
MZ_LO, MZ_HI = 120_550_000, 127_480_000

ALAN = list(range(0x2f70f0, 0x2f7118, 4))
zaman = defaultdict(list)     # slot → [(insn, value)]
for r in yaz:
    if MZ_LO <= r[0] <= MZ_HI:
        a = int(r[1], 16)
        v = int(r[3], 16)
        if a in ALAN and r[2] == 4:
            zaman[a].append((r[0], v))

print('=== dword-yuvaları: yazım sayısı + SON değer (faz sonu) ===')
for a in ALAN:
    kay = zaman.get(a, [])
    if kay:
        son_insn, son_deger = kay[-1]
        # faz sonundaki değer: GMFN#2 = 127,477,355 — son 5 yazım
        son5 = [(t, hex(v)) for t, v in kay[-5:]]
        print(f'  [0x{a:x}]: {len(kay):,} yazım · SON 0x{son_deger:08x} @#{son_insn:,}')
        print(f'      son 5: {son5}')

# M2/M3 ADD-biriktirici deseni: [slot+4] = [slot]+[slot+4] anları
# VM'de bu, iki yuvanın okunup toplamının yaz-geri yazılmasıdır.
# yaz_pencere'de görünen: bir yuvaya, değer olarak DİĞER İKİ yuvanın toplamı yazılır.
# Tespit: yazım değeri == (aynı anda bilinen iki yuva değeri toplamı) — kabaca:
# her yazım anında diğer yuvaların son değerleriyle karşılaştır.
print('\n=== ADD-biriktirici taraması ===')
son_durum = {}
aday = []
for r in sorted(yaz, key=lambda x: x[0]):
    if not (MZ_LO <= r[0] <= MZ_HI):
        continue
    a = int(r[1], 16)
    v = int(r[3], 16)
    if r[2] == 4 and a in ALAN:
        # v, diğer iki yuvanın mevcut toplamı mı?
        for x in ALAN:
            for y in ALAN:
                if x < y and x != a and y != a:
                    if x in son_durum and y in son_durum:
                        if (son_durum[x] + son_durum[y]) & 0xFFFFFFFF == v:
                            aday.append((r[0], hex(a), hex(v), hex(x), hex(y)))
        son_durum[a] = v
print(f'ADD-biriktirici anı: {len(aday)}')
for x in aday[:15]:
    print('  ', x)

# 0x2f7058 (VM program sayacı) son değerleri + 0x2f7b58 (CRC yuvası) durumları
print('\n=== diğer kritik yuvalar ===')
for slot in ['0x2f7058', '0x2f7b58', '0x2f70fc', '0x2f70f8']:
    kay = [(r[0], int(r[3], 16)) for r in yaz
           if MZ_LO <= r[0] <= MZ_HI and r[1] == slot and r[2] == 4]
    if kay:
        print(f'  [{slot}]: {len(kay):,} dword yazım · SON 0x{kay[-1][1]:08x} @#{kay[-1][0]:,}')
        print(f'      son 4: {[(t, hex(v)) for t, v in kay[-4:]]}')
