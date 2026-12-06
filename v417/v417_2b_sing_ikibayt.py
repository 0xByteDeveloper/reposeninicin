#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-2b: SING 2-BAYT SINIF KAPANIŞI — C(2606,2)×255² ≈ 2.2e11 uzayın
iniş-budalı kesin taraması (+ budsız karşıolgusal mod).

YAPISAL KISIT — SING İNİŞ MODELİ (Y298): EBP_j = EBP_{j-1} + delta_{j-1}·[iniş];
yamalı yürüyüşte iniş ∈ imaj. Ölçülen güç: ilk inişte ~%95,4 ölüm.

YÖNTEM: seviye-1 toplu iş + her pipe j2'de fork (canlı-seviye-1 × P(j2)×255)
→ blok başına sonek (j2..818) + iniş buda + k kontrolü.
j1 == j2 durumunda p2 > p1 (çift sayım yok). p2 ≠ p1 her zaman.

POZİTİF KONTROL: s1+s2 bileşik yama k = 0x8704a541 (skalar) — budsız modda,
seviye-1/2 kısıtlı bulunmalı.

Kullanım:
  python3 v417_2b_sing_ikibayt.py kontrol
  python3 v417_2b_sing_ikibayt.py tara          # iniş-budalı
  python3 v417_2b_sing_ikibayt.py tara-budasiz  # karşıolgusal (budsız)
