#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1b2: ÇAPRAZ-FETCH 2-BAYT KESİN TARAMASI (ε-MITM yetmez — ε≠0 evrensel).
Uzay: 100 bayt konumu × C(100,2) pozisyon-çifti × 255² değer = 321.9M aday.
Yöntem: sabit p1 için (b1 × sonraki pozisyonlar × b2) vektör-partisi;
        yamalar bellek-düzeyinde (kapsayan tüm fetch'lerde uygulanır).
"""
import json
import sys
import numpy as np

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import borulari_kur, RESET_EBX, IMG, va2off, W
import v415_1b_tarama as T   # derleyici + tablolar (modül düzeyinde çalışır)

K_ORIG = T.K_ORIG
DK_HEDEF = T.DK_HEDEF
borular = T.borular
N = T.N
EBX_ORIG = T.EBX_ORIG
kapama = T.kapama
baytlar = T.baytlar
ORIG_BYTE = T.ORIG_BYTE
vadimlar = T.vadimlar
U32 = np.uint32

print('\n=== ÇAPRAZ-FETCH 2-BAYT KESİN TARAMA ===')
toplam_aday = 0
hitler = []
BAS_ADIM = T.REKEY_SON

for p1_idx, p1 in enumerate(baytlar[:-1]):
    sonraki = baytlar[p1_idx + 1:]
    n_p2 = len(sonraki)
    # değer ızgaraları: b1 (255) × (p2, b2)
    n = 255 * n_p2 * 255
    # b1: en dış → repeat
    b1 = np.repeat(np.arange(255, dtype=np.uint8), n_p2 * 255)
    # p2: orta → tile-repeat
    p2 = np.tile(np.repeat(np.array(sonraki, dtype=np.uint64), 255), 255)
    b2 = np.tile(np.arange(255, dtype=np.uint8), 255 * n_p2)
    orig1 = ORIG_BYTE[p1]
    orig2 = np.array([ORIG_BYTE[p] for p in sonraki], dtype=np.uint8)
    orig2_t = np.tile(np.repeat(orig2, 255), 255)
    gecerli = (b1 != orig1) & (b2 != orig2_t)
    toplam_aday += int(gecerli.sum())
    # yürüyüş
    ebx = np.full(n, EBX_ORIG[BAS_ADIM], dtype=U32)
    p1_arr = np.full(n, p1, dtype=np.uint64)
    for j in range(BAS_ADIM, N):
        va = vadimlar[j]
        ea, boyut = va.ea, va.boyut
        b4 = np.tile(T.bayt_dizi(ea, 4), (n, 1))
        # p1 yaması (skalar pozisyon)
        d1 = p1 - ea
        if 0 <= d1 < boyut:
            b4[:, d1] = b1
        # p2 yaması (vektör pozisyon)
        icinde = (p2 >= ea) & (p2 < ea + boyut)
        if icinde.any():
            satir = np.nonzero(icinde)[0]
            sutun = (p2[satir] - ea).astype(np.int64)
            b4[satir, sutun] = b2[satir]
        delta, yeni = va.calistir(b4, ebx)
        ebx = yeni
    dk_arr = (ebx.astype(np.uint64) ^ K_ORIG).astype(np.uint32)
    hit = (dk_arr == np.uint32(DK_HEDEF)) & gecerli
    for idx in np.nonzero(hit)[0]:
        hitler.append({'p1': hex(p1), 'b1': hex(int(b1[idx])),
                       'p2': hex(int(p2[idx])), 'b2': hex(int(b2[idx])),
                       'orig1': hex(orig1),
                       'orig2': hex(int(orig2_t[idx]))})
    print(f'  p1={hex(p1)} ({p1_idx+1}/{len(baytlar)-1}): aday={int(gecerli.sum()):,} '
          f'hit={len(hitler)}', flush=True)

print(f'\nTOPLAM aday: {toplam_aday:,} · KESİN hit: {len(hitler)}')
for h in hitler:
    print('  ★', h)
print(f'şans beklentisi: {toplam_aday / 2**32:.4f}')
json.dump({'aday': toplam_aday, 'hit': hitler,
           'sans_beklenti': toplam_aday / 2**32},
          open(f'{W}/v415_1b2_kesin_cift.json', 'w'), indent=1)
print('→ v415_1b2_kesin_cift.json')
