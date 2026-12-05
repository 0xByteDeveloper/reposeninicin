#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-4c: PARAM-FETCH KESİN COĞRAFYASI (Görev 4 — bölgeler 10-197 kaynakları).
Yürüyüş-dışı 1-bayt okumaların kesin adresleri + zaman dağılımı.
Yürüyüş tanımı genişletildi: taban±16 tolerans (dword-hissi başlangıçlar).
"""
import json
import numpy as np
from collections import Counter

W = '/home/z/my-project/work/v393'
z = np.load(f'{W}/v413k2_img_okuma.npz')
n, a = z['n'], z['a']
sira = np.argsort(n, kind='stable')
aa = a[sira]; nn = n[sira]

# bölge yürüyüşleri (>=100B) — taban toleransıyla
adim = np.diff(aa)
kirilma = np.where(adim != 1)[0]
bas_idx = np.concatenate(([0], kirilma + 1))
son_idx = np.concatenate((kirilma, [len(aa)-1]))
yur = []
for i, j in zip(bas_idx, son_idx):
    L = int(aa[j] - aa[i] + 1)
    if L >= 100:
        yur.append((int(aa[i]), int(aa[j]) + 1))
print(f'yürüyüş: {len(yur)}')

import bisect
yur.sort()
y_bas = [b for b, e in yur]

def yuruyuste(x):
    k = bisect.bisect_right(y_bas, x) - 1
    return k >= 0 and x < yur[k][1] + 16   # +16 tolerans (dword başlangıç hissi)

dis = [(int(x), int(t)) for x, t in zip(aa, nn) if not yuruyuste(int(x))]
print(f'yürüyüş-dışı: {len(dis):,}')

# kesin adres kümelemesi (16-bayt blok)
blok = Counter((x >> 4) << 4 for x, t in dis)
print('\n--- kesimler (16B blok, >=8 okuma) ---')
for b, c in blok.most_common(20):
    if c < 8:
        break
    print(f'  [0x{b:08x}, 0x{b+16:08x}): {c:,} okuma')

# en sıcak bölgenin zaman dağılımı
sicak = Counter(x >> 20 for x, t in dis).most_common(3)
print(f'\n1MB-bölge dağılımı: {[(hex(k), v) for k, v in sicak]}')
ana = sicak[0][0]
zaman = Counter((t // 5_000_000) * 5_000_000 for x, t in dis if x >> 20 == ana)
print(f'0x{ana<<20:08x} bölgesi okumalarının zaman dağılımı (5M kova):')
for k in sorted(zaman):
    print(f'  #{k:,}: {zaman[k]:,}')

# 0x10747a57 (M2 listesi) çevresi özel analizi
M2BOLGE = (0x10747000, 0x10748000)
m2 = [(x, t) for x, t in dis if M2BOLGE[0] <= x < M2BOLGE[1]]
print(f'\n[0x10747000, 0x10748000) okuma: {len(m2):,}')
adres_m2 = Counter(x for x, t in m2)
print('kesimler:')
for b, c in adres_m2.most_common(10):
    print(f'  0x{b:08x}: {c:,}')
print('zaman (5M kova):', dict(Counter((t//5_000_000)*5_000_000 for x, t in m2)))
