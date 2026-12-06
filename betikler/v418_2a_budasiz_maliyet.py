#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-2a: BUDSIZ (cebirsel) 2-bayt maliyetinin KESİN hesabı — V417'nin
5,8e11 tahmininin düzeltilmesi.

V417 hatası: v417_2b_fizibilite.py 'budasiz_tahmin' için İNİŞ-BUDALI canlılık
profilini kullandı (canli sözlüğü budalı taramadan). Budsız modda hiçbir
seviye-1 şerit ölmez → canlılık = kümülatif doğum (sonunda 664.530).

Kesin hesap (gerçek A(j) ve P_ILK verisiyle):
  fork_budasiz(j2) = cumA(j2) × |P_ILK(j2)| × 255   (aynı-pipe düzeltmeli)
  W_budasiz = Σ_j2 fork(j2) × (N - j2)
Ayrıca 3-bayt BUDALI maliyetin kesin alt bileşeni olarak seviye-2 canlılık
için 3b'nin modelini referans alır.
"""
import importlib.util
import json
import time

import numpy as np

t0 = time.time()
spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)

N = v2a.N
kapsam = v2a.kapsam
UZAY = v2a.UZAY
ORIG_BYTE = v2a.ORIG_BYTE
adaylar = v2a.adaylar

P_ILK = {}
for p in UZAY:
    P_ILK.setdefault(min(kapsam[p]), []).append(p)
for j in P_ILK:
    P_ILK[j] = sorted(P_ILK[j])

A = np.zeros(N + 1, dtype=np.int64)
for (p, v, i0) in adaylar:
    A[i0] += 1
cumA = np.cumsum(A)          # cumA[j] = adım j'de (girişte) canlı seviye-1

fork = 0
W = 0.0
for j2 in sorted(P_ILK):
    if j2 == 0:
        continue
    n1 = int(cumA[j2 - 1])          # j2'ye GİRİŞTE canlı seviye-1
    m = len(P_ILK[j2]) * 255
    f = n1 * m
    fork += f
    W += f * (N - j2)
print(f'budsız fork toplamı: {fork:.4e} (beklenen ~2,2e11)')
print(f'budsız sonek şerit-adımı: {W:.4e}')
print(f'  @3,9e6/sn (v417_2b hızı): {W/3.9e6/3600:.0f} saat')
print(f'  @3,0e7/sn (optimize hedef): {W/3.0e7/3600:.0f} saat')
print(f'  2 çekirdek @3e7: {W/3.0e7/3600/2:.0f} saat')
print(f'V417 tahmini 5,8e11 → gerçek: {W:.3e} · oran {W/5.8e11:.0f}×')

# kontrol: aday sayımı
toplam_cift = 0
for j2 in sorted(P_ILK):
    onceki = sum(len(P_ILK[j]) for j in P_ILK if j < j2)
    ayni = len(P_ILK[j2]) * (len(P_ILK[j2]) - 1) // 2 if j2 in P_ILK else 0
    toplam_cift += onceki * len(P_ILK[j2]) + ayni
print(f'\npozisyon çifti sayımı: {toplam_cift} (C(2606,2)={2606*2605//2})')

json.dump({
    'mod': 'V418-2a budsız 2-bayt kesin maliyet',
    'fork_budasiz': float(fork),
    'serit_adim_budasiz': float(W),
    'v417_tahmini': 5.8e11,
    'duzeltme_orani': float(W / 5.8e11),
    'saat_39e5': float(W / 3.9e6 / 3600),
    'saat_3e7': float(W / 3.0e7 / 3600),
}, open('/home/z/my-project/work/v393/v418_2a_budasiz_maliyet.json', 'w'),
    indent=1)
print('→ v418_2a_budasiz_maliyet.json')
