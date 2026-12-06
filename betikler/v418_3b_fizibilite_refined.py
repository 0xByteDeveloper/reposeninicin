#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-3b: SING ≥3-bayt fizibilite — REFINED model.
3a'nın ortalama-S eğrisi yerine:
  - L1_alive(j): adım j'de canlı seviye-1 şerit sayısı — ÖLÇÜMDEN kesin
  - F_2_exact(j) = A(j) × L1_alive(j) — 2-bayt fork sayısının kesin modeli
    (v417_2b'nin ölçtüğü 2.077e9 ile doğrulanır)
  - S(d|ℓ): sıradaki inişe ℓ adım kala doğan kohortların sağkalımı
    (çığ-dönem kohort yapısı)
  - F_3/W_3/C_3: kohort-gruplu S ile + 3a kalibrasyon oranıyla aralık tahmini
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

U32 = v2a.U32
N = v2a.N
INIS = v2a.INIS
IMG_LO, IMG_HI = v2a.IMG_LO, v2a.IMG_HI
vadimlar = v2a.vadimlar
FETCH_B4, FETCH_BZ = v2a.FETCH_B4, v2a.FETCH_BZ
INJEKSIYON = v2a.INJEKSIYON
PIPE_PATCH = v2a.PIPE_PATCH
EBX_ORIG, EBP_GIRIS = v2a.EBX_ORIG, v2a.EBP_GIRIS
adaylar = v2a.adaylar

print(f'motor hazır ({time.time()-t0:.0f} sn) · N={N} · aday={len(adaylar)}',
      flush=True)

# ---- enstrümanlı tarama (3a ile aynı — ölüm adımı kaydı) ----
ebx_a = np.empty(0, dtype=U32)
ebp_a = np.empty(0, dtype=U32)
id_a = np.empty(0, dtype=np.int64)
dogum = np.full(len(adaylar), -1, dtype=np.int32)
olum = np.full(len(adaylar), -2, dtype=np.int32)

for i in range(N):
    if i in INJEKSIYON:
        lo, hi = INJEKSIYON[i]
        ebx_a = np.concatenate([ebx_a, np.full(hi - lo, EBX_ORIG[i], dtype=U32)])
        ebp_a = np.concatenate([ebp_a, np.full(hi - lo, EBP_GIRIS[i], dtype=U32)])
        id_a = np.concatenate([id_a, np.arange(lo, hi, dtype=np.int64)])
        dogum[lo:hi] = i
    if len(ebx_a) == 0:
        continue
    bz = FETCH_BZ[i]
    bz4 = np.zeros((len(ebx_a), 4), dtype=np.uint8)
    bz4[:, :bz] = FETCH_B4[i]
    pp = PIPE_PATCH[i]
    if pp is not None and len(id_a):
        yer = np.searchsorted(id_a, pp[:, 0])
        yer = np.clip(yer, 0, len(id_a) - 1)
        gecerli = id_a[yer] == pp[:, 0]
        yy = yer[gecerli]
        bz4[yy, pp[gecerli, 1]] = pp[gecerli, 2].astype(np.uint8)
    d, yeni = vadimlar[i].calistir(bz4, ebx_a)
    ebx_a = yeni
    if (i + 2) in INIS:
        ebp_a = (ebp_a + d).astype(U32)
        msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
        if not msk.all():
            olen_id = id_a[~msk]
            olum[olen_id] = i
            if not msk.any():
                ebx_a, ebp_a, id_a = ebx_a[:0], ebp_a[:0], id_a[:0]
                continue
            ebx_a, ebp_a, id_a = ebx_a[msk], ebp_a[msk], id_a[msk]

biten = np.nonzero(olum == -2)[0]
olum[biten] = -1
print(f'tarama bitti ({time.time()-t0:.0f} sn) · biten={len(biten)}', flush=True)

# ---- kesin A(j) ve L1_alive(j) ----
A = np.zeros(N + 1, dtype=np.int64)
for i0 in dogum:
    A[i0] += 1

L1_alive = np.zeros(N + 1, dtype=np.int64)
for k in range(len(adaylar)):
    dg = int(dogum[k])
    son = N if olum[k] == -1 else int(olum[k])
    L1_alive[dg:son + 1] += 1      # dg..son aralığında canlı (dg dahil)

F2_exact = int(np.sum(A * L1_alive))
print(f'F_2 KESİN model: {F2_exact:.4g} · v417_2b ölçümü: 2.0769e9 · '
      f'oran {F2_exact/2.0769e9:.3f}')

# ---- kohort-gruplu S(d|ℓ): sıradaki inişe uzaklık ℓ ----
inis_sirali = sorted(INIS)          # 1-bazlı iniş adımları (i+2)
def siradaki_inis(j):
    """0-bazlı adım j sonrasındaki ilk inişin (i+2) değeri."""
    for x in inis_sirali:
        if x - 2 >= j:
            return x - 2
    return N

# her doğum adımı için ℓ hesapla
ell = {}
for j in range(N + 1):
    if A[j] > 0:
        ell[j] = siradaki_inis(j) - j

gruplar = {}
for k in range(len(adaylar)):
    dg = int(dogum[k])
    l = min(ell[dg], 3)   # ℓ=1,2,3+ grupları
    omur = (N if olum[k] == -1 else int(olum[k])) - dg
    gruplar.setdefault(l, []).append(omur)

S_grup = {}
for l, omurler in gruplar.items():
    o = np.array(omurler)
    n = len(o)
    S_grup[l] = {'n': n,
                 'S': [round(float((o >= d).mean()), 6) for d in range(0, 31)],
                 'E_omur': round(float(o.mean()), 4)}
print('kohort S(d|ℓ):')
for l in sorted(S_grup):
    s = S_grup[l]
    print(f"  ℓ={l}: n={s['n']} · E[ömür]={s['E_omur']} · "
          f"S(1..5)={s['S'][1:6]}")

# ---- F_3 modeli: kohort-gruplu S ile ----
# F_2(j) = A(j) × L1_alive(j)  (kesin)
# L2_alive(j3) = Σ_{j2<j3} F_2(j2) × S_{ℓ(j2)}(j3-j2)
# F_3(j) = A(j) × L2_alive(j)
F2 = A * L1_alive
L2_alive = np.zeros(N + 1)
for j2 in range(N + 1):
    if F2[j2] == 0:
        continue
    l = min(ell[j2], 3)
    Sv = np.array(S_grup[l]['S'])       # 0..30
    for j3 in range(j2 + 1, min(j2 + 31, N + 1)):
        L2_alive[j3] += F2[j2] * Sv[j3 - j2]
F3 = A * L2_alive
F3_top = float(F3.sum())

# W_3: her F_3 doğumu için E[ömür|ℓ]
W3 = 0.0
for j in range(N + 1):
    if F3[j] > 0:
        W3 += F3[j] * S_grup[min(ell[j], 3)]['E_omur']
C3 = 0.0
for j in range(N + 1):
    if F3[j] > 0:
        kalan = N - j
        l = min(ell[j], 3)
        Sv = S_grup[l]['S']
        s_bit = Sv[30] if kalan >= 30 else Sv[kalan]
        C3 += F3[j] * s_bit

print(f'\nF_3 (3-bayt fork doğumları): {F3_top:.4e}')
print(f'W_3 (3-bayt sonek şerit-adım): {W3:.4e}')
print(f'C_3 (3-bayt yürüyüş-biten): {C3:.4e} · beklenen k-hit: {C3/2**32:.2f}')

# kalibrasyon oranıyla düzeltilmiş aralık
oran_F2 = 2.0769e9 / max(1, F2_exact)
print(f'F_2 kalibrasyon oranı (ölçüm/kesin-model): {oran_F2:.3f}')
print(f'W_3 düzeltilmiş: {W3*1.34:.3e} (3a W2 oranı) — '
     f'{W3*1.34/3.0e7/3600:.1f} sa (3e7 adım/sn, tek çekirdek)')
print(f'C_3 düzeltilmiş: {C3*oran_F2:.3e}')

json.dump({
    'mod': 'V418-3b refined',
    'F2_exact_model': F2_exact, 'F2_olcum': 2076872745,
    'oran': oran_F2,
    'S_grup': S_grup,
    'F3_top': F3_top, 'W3': W3, 'C3': C3,
    'W3_duzeltilmis': W3 * 1.34, 'C3_duzeltilmis': C3 * oran_F2,
    'beklenen_k_hit_3bayt': C3 * oran_F2 / 2**32,
}, open('/home/z/my-project/work/v393/v418_3b_fizibilite_refined.json', 'w'),
    indent=1)
print('→ v418_3b_fizibilite_refined.json')
