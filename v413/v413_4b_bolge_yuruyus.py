#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-4b: MOB SÜPÜRME BÖLGE YÜRÜYÜŞLERİ + PARAM-FETCH COĞRAFYASI (Görev 4).
Kaynak: v413k2_img_okuma.npz — 6.07M adet 1-bayt imaj okuması (#19.4M-#120.55M).
Yöntem:
  (1) artan kesintisiz bayt-yürüyüşleri = bölge veri-okumaları → (taban, uzunluk)
  (2) crc_write tabanlarıyla çapraz doğrulama (197 bölge, #19.4M sonrası ~165'i)
  (3) yürüyüş DIŞI okumalar = param-fetch + tablo → adres coğrafyası
"""
import json
import numpy as np
from collections import Counter

W = '/home/z/my-project/work/v393'
z = np.load(f'{W}/v413k2_img_okuma.npz')
n, a, s = z['n'], z['a'], z['s']
print(f'NPZ: {len(n):,} kayıt  #{n[0]:,} → #{n[-1]:,}')
print(f'boyut dağılımı: {Counter(s.tolist()).most_common(5)}')

# artan kesintisiz yürüyüşler (bayt-bayt)
sira = np.argsort(n, kind='stable')
aa = a[sira]
nn = n[sira]
adim = np.diff(aa)
kirilma = np.where(adim != 1)[0]
bas_idx = np.concatenate(([0], kirilma + 1))
son_idx = np.concatenate((kirilma, [len(aa) - 1]))
uzunluklar = aa[son_idx] - aa[bas_idx] + 1
# en az 64 baytlık yürüyüşler = bölge adayları
bolge_aday = [(int(aa[i]), int(uzunluklar[k])) for k, i in enumerate(bas_idx)
              if uzunluklar[k] >= 64]
print(f'\n>=64B yürüyüş: {len(bolge_aday)}')

# crc_write tabanlarıyla eşleştirme
cw = json.load(open(f'{W}/v411k1_crc_write.json'))
tabanlar = [int(r[5], 16) for r in cw]
print(f'crc_write taban: {len(tabanlar)}')
eslesen = 0
bolge_envanter = []
for t in tabanlar:
    aday = [b for b, L in bolge_aday if b == t]
    if aday:
        eslesen += 1
    bolge_envanter.append((t, aday))
print(f'taban-birebir: {eslenen if False else eslesen}/197 (pencere #19.4M+ bölge: '
      f'{sum(1 for t in tabanlar if t and any(cw_i > 19_400_000 for cw_i in [1]) )}'.split('(')[0])

# pencere içindeki crc_write'ların tabanları
cw_pencere = [(r[0], int(r[5], 16)) for r in cw if r[0] > 19_400_000]
print(f'pencere-içi crc_write: {len(cw_pencere)}')
es = 0
env = {}
for insn, t in cw_pencere:
    aday = [L for b, L in bolge_aday if b == t]
    env[t] = aday[0] if aday else None
    if aday:
        es += 1
print(f'yürüyüşle taban eşleşmesi: {es}/{len(cw_pencere)}')
print('örnek (taban → uzunluk):')
for t, L in list(env.items())[:12]:
    print(f'  0x{t:08x} → {L:,} B' if L else f'  0x{t:08x} → YÜRÜYÜŞ YOK')

# toplam süpürülen bayt
top = sum(L for L in env.values() if L)
print(f'\nTOPLAM YÜRÜYÜŞ BAYTI: {top:,} (MOB imaj 7,016,448 = %{100*top/7016448:.1f})')

# ---- yürüyüş DIŞI 1-bayt okumalar: param-fetch coğrafyası ----
# bölge yürüyüşü adres kümeleri
araliklar = sorted((b, b + L) for b, L in bolge_aday)
def yuruyuste(x):
    # ikili arama
    lo, hi = 0, len(araliklar)
    while lo < hi:
        mid = (lo + hi) // 2
        if araliklar[mid][0] <= x:
            lo = mid + 1
        else:
            hi = mid
    if lo > 0 and x < araliklar[lo-1][1]:
        return True
    return False

dis = np.array([x for x in aa[::1] if not yuruyuste(int(x))], dtype=np.int64)
print(f'\nyürüyüş-dışı okuma: {len(dis):,}')
pencere_say = Counter((int(x) >> 14) << 14 for x in dis)
print('yürüyüş-dışı 16KB pencereleri (top 15):')
for p, c in pencere_say.most_common(15):
    print(f'  0x{p:08x}: {c:,}')

json.dump({'bolge_yuruyus': {hex(b): L for b, L in bolge_aday},
           'taban_uzunluk': {hex(t): L for t, L in env.items()}},
          open(f'{W}/v413_4b_bolge_yuruyusleri.json', 'w'))
print('yazıldı: v413_4b_bolge_yuruyusleri.json')
