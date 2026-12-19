#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461c: #1/#11 periyodiklik analizi — t-fonksiyonu hipotezi."""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v461_acik_kanallar.json'))
k1 = d['kanal_1']['dizi']
k11 = d['kanal_11']['dizi']

for ad, dizi in (('k1', k1), ('k11', k11)):
    print(f'--- {ad} ---')
    # tam periyot testi
    periyotlar = []
    for P in range(1, 64):
        tum = all(dizi[t] == dizi[t + P] for t in range(len(dizi) - P))
        if tum:
            periyotlar.append(P)
    print(f'tam periyotlar: {periyotlar}')
    if not periyotlar:
        # en iyi kısmi periyot (uyum oranı)
        en_iyi = []
        for P in range(1, 64):
            uy = sum(1 for t in range(len(dizi) - P)
                     if dizi[t] == dizi[t + P])
            en_iyi.append((uy / (len(dizi) - P), P))
        en_iyi.sort(reverse=True)
        print('en iyi 5 kısmi periyot:', [(round(u, 3), p) for u, p in en_iyi[:5]])
    # t mod P tablosu (P=24 için)
    for P in (6, 8, 12, 24, 32, 48):
        tablo = {}
        tutarli = True
        for t, v in enumerate(dizi):
            m = t % P
            if m in tablo:
                if tablo[m] != v:
                    tutarli = False
                    break
            else:
                tablo[m] = v
        if tutarli:
            print(f'  t mod {P} TAM UYUM: { [hex(tablo[i]) for i in range(P)] }')

# k1 için ek: bit deseni
print('\nk1 bit2 dizisi:', ''.join(str((v >> 2) & 1) for v in k1))
print('k11 bit2     :', ''.join(str((v >> 2) & 1) for v in k11))
print('k11 bit4     :', ''.join(str((v >> 4) & 1) for v in k11))