"""
import json
import sys
import time
import importlib.util
import numpy as np

spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)

U32 = v2a.U32
IMG_LO, IMG_HI = v2a.IMG_LO, v2a.IMG_HI
INIS = v2a.INIS
N = v2a.N
EBX_ORIG = v2a.EBX_ORIG
EBP_GIRIS = v2a.EBP_GIRIS
vadimlar = v2a.vadimlar
FETCH_B4, FETCH_BZ = v2a.FETCH_B4, v2a.FETCH_BZ
INJEKSIYON = v2a.INJEKSIYON
adaylar = v2a.adaylar
K_TASARIM = v2a.K_TASARIM
ORIG_BYTE = v2a.ORIG_BYTE
kapsam = v2a.kapsam
FETCH_EA = [a.fetch['ea'] for a in v2a.borular]

MOD = sys.argv[1] if len(sys.argv) > 1 else 'tara'
BUDAKLI = MOD != 'tara-budasiz'
CHUNK = 2_000_000
W = '/home/z/my-project/work/v393'
K_HEDEF = K_TASARIM

P_ILK = {}
for p in v2a.UZAY:
    P_ILK.setdefault(min(kapsam[p]), []).append(p)
for j in P_ILK:
    P_ILK[j] = sorted(P_ILK[j])

HITS = []
ISTAT = {'fork_serit': 0, 'sonek_adim': 0, 'blok': 0, 'seviye1_olen': 0}


def sonek(ebx, ebp, pos1, val1, ilk1, pos2, val2, j2):
    """Fork şeritlerinin soneki (j2..818): çift yama + iniş buda + k kontrol."""
    for i in range(j2, N):
        bz = FETCH_BZ[i]
        n = len(ebx)
        bz4 = np.zeros((n, 4), dtype=np.uint8)
        bz4[:, :bz] = FETCH_B4[i]
        ea_i = FETCH_EA[i]
        m1 = (pos1 >= ea_i) & (pos1 < ea_i + bz)
        if m1.any():
            sat = np.nonzero(m1)[0]
            bz4[sat, pos1[sat] - ea_i] = val1[sat]
        m2 = (pos2 >= ea_i) & (pos2 < ea_i + bz)
        if m2.any():
            sat = np.nonzero(m2)[0]
            bz4[sat, pos2[sat] - ea_i] = val2[sat]
        d, yeni = vadimlar[i].calistir(bz4, ebx)
        ISTAT['sonek_adim'] += n
        ebx = yeni
        if (i + 2) in INIS:
            ebp = (ebp + d).astype(U32)
            if BUDAKLI:
                msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
                if not msk.any():
                    return
                if not msk.all():
                    ebx, ebp = ebx[msk], ebp[msk]
                    pos1, val1 = pos1[msk], val1[msk]
                    ilk1 = ilk1[msk]
                    pos2, val2 = pos2[msk], val2[msk]
    if len(ebx):
        for i in np.nonzero(ebx == U32(K_HEDEF))[0]:
            HITS.append({'p1': hex(int(pos1[i])), 'v1': int(val1[i]),
                         'p2': hex(int(pos2[i])), 'v2': int(val2[i]),
                         'j1': int(ilk1[i]), 'j2': int(j2)})


def tara(seviye1_kisit=None, seviye2_kisit=None):
    ebx_a = np.empty(0, dtype=U32)
    ebp_a = np.empty(0, dtype=U32)
    pos1_a = np.empty(0, dtype=np.int64)
    val1_a = np.empty(0, dtype=np.uint8)
    ilk1_a = np.empty(0, dtype=np.int64)
    for j in range(N):
        # (1) seviye-1 enjeksiyon (i0 == j)
        if j in INJEKSIYON:
            lo, hi = INJEKSIYON[j]
            ps = np.array([adaylar[k][0] for k in range(lo, hi)], dtype=np.int64)
            vs = np.array([adaylar[k][1] for k in range(lo, hi)], dtype=np.uint8)
            if seviye1_kisit is not None:
                msk = np.isin(ps, list(seviye1_kisit))
                ps, vs = ps[msk], vs[msk]
            if len(ps):
                ebx_a = np.concatenate([ebx_a, np.full(len(ps), EBX_ORIG[j],
                                                       dtype=U32)])
                ebp_a = np.concatenate([ebp_a, np.full(len(ps), EBP_GIRIS[j],
                                                       dtype=U32)])
                pos1_a = np.concatenate([pos1_a, ps])
                val1_a = np.concatenate([val1_a, vs])
                ilk1_a = np.concatenate([ilk1_a, np.full(len(ps), j,
                                                         dtype=np.int64)])
        # (2) seviye-2 fork (j2 == j) — seviye-1'in j GİRİŞ durumundan
        if len(ebx_a) and j in P_ILK:
            cocuk_p, cocuk_v = [], []
            for p2 in P_ILK[j]:
                if seviye2_kisit is not None and p2 not in seviye2_kisit:
                    continue
                for v2 in range(256):
                    if v2 != ORIG_BYTE[p2]:
                        cocuk_p.append(p2)
                        cocuk_v.append(v2)
            if cocuk_p:
                cocuk_p = np.array(cocuk_p, dtype=np.int64)
                cocuk_v = np.array(cocuk_v, dtype=np.uint8)
                n1, m = len(ebx_a), len(cocuk_p)
                toplam = n1 * m
                ISTAT['fork_serit'] += toplam
                for blok_bas in range(0, toplam, CHUNK):
                    blok_son = min(blok_bas + CHUNK, toplam)
                    ISTAT['blok'] += 1
                    idx = np.arange(blok_bas, blok_son)
                    ebeveyn = idx // m
                    cocuk = idx % m
                    p1_b = pos1_a[ebeveyn]
                    p2_b = cocuk_p[cocuk]
                    gecerli = (p2_b != p1_b)
                    ayni_pipe = ilk1_a[ebeveyn] == j
                    gecerli &= (~ayni_pipe | (p2_b > p1_b))
                    if not gecerli.any():
                        continue
                    sonek(ebx_a[ebeveyn][gecerli], ebp_a[ebeveyn][gecerli],
                          p1_b[gecerli], val1_a[ebeveyn][gecerli],
                          ilk1_a[ebeveyn][gecerli], p2_b[gecerli],
                          cocuk_v[cocuk][gecerli], j)
        # (3) seviye-1 işleme
        if len(ebx_a) == 0:
            continue
        bz = FETCH_BZ[j]
        bz4 = np.zeros((len(ebx_a), 4), dtype=np.uint8)
        bz4[:, :bz] = FETCH_B4[j]
        ea_j = FETCH_EA[j]
        m1 = (pos1_a >= ea_j) & (pos1_a < ea_j + bz)
        if m1.any():
            sat = np.nonzero(m1)[0]
            bz4[sat, pos1_a[sat] - ea_j] = val1_a[sat]
        d, yeni = vadimlar[j].calistir(bz4, ebx_a)
        ISTAT['sonek_adim'] += len(ebx_a)
        ebx_a = yeni
        if (j + 2) in INIS:
            ebp_a = (ebp_a + d).astype(U32)
            if BUDAKLI:
                msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
                ISTAT['seviye1_olen'] += int((~msk).sum())
                if not msk.any():
                    ebx_a = ebx_a[:0]; ebp_a = ebp_a[:0]
                    pos1_a = pos1_a[:0]; val1_a = val1_a[:0]
                    ilk1_a = ilk1_a[:0]
                    continue
                if not msk.all():
                    ebx_a, ebp_a = ebx_a[msk], ebp_a[msk]
                    pos1_a, val1_a = pos1_a[msk], val1_a[msk]
                    ilk1_a = ilk1_a[msk]


if MOD == 'kontrol':
    K_HEDEF = 0x8704a541
    BUDAKLI = False
    print('KONTROL: s1+s2 bileşik (k=0x8704a541) — budsız, kisitli...', flush=True)
    t0 = time.time()
    tara(seviye1_kisit={0x1070ec00}, seviye2_kisit={0x1070ec23})
    print(f'HIT: {len(HITS)} (1 olmalı) · {time.time()-t0:.0f} sn · {ISTAT}')
    for h in HITS[:10]:
        k_d = v2a.skalar_tam({int(h['p1'], 16): h['v1'], int(h['p2'], 16): h['v2']})
        h['k_skalar'] = hex(k_d)
        h['dogrulandi'] = k_d == K_HEDEF
        print('  ★', h)
    json.dump({'hit': HITS, 'mod': 'kontrol'},
              open(f'{W}/v417_2b_kontrol_sonuc.json', 'w'), indent=1)
    sys.exit(0)

print(f'TARAMA ({"iniş-budalı" if BUDAKLI else "budasız"}) · hedef k=0x{K_HEDEF:08x}',
      flush=True)
t0 = time.time()
tara(None)
print(f'bitti: HIT {len(HITS)} · {ISTAT} · {time.time()-t0:.0f} sn')
for h in HITS[:30]:
    k_d = v2a.skalar_tam({int(h['p1'], 16): h['v1'], int(h['p2'], 16): h['v2']})
    h['k_skalar'] = hex(k_d)
    h['dogrulandi'] = k_d == K_HEDEF
    print(f"  ★ p1={h['p1']}:0x{h['v1']:02x} + p2={h['p2']}:0x{h['v2']:02x} "
          f"(adım {h['j1']+1}+{h['j2']+1}) → k=0x{k_d:08x} "
          f"{'✓' if h['dogrulandi'] else '✗'}")
json.dump({'hit': HITS, 'istat': ISTAT, 'budakli': BUDAKLI,
           'k_hedef': hex(K_HEDEF), 'sure_sn': round(time.time() - t0, 1)},
          open(f'{W}/v417_2b_sing_ikibayt.json', 'w'), indent=1, ensure_ascii=False)
print('→ v417_2b_sing_ikibayt.json')
