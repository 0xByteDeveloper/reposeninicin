#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-2b-0: SING 2-bayt tarama fizibilite ölçümü — 1-bayt taramasının
adım-başı canlılık profili (iniş budalı) → 2-bayt ağaç maliyeti tahmini.
Ayrıca: s1+s2 bileşik 2-bayt pozitif kontrol k değeri (skalar).
"""
import sys
import time
import importlib.util
import numpy as np

spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)      # kurulum + kontroller + 1-bayt taraması yeniden koşar

U32 = v2a.U32
IMG_LO, IMG_HI = v2a.IMG_LO, v2a.IMG_HI
INIS = v2a.INIS
N = v2a.N
EBX_ORIG = v2a.EBX_ORIG
EBP_GIRIS = v2a.EBP_GIRIS
vadimlar = v2a.vadimlar
FETCH_B4, FETCH_BZ = v2a.FETCH_B4, v2a.FETCH_BZ
INJEKSIYON = v2a.INJEKSIYON
PIPE_PATCH = v2a.PIPE_PATCH
adaylar = v2a.adaylar
K_TASARIM = v2a.K_TASARIM

print('\n--- CANLILIK PROFİLİ (iniş budalı 1-bayt) ---')
t0 = time.time()
ebx_a = np.empty(0, dtype=U32)
ebp_a = np.empty(0, dtype=U32)
id_a = np.empty(0, dtype=np.int64)
canli = {}
for i in range(N):
    if i in INJEKSIYON:
        lo, hi = INJEKSIYON[i]
        ebx_a = np.concatenate([ebx_a, np.full(hi - lo, EBX_ORIG[i], dtype=U32)])
        ebp_a = np.concatenate([ebp_a, np.full(hi - lo, EBP_GIRIS[i], dtype=U32)])
        id_a = np.concatenate([id_a, np.arange(lo, hi, dtype=np.int64)])
    if len(ebx_a) == 0:
        continue
    bz = FETCH_BZ[i]
    bz4 = np.zeros((len(ebx_a), 4), dtype=np.uint8)
    bz4[:, :bz] = FETCH_B4[i]
    pp = PIPE_PATCH[i]
    if pp is not None and len(id_a):
        yer = np.clip(np.searchsorted(id_a, pp[:, 0]), 0, len(id_a) - 1)
        gecerli = id_a[yer] == pp[:, 0]
        bz4[yer[gecerli], pp[gecerli, 1]] = pp[gecerli, 2].astype(np.uint8)
    d, yeni = vadimlar[i].calistir(bz4, ebx_a)
    ebx_a = yeni
    if (i + 2) in INIS:
        ebp_a = (ebp_a + d).astype(U32)
        msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
        if not msk.all():
            ebx_a, ebp_a, id_a = ebx_a[msk], ebp_a[msk], id_a[msk]
    canli[i] = len(ebx_a)
print(f'{time.time()-t0:.0f} sn · son canlı: {canli.get(N-1, 0)}')

# 2-bayt ağaç maliyeti: Σ_{j2} canli1(j2) × |P(j2)| × 255 × (sondan beklenen adım)
# beklenen adım: aynı ölüm hızıyla ~ Σ 0.985^d ≈ ölümden sonra ortalama yaşam
toplam_yerlesme = sum(hi - lo for lo, hi in INJEKSIYON.values())
oran = canli.get(N - 1, 0) / max(1, toplam_yerlesme)
lam = -np.log(max(oran, 1e-12)) / N if oran > 0 else 0.05
beklenen_omur = min(1.0 / lam, N) if lam > 0 else N
print(f'genel hayatta kalma: {canli.get(N-1,0)}/{toplam_yerlesume if False else toplam_yerlesme} '
      f'= {oran:.5f} · λ≈{lam:.5f}/adım · beklenen ömür ≈ {beklenen_omur:.0f} adım')

fork_toplam = 0
for i in range(N):
    if i in INJEKSIYON:
        lo, hi = INJEKSIYON[i]
        c = canli.get(i - 1, 0) if i > 0 else 0
        fork_toplam += c * (hi - lo)
print(f'seviye-2 fork şerit-toplamı (j1≠j2): {fork_toplam:.3g}')
print(f'tahmini seviye-2 şerit-adımı: {fork_toplam * beklenen_omur:.3g} '
      f'(~{fork_toplam * beklenen_omur / 1.5e7 / 3600:.0f} saat @1.5e7/sn)')

# s1+s2 bileşik kontrol k (skalar)
k_bilesik = v2a.skalar_tam({0x1070ec23: 0x5A, 0x1070ec00: 0x5A})
print(f'\ns1+s2 bileşik 2-bayt kontrol k (skalar): 0x{k_bilesik:08x}')

json.dump({'canli_profil': {str(k): v for k, v in canli.items()},
           'fork_toplam': fork_toplam,
           'beklenen_omur_adim': beklenen_omur,
           'k_bilesik_kontrol': hex(k_bilesik)},
          open('/home/z/my-project/work/v393/v417_2b_fizibilite.json', 'w'), indent=1)
print('→ v417_2b_fizibilite.json')
