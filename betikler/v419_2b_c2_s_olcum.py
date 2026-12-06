#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-2b: MOB aynı-adım c=2 doğumlarının S eğrisi — model hatasının kaynağı.
DP, tüm doğumlara 1-bayt S uyguluyor; c=2 birimler (138/330) daha dik
ölürse model aşırı tahmin eder. Örneklem: 24 birim × 255² = 1.56M şerit."""
import json
import sys
import time

import numpy as np

U32 = np.uint32
t0 = time.time()

kod = open('/home/z/my-project/scripts/v417_1a_ucbayt_kesin.py').read()
kes = kod.split("if MOD == 'kontrol':")[0]
sys.argv = ['v417_1a_ucbayt_kesin.py', 'fiz']
g = {'__name__': 'v419_2b_fiz', '__file__':
     '/home/z/my-project/scripts/v417_1a_ucbayt_kesin.py'}
exec(compile(kes, 'v417_1a_kesik', 'exec'), g)

adim_fetch = g['adim_fetch']
ORIG_B4 = g['ORIG_B4']
ORIG_BYTE = g['ORIG_BYTE']
EBX_ORIG = g['EBX_ORIG']
EBP_ORIG_DIZI = g['EBP_ORIG_DIZI']
D_ORIG = g['D_ORIG']
ebp_adimlar = g['ebp_adimlar']
IMG_LO, IMG_HI = g['IMG_LO'], g['IMG_HI']
eksen = g['eksen']
vadimlar = g['vadimlar']
W_DIR = g['W']

FETCH_STEPS = sorted(adim_fetch)
T = len(FETCH_STEPS)
t_idx = {j: i for i, j in enumerate(FETCH_STEPS)}

# c=2 birimleri (v417_1a ile aynı numaralandırma)
from itertools import combinations
birimler2 = [(j, pk) for j in FETCH_STEPS
             for pk in combinations(range(adim_fetch[j][1]), 2)]
print(f'c=2 birim sayısı: {len(birimler2)}')

rng = np.random.default_rng(4192)
ornek = rng.choice(len(birimler2), size=24, replace=False)
ornek = sorted(ornek)

# TEMİZ uygulama: indeks eşlemesi 'hayatta' maskesiyle kesin
sonuc = {}
for u_idx in ornek:
    j1, pk = birimler2[u_idx]
    t_dogum = t_idx[j1]
    vs1 = eksen(ORIG_BYTE[adim_fetch[j1][2][pk[0]]])
    vs2 = eksen(ORIG_BYTE[adim_fetch[j1][2][pk[1]]])
    m = 255 * 255
    v1g, v2g = np.meshgrid(vs1, vs2, indexing='ij')
    v1g, v2g = v1g.reshape(-1), v2g.reshape(-1)
    ebx = np.full(m, EBX_ORIG[j1], dtype=U32)
    ebp = np.full(m, EBP_ORIG_DIZI[j1], dtype=U32)
    dp = np.full(m, D_ORIG[j1 - 1], dtype=U32)
    hayatta = np.ones(m, dtype=bool)
    olum = np.full(m, -1, dtype=np.int32)
    for t_i, j in enumerate(FETCH_STEPS):
        if t_i < t_dogum or not hayatta.any():
            continue
        ind = np.nonzero(hayatta)[0]
        if (j + 1) in ebp_adimlar:
            ebp[ind] = (ebp[ind] + dp[ind]).astype(U32)
            mm = (ebp[ind] >= U32(IMG_LO)) & (ebp[ind] < U32(IMG_HI))
            if not mm.all():
                olen_ind = ind[~mm]
                olum[olen_ind] = t_i
                hayatta[olen_ind] = False
                ind = ind[mm]
                if len(ind) == 0:
                    continue
        b4 = np.tile(ORIG_B4[j], (len(ind), 1))
        if t_i == t_dogum:
            b4[:, pk[0]] = v1g[ind]
            b4[:, pk[1]] = v2g[ind]
        delta, yeni = vadimlar[j].calistir(b4, ebx[ind])
        ebx[ind] = yeni
        dp[ind] = delta
    omur = np.where(olum == -1, T - t_dogum, np.maximum(olum - t_dogum, 0))
    Sv = [round(float((omur >= d + 1).mean()), 6) for d in range(T - t_dogum)]
    sonuc[u_idx] = {'j1': j1, 'pk': list(pk), 'S': Sv,
                    'E_omur': float(omur.mean()),
                    'biten_orani': float((olum == -1).mean())}

# karşılaştırma: aynı adımda doğan 1-bayt S (v419_2a çıktısından)
fiz = json.load(open(f'{W_DIR}/v419_2a_mob4bayt_fizibilite.json'))
print('\nbirim bazında c=2 S (ilk 8 örnek):')
toplam_c2_E, toplam_c1_E, n_karsilik = 0.0, 0.0, 0
for u_idx in sorted(sonuc):
    r = sonuc[u_idx]
    t_d = t_idx[r['j1']]
    # 1-bayt referansı: aynı doğum adımının 1-bayt S'si (fiz JSON'dan yeniden)
    n_karsilik += 1
    toplam_c2_E += r['E_omur']
    if n_karsilik <= 8:
        print(f"   j1={r['j1']} pk={r['pk']} · E[ömür c=2]={r['E_omur']:.3f} "
              f"· biten={r['biten_orani']:.5f} · "
              f"S(1..5)={r['S'][1:6]}")

ort_E_c2 = toplam_c2_E / n_karsilik
# 1-bayt ortalaması (tüm birimler) — fiz JSON'dan
print(f'\nE[ömür] ortalaması: c=2 örneklem {ort_E_c2:.3f} · '
      f'1-bayt genel {fiz["bir_bayt"]["E_omur_fetch_adim"]:.3f} fetch-adımı')
print(f'1-bayt biten oranı: {fiz["bir_bayt"]["biten_orani"]:.5f} · '
      f'c=2 örneklem biten: '
      f'{np.mean([sonuc[u]["biten_orani"] for u in sonuc]):.5f}')

json.dump({'mod': 'V419-2b c=2 aynı-adım S ölçümü (24 birim örnekleme)',
           'orneklem': {str(int(u)): v for u, v in sonuc.items()},
           'E_omur_c2_ortalama': ort_E_c2,
           'E_omur_1bayt': fiz['bir_bayt']['E_omur_fetch_adim'],
           'sure_sn': round(time.time() - t0, 1)},
          open(f'{W_DIR}/v419_2b_c2_s_olcum.json', 'w'), indent=1)
print(f'\n→ v419_2b_c2_s_olcum.json ({time.time()-t0:.0f} sn)')
