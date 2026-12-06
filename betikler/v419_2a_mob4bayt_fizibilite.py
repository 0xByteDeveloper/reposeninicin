#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-2a: MOB 4-BAYT FİZİBİLİTESİ — Y307/Y308 deseninin MOB'ya aktarımı.

MOB sınıf yapısı (v417_1a motoru): 31 fetch-adımı [329,359] · 100 bayt-yuvası
(her adres TAM BİR KEZ çekilir → kalıcı/geçici yama özdeş) · bütçe-B taraması =
birim dizileri (j,c,pk), c ∈ 1..bz_j, toplam bayt = B · EBP güncellemeleri
ebp_adimlar'da (Y293 iniş modeli: EBP_j = EBP_{j-1} + delta_{j-1}) ·
iniş buda penceresi [0x10000000, 0x10c03000).

YÖNTEM:
  1) Enstrümanlı 1-bayt taraması: 100 birim × 255 değer = 25.500 şerit —
     ölüm fetch-adım-indexi kayıtlı → birim bazlı S_j(d) eğrileri
     (ömür = calistir çağrı sayısı — adim_j ile birebir)
  2) Kohort-DP ağaç modeli (bütçe B=2,3,4):
     canli_b(t) = Σ_{td<t} F(td,b) × S_td(t-td)  [+ orijinal: b=0 hep 1]
     F(t, b+c) += canli_b(t) × C(bz_t, c) × 255^c
     W(B) = Σ F × E[ömür] · C(B) = Σ F × S_td(son adımda canlı)
  3) KALİBRASYON: B=3 DP ↔ V418 ölçümü (330 birim, W=9.679e10) → oran
     B=4 projeksiyonuna uygulanır
  4) Hüküm: W4 / ölçülen hız (9.0e6 şerit/sn, 2 shard) + beklenen k-hit
