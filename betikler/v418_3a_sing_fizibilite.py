#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-3a: SING ≥3-BAYT FİZİBİLİTE MODELİ — ölçülmüş iniş-buda gücüyle
ağaç maliyet modellemesi (kullanıcı V418 önerisi madde 3).

YÖNTEM:
  1) Enstrümanlı 1-bayt taraması: tüm 664.530 (p,v) adayı vektörel oynat,
     iniş-budası AÇIK; her şeridin ölüm adımını (veya bitişini) kaydet.
  2) Ölçüm: doğum adımı i0'ya göre S(d) = P(doğumdan d adım sonra canlı)
     sağkalım eğrisi; kohort bazlı A(j) doğum dağılımı (kesin sayım).
  3) Kalibrasyon: model C_1 (biten aday) ölçülen 3.352'ye; F_2 (fork şeridi)
     ölçülen 2,08e9'a; W_2 (sonek şerit-adım) ölçülen 3,65e9'a denk gelmeli.
  4) Ekstrapolasyon: F_3, W_3, C_3 (+4-bayt) — ölçülen hızlarla süre tahmini.

Ağaç modeli (dal-budama süreç):
  A(j)  = adım j'de doğan seviye-1 şerit sayısı (p ilk-okuma adımı j)
  F_1(j) = A(j)
  F_c(j) = A(j) × Σ_{j'<j} F_{c-1}(j') × S(j-j')    (c-bayt doğumlar)
  W_c    = Σ_j F_c(j) × Σ_{d≥1} min(S(d), N-j sınırı)
  C_c    = Σ_j F_c(j) × S(N-j)                       (yürüyüşü bitiren)
S(d) ikinci/üçüncü yama şeritleri için de aynı istatistiğe sahip (rastgele
bayt yaması) — tek değişmezlik varsayımı budur ve 1↔2-bayt kalibrasyonu
onu sınar.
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
K_GOZLENEN = v2a.K_GOZLENEN

print(f'motor hazır ({time.time()-t0:.0f} sn) · N={N} · aday={len(adaylar)}',
      flush=True)

# ---- 1) enstrümanlı tarama: ölüm adımı kaydı ----
ebx_a = np.empty(0, dtype=U32)
ebp_a = np.empty(0, dtype=U32)
id_a = np.empty(0, dtype=np.int64)
dogum = np.full(len(adaylar), -1, dtype=np.int32)   # aday -> doğum adımı
olum = np.full(len(adaylar), -2, dtype=np.int32)    # aday -> ölüm adımı (-1=bitirdi)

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

biten = np.nonzero(olum == -2)[0]      # hiç ölmeyen (kalan canlı) = bitirdi
olum[biten] = -1
print(f'tarama bitti ({time.time()-t0:.0f} sn) · biten={len(biten)} '
      f'(ölçülen 3352 beklenir) · ölen={len(adaylar)-len(biten)}', flush=True)

# ---- 2) S(d) sağkalım eğrisi ve A(j) ----
A = np.zeros(N + 1, dtype=np.int64)      # A[j]: adım j'de doğanlar
for i0 in dogum:
    A[i0] += 1

maks_d = N
S_top = np.zeros(maks_d + 1, dtype=np.int64)   # S_top[d] = #(dogum+d'de canlı)
canli_top = np.zeros(maks_d + 1, dtype=np.int64)
for k in range(len(adaylar)):
    dg = int(dogum[k])
    if olum[k] == -1:
        omur = N - dg
    else:
        omur = int(olum[k]) - dg
    if omur > 0:
        S_top[1:omur + 1] += 1     # d=1..ömür canlı
    canli_top[0] += 1
# normalize: her d için canlı sayısı / toplam aday
S = np.zeros(maks_d + 1)
n_aday = len(adaylar)
for d in range(1, maks_d + 1):
    S[d] = S_top[d] / n_aday
S[0] = 1.0

# ---- 3) ağaç modeli + kalibrasyon ----
def model(c_maks=4):
    """F_c, W_c, C_c hesabı — S(d) tek-eğri varsayımıyla."""
    out = {}
    F_onceki = A.astype(float)     # F_1
    W1 = sum(F_onceki[j] * sum(S[d] for d in range(1, N - j + 1))
             for j in range(N + 1) if F_onceki[j] > 0)
    C1 = sum(F_onceki[j] * S[N - j] for j in range(N + 1) if F_onceki[j] > 0)
    out[1] = {'F': float(F_onceki.sum()), 'W': float(W1), 'C': float(C1)}
    for c in range(2, c_maks + 1):
        # F_c(j) = A(j) × Σ_{j'<j} F_{c-1}(j') × S(j-j')
        # verimli: kümülatif konvolüsyon
        F_yeni = np.zeros(N + 1)
        kalan = F_onceki.copy()    # j'<j'de doğanların toplam ağırlığı yönetimi
        for j in range(N + 1):
            if A[j] == 0:
                continue
            top = 0.0
            for j2 in range(j):
                if F_onceki[j2] > 0:
                    top += F_onceki[j2] * S[j - j2]
            F_yeni[j] = A[j] * top
        W = sum(F_yeni[j] * sum(S[d] for d in range(1, N - j + 1))
                for j in range(N + 1) if F_yeni[j] > 0)
        Cc = sum(F_yeni[j] * S[N - j] for j in range(N + 1) if F_yeni[j] > 0)
        out[c] = {'F': float(F_yeni.sum()), 'W': float(W), 'C': float(Cc)}
        F_onceki = F_yeni
    return out


tM = time.time()
sonuc_model = model(4)
print(f'model ({time.time()-tM:.0f} sn):', flush=True)
for c, v in sonuc_model.items():
    print(f"  {c}-bayt: doğum={v['F']:.3e} · şerit-adım={v['W']:.3e} · "
          f"biten={v['C']:.3e}")

# ---- 4) kalibrasyon karşılaştırma ----
kalibrasyon = {
    'C1_model': sonuc_model[1]['C'],
    'C1_olculen': 3352,
    'F2_model': sonuc_model[2]['F'],
    'F2_olculen_v417_2b': 2076872745,
    'W2_model': sonuc_model[2]['W'],
    'W2_olculen_v417_2b': 3.65e9,
}
print('KALİBRASYON:')
for k, v in kalibrasyon.items():
    print(f'  {k}: {v if isinstance(v, str) else f"{v:.4g}"}')

# ---- 5) süre tahminleri ----
hiz_olculen = 3.65e9 / 927          # v417_2b: şerit-adım/sn
hiz_iyilestirilmis = 3.0e7          # survivor-chunk hedefi (MOB 5,85e7 ref)
tahmin = {}
for c in (2, 3, 4):
    w = sonuc_model[c]['W']
    tahmin[f'{c}bayt'] = {
        'serit_adim': w,
        'saat_mevcut_hiz': w / hiz_olculen / 3600,
        'saat_iyilestirilmis_hiz': w / hiz_iyilestirilmis / 3600,
        'beklenen_biten': sonuc_model[c]['C'],
    }
print('SÜRE TAHMİNİ (tek çekirdek):')
for k, v in tahmin.items():
    print(f"  {k}: {v['serit_adim']:.3e} adım · mevcut hız {v['saat_mevcut_hiz']:.1f} sa "
          f"· iyileştirilmiş {v['saat_iyilestirilmis_hiz']:.1f} sa · "
          f"beklenen biten {v['beklenen_biten']:.3e}")

# ---- 6) S(d) özet istatistik ----
S_ozet = {
    'S_1': S[1], 'S_2': S[2], 'S_3': S[3], 'S_5': S[5], 'S_10': S[10],
    'S_20': S[20], 'S_50': S[50],
    'ortalamah_omur_adim': float(np.mean([max(0, (N if olum[k] == -1 else olum[k]) - dogum[k])
                                    for k in range(len(adaylar))])),
}
print('S(d) eğrisi:', {k: (round(v, 4) if isinstance(v, float) else v)
                       for k, v in S_ozet.items()})

json.dump({
    'mod': 'V418-3a SING >=3-bayt fizibilite',
    'aday': len(adaylar),
    'biten_olculen': int(len(biten)),
    'A_dagilim_ozet': {'toplam': int(A.sum()),
                       'maks_j': int(np.nonzero(A)[0].max()),
                       'ort_aday_basina': float(A[A > 0].mean())},
    'S_egrisi_ilk30': [round(float(x), 6) for x in S[:31]],
    'model': {str(c): v for c, v in sonuc_model.items()},
    'kalibrasyon': kalibrasyon,
    'tahmin': tahmin,
    'S_ozet': S_ozet,
    'hizlar': {'mevcut': hiz_olculen, 'iyilestirilmis_hedef': hiz_iyilestirilmis},
}, open('/home/z/my-project/work/v393/v418_3a_fizibilite_sonuc.json', 'w'),
    indent=1)
print('\n→ work/v393/v418_3a_fizibilite_sonuc.json')
