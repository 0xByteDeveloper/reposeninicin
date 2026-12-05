#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-6d: IZP İZLERİNDEN DÖNGÜ SAYACI + FAZ-SONU DURUM AVI.
Kaynak: v413k5_izp_iz.json — 300.000 kayıt = 9.925 tetik × 40 talimat,
  akış-A fetch'leri boyunca (tüm faz). Her iz parçasının YAZMAÇ anlık değerleri.
Aranan: (a) faz boyunca monoton artan/azalan yazmaç (döngü sayacı),
  (b) tetik insn dizisi → iterasyon yapısı, (c) son tetiklere doğru
  yaklaşan sınır değeri.
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
iz = json.load(open(f'{W}/v413k5_izp_iz.json'))
def R(x):
    return int(x, 16) if isinstance(x, str) else x
kayitlar = [[R(v) for v in r] for r in iz]
print(f'izp: {len(kayitlar):,} kayıt')
print('sütunlar: insn eip eax ebx ecx edx esi edi ebp esp')

# tetik noktaları: izinde insn sıçramaları (yeni parça)
tetikler = []
onceki = kayitlar[0][0]
for k in kayitlar[1:]:
    if k[0] - onceki > 5:
        tetikler.append(k)
    onceki = k[0]
print(f'tetik anı (yaklaşık): {len(tetikler):,}')

# her parçanın ilk satırındaki EAX/ECX/EDX değerlerinin zaman evrimi
# (EAX sık sık değer taşır — sayaç adayı araması)
parca_basi = []
onceki = None
for k in kayitlar:
    if onceki is None or k[0] - onceki > 5:
        parca_basi.append(k)
    onceki = k[0]
print(f'parça: {len(parca_basi):,}')

# her yazmacın parça-başı değer dizisi: monotonluk testi
for kol, ad in [(2, 'EAX'), (4, 'ECX'), (5, 'EDX'), (6, 'ESI'), (7, 'EDI'), (9, 'ESP')]:
    degerler = [p[kol] for p in parca_basi]
    # benzersiz değer sayısı + artış oranı
    art = sum(1 for i in range(1, len(degerler)) if degerler[i] > degerler[i-1])
    az = sum(1 for i in range(1, len(degerler)) if degerler[i] < degerler[i-1])
    print(f'{ad}: benzersiz {len(set(degerler)):,} · artan {art:,} · azalan {az:,}'
          f' · ilk {hex(degerler[0])} · son {hex(degerler[-1])}')

# ESP zaman evrimi ayrıntılı (akış imleci — kayıt konumu ilerleyişi)
print('\nESP (akış imleci) parça-başı değerleri (her ~1000 parçada bir):')
for p in parca_basi[::max(1, len(parca_basi)//15)]:
    esp = p[9]
    print(f'  #{p[0]:,} ESP=0x{esp:08x} (akış-A ofset {esp-0x10702d40:+,})')

# EBX anahtar evrimi örneklemesi
print('\nEBX örneklemesi:')
for p in parca_basi[::max(1, len(parca_basi)//10)]:
    print(f'  #{p[0]:,} EBX=0x{p[3]:08x}')