"""
import json
import sys
import time
from math import comb

import numpy as np

U32 = np.uint32
t0 = time.time()

# ---- v417_1a yapıları (tarama bloklarından önce kes) ----
kod = open('/home/z/my-project/scripts/v417_1a_ucbayt_kesin.py').read()
kes = kod.split("if MOD == 'kontrol':")[0]
sys.argv = ['v417_1a_ucbayt_kesin.py', 'fiz']
g = {'__name__': 'v419_2a_fiz', '__file__':
     '/home/z/my-project/scripts/v417_1a_ucbayt_kesin.py'}
exec(compile(kes, 'v417_1a_kesik', 'exec'), g)

N = g['N']
vadimlar = g['vadimlar']
adim_fetch = g['adim_fetch']
ORIG_B4 = g['ORIG_B4']
ORIG_BYTE = g['ORIG_BYTE']
EBX_ORIG = g['EBX_ORIG']
EBP_ORIG_DIZI = g['EBP_ORIG_DIZI']
D_ORIG = g['D_ORIG']
ebp_adimlar = g['ebp_adimlar']
IMG_LO, IMG_HI = g['IMG_LO'], g['IMG_HI']
eksen = g['eksen']
K_TASARIM_TAM = g['K_TASARIM_TAM']
W_DIR = g['W']

FETCH_STEPS = sorted(adim_fetch)
T = len(FETCH_STEPS)
t_idx = {j: i for i, j in enumerate(FETCH_STEPS)}
BZ = [adim_fetch[j][1] for j in FETCH_STEPS]
print(f'yapılar hazır ({time.time()-t0:.0f} sn) · fetch-adım {T} '
      f'({FETCH_STEPS[0]}-{FETCH_STEPS[-1]}) · yuva Σbz={sum(BZ)}')

# ==================== 1) ENSTRÜMANLI 1-BAYT TARAMASI ====================
print('\n1) enstrümanlı 1-bayt taraması (25.500 şerit, ölüm kaydı)...',
      flush=True)
birimler1 = [(j, slot) for j in FETCH_STEPS
             for slot in range(adim_fetch[j][1])]
assert len(birimler1) == 100, len(birimler1)

# aday tablosarı: değer + yuva (global aday indexi = birim*255 + değer-sırası)
deger_tablo = np.zeros(len(birimler1) * 255, dtype=np.uint8)
yuva_tablo = np.zeros(len(birimler1) * 255, dtype=np.int64)
for k, (j, slot) in enumerate(birimler1):
    vs = eksen(ORIG_BYTE[adim_fetch[j][2][slot]])
    deger_tablo[k * 255:(k + 1) * 255] = vs
    yuva_tablo[k * 255:(k + 1) * 255] = slot

dogum_t = np.full(len(birimler1) * 255, -1, dtype=np.int32)
olum_t = np.full(len(birimler1) * 255, -2, dtype=np.int32)
son_ebx = np.zeros(len(birimler1) * 255, dtype=U32)

ebx_a = np.empty(0, dtype=U32)
ebp_a = np.empty(0, dtype=U32)
dp_a = np.empty(0, dtype=U32)
id_a = np.empty(0, dtype=np.int64)

for t_i, j in enumerate(FETCH_STEPS):
    dogan_k = [k for k, (jj, sl) in enumerate(birimler1) if jj == j]
    if dogan_k:
        lo_ids = [k * 255 for k in dogan_k]
        hi_ids = [(k + 1) * 255 for k in dogan_k]
        yeni_id = np.concatenate(
            [np.arange(a, b, dtype=np.int64)
             for a, b in zip(lo_ids, hi_ids)])
        ebx_a = np.concatenate(
            [ebx_a, np.full(len(yeni_id), EBX_ORIG[j], dtype=U32)])
        ebp_a = np.concatenate(
            [ebp_a, np.full(len(yeni_id), EBP_ORIG_DIZI[j], dtype=U32)])
        dp_a = np.concatenate(
            [dp_a, np.full(len(yeni_id), D_ORIG[j - 1], dtype=U32)])
        id_a = np.concatenate([id_a, yeni_id])
        dogum_t[yeni_id] = t_i
    if len(ebx_a) == 0:
        continue
    b4 = np.tile(ORIG_B4[j], (len(ebx_a), 1))
    # yama: YALNIZ bu adımda doğanlara (her adres bir kez çekilir)
    yeniler = dogum_t[id_a] == t_i
    if yeniler.any():
        b4[np.nonzero(yeniler)[0], yuva_tablo[id_a[yeniler]]] = \
            deger_tablo[id_a[yeniler]]
    # adim_j semantiği: EBP güncellemesi + buda ÖNCE, sonra calistir
    if (j + 1) in ebp_adimlar:
        ebp_a = (ebp_a + dp_a).astype(U32)
        m = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
        if not m.all():
            olum_t[id_a[~m]] = t_i
            if not m.any():
                ebx_a, ebp_a, dp_a, id_a = (ebx_a[:0], ebp_a[:0],
                                             dp_a[:0], id_a[:0])
                continue
            ebx_a, ebp_a, dp_a, id_a, b4 = (ebx_a[m], ebp_a[m],
                                             dp_a[m], id_a[m], b4[m])
    delta, yeni = vadimlar[j].calistir(b4, ebx_a)
    ebx_a, dp_a = yeni, delta

if len(ebx_a):
    son_ebx[id_a] = ebx_a
biten = np.nonzero(olum_t == -2)[0]
olum_t[biten] = -1
hit1 = int(np.sum(son_ebx == U32(K_TASARIM_TAM)))
print(f'   bitti: {len(biten)}/{len(olum_t)} şerit yürüyüşü bitirdi '
      f'({time.time()-t0:.0f} sn)')
print(f'   1-bayt k-hit (çapraz doğrulama; V416 kapanışı: 0): {hit1}')

# ---- birim bazlı S eğrileri: Sv[d] = P(ömür ≥ d+1) (d fetch-adımı uzaklık) ----
S_birim = {}      # birim k → [Sv(0..T-1-td)]
E_omur_birim = {}
omur_hepsi = np.zeros(len(birimler1) * 255, dtype=np.int64)
for k in range(len(birimler1)):
    lo, hi = k * 255, (k + 1) * 255
    dg = int(dogum_t[lo])
    ol = olum_t[lo:hi]
    # ömür = calistir çağrı sayısı: öldüyse (ölüm adımında çağrı YOK):
    #   çağrılar dg..ölüm-1 → ömür = ölüm - dg ; bitiyse T - dg
    omur = np.where(ol == -1, T - dg, np.maximum(ol - dg, 0))
    omur_hepsi[lo:hi] = omur
    Sv = [round(float((omur >= d + 1).mean()), 6) for d in range(T - dg)]
    S_birim[k] = Sv
    E_omur_birim[k] = float(omur.mean())

dogus_birimleri = {}
for k, (j, slot) in enumerate(birimler1):
    dogus_birimleri.setdefault(t_idx[j], []).append(k)

S_genel = [round(float((omur_hepsi >= d + 1).mean()), 6) for d in range(12)]
print(f'   S(d) genel: S(0)={S_genel[0]} · S(1)={S_genel[1]} · '
      f'S(2)={S_genel[2]} · S(5)={S_genel[4]} · S(10)={S_genel[9]}')
print(f'   E[ömür]={omur_hepsi.mean():.3f} fetch-adımı · '
      f'biten oranı={len(biten)/len(olum_t):.5f}')

# doğrulama: genel biten oranı = V416 1-bayt kapanışıyla tutarlı olmalı
# (V416: MOB 1-bayt 0 hit — yukarıda hit1 ile kontrol edildi)

# ==================== 2) KOHORT-DP AĞAÇ MODELİ ====================
print('\n2) kohort-DP ağaç modeli (bütçe 2/3/4)...', flush=True)


def S_t(t_dogum, d):
    """t_dogum'da doğan birimlerin d uzaklığında calistir yapma olasılığı."""
    ks = dogus_birimleri.get(t_dogum, [])
    if not ks:
        return 0.0
    degerler = []
    for k in ks:
        Sv = S_birim[k]
        degerler.append(Sv[d] if d < len(Sv) else 0.0)
    return float(np.mean(degerler))


def E_adim_t(t_dogum):
    """t_dogum'da doğan birimlerin beklenen ömrü (fetch-adımı)."""
    ks = dogus_birimleri.get(t_dogum, [])
    return float(np.mean([E_omur_birim[k] for k in ks]))


def dp_model(B):
    kohort = {}                      # (t_dogum, b) → doğum sayısı
    for t in range(T):
        # canlı b-baytlı şerit sayısı (t'de forklamaya hazır)
        canli = [0.0] * (B + 1)
        canli[0] = 1.0               # orijinal yürüyüş — hep canlı
        for (td, b), sayi in kohort.items():
            if b < B and td < t:
                canli[b] += sayi * S_t(td, t - td)
        # t'de doğumlar
        for b_top in range(1, B + 1):
            toplam = 0.0
            for b_once in range(0, b_top):
                c = b_top - b_once
                if c > BZ[t] or canli[b_once] <= 0:
                    continue
                toplam += canli[b_once] * comb(BZ[t], c) * (255.0 ** c)
            if toplam > 0:
                kohort[(t, b_top)] = kohort.get((t, b_top), 0.0) + toplam
    W = 0.0
    Cb = 0.0
    Ftop = 0.0
    for (td, b), sayi in kohort.items():
        W += sayi * E_adim_t(td)
        Cb += sayi * S_t(td, T - 1 - td)
        Ftop += sayi
    return kohort, Ftop, W, Cb


sonuclar = {}
for B in (2, 3, 4):
    kohort, Ftop, W, Cb = dp_model(B)
    sonuclar[B] = {'F_dogum': Ftop, 'W_serit_adim': W, 'C_biten': Cb,
                   'beklenen_k_hit': Cb / 2 ** 32,
                   'kohort_sayisi': len(kohort)}
    print(f'   B={B}: doğum={Ftop:.4e} · W={W:.4e} şerit-adım · '
          f'C={Cb:.4e} biten · E[k-hit]={Cb/2**32:.3e} '
          f'({time.time()-t0:.0f} sn)')

# ==================== 3) KALİBRASYON + HÜKÜM ====================
print('\n3) kalibrasyon ve hüküm...', flush=True)
W3_olcum = 96794608034.0        # V418: 330 birim (2 shard) toplam şerit-adım
W3_model = sonuclar[3]['W_serit_adim']
oran3 = W3_olcum / W3_model
W4_duz = sonuclar[4]['W_serit_adim'] * oran3
C4_duz = sonuclar[4]['C_biten'] * oran3
hiz = 9.0e6                     # V418 ölçümü: 2 shard ~9.0e6 şerit/sn
saat = W4_duz / hiz / 3600
print(f'   B=3 kalibrasyon: model {W3_model:.4e} ↔ ölçüm {W3_olcum:.4e} '
      f'→ oran {oran3:.3f}')
print(f'   B=4 düzeltilmiş: W4={W4_duz:.4e} şerit-adım · C4={C4_duz:.4e} · '
      f'E[k-hit]={C4_duz/2**32:.3e}')
print(f'   süre: {saat:.0f} saat = {saat/24:.1f} gün @ {hiz:.1e} şerit/sn')
budasiz_dogum = comb(100, 4) * 255.0 ** 4
budasiz_W = budasiz_dogum * T
print(f'   budsız cebirsel uzay: doğum={budasiz_dogum:.4e} · '
      f'W={budasiz_W:.4e} ({budasiz_W/hiz/3600:.0f} saat)')

json.dump({
    'mod': 'V419-2a MOB 4-bayt fizibilite (Y307/Y308 deseninin aktarımı)',
    'yapi': {'fetch_adim': T, 'yuva': int(sum(BZ)),
             'bz_dagilimi': BZ},
    'bir_bayt': {'aday': int(len(olum_t)), 'biten': int(len(biten)),
                 'k_hit_capraz': hit1,
                 'S_genel_0_11': S_genel,
                 'E_omur_fetch_adim': float(omur_hepsi.mean()),
                 'biten_orani': len(biten) / len(olum_t)},
    'dp': {str(B): {k: v for k, v in r.items()}
           for B, r in sonuclar.items()},
    'kalibrasyon': {'W3_olcum': W3_olcum, 'W3_model': W3_model,
                    'oran': oran3},
    'hukum': {'W4_duzeltilmis': W4_duz, 'C4_duzeltilmis': C4_duz,
              'beklenen_k_hit_4bayt': C4_duz / 2 ** 32,
              'saat_2shard': saat, 'gun': saat / 24,
              'budasiz_dogum': budasiz_dogum, 'budasiz_W': budasiz_W,
              'hiz_serit_sn': hiz},
    'sure_sn': round(time.time() - t0, 1),
}, open(f'{W_DIR}/v419_2a_mob4bayt_fizibilite.json', 'w'), indent=1)
print(f'\n→ v419_2a_mob4bayt_fizibilite.json ({time.time()-t0:.0f} sn)')
