#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-2c: SING 3-BAYT SINIF TARAMASI (iniş-budalı) — survivor-chunk +
kontrol-noktası + 2 shard. V418 fizibilite modelinin (3a/3b) uygulaması.

Uzay: 2606 bayt atfüzyon uzayı · hedef k=K_TASARIM=0x0702c7c1 (Δk_sing).
Model beklentisi (3b): fork3 ≈ 2,7e12 · şerit-adım ≈ 7-9,5e12 ·
biten ≈ 1,3e10 · beklenen k-hit ≈ 3,0.

YAPISAL KISIT — İNİŞ MODELİ (Y298, 818/818): EBP_j = EBP_{j-1} +
delta_{j-1}·[iniş]; iniş ∈ imaj [0x10000000, 0x10bf8200).

YÖNTEM (v417_1a deseninin SING uyarlaması):
  - birim = p1 (2606) · erken-j1 önce (pahalı) · 2 shard · JSONL ckpt
  - seviye-1: 255 v1 şeridi j1'de; yürüyüş + iniş buda (k-kontrol: 1-bayt
    kapanışının canlı çapraz doğrulaması — 0 beklenir)
  - P_ILK adımlarında seviye-2 fork (GİRİŞ durumundan; j==j1 → p2>p1)
  - seviye-2 yürüyüş + buda + P_ILK'de seviye-3 fork → KUYRUK
    (k-kontrol: 2-bayt kapanışı çapraz doğrulaması — 0 beklenir)
  - KUYRUK flush: (j) gruplu, ≤2M şeritlik alt-partiler halinde j..818
    sonek (3-pozisyon yama maskesi/adım) + buda + k-kontrol
  - aynı-adım zinciri: fork adımı == doğum adımı → p_yeni > p_son (çift
    sayım yok); p_yeni ∉ mevcut yamalar

POZİTİF KONTROL: yasal 1-bayt taban + yasal 2-bayt uzantı (vektör arama) +
son-iniş-sonrası 3. yama → k skalar bilinir; kısıtlı tarama TEK hit bulmalı.

Kullanım:
  python3 v418_2c_sing_ucbayt.py kontrol
  python3 v418_2c_sing_ucbayt.py tara <shard>
"""
import importlib.util
import json
import os
import sys
import time

import numpy as np

MOD = sys.argv[1] if len(sys.argv) > 1 else 'tara'
SHARD = int(sys.argv[2]) if len(sys.argv) > 2 else 0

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
FETCH_EA = [a.fetch['ea'] for a in v2a.borular]
EBX_ORIG, EBP_GIRIS = v2a.EBX_ORIG, v2a.EBP_GIRIS
ORIG_BYTE = v2a.ORIG_BYTE
UZAY = v2a.UZAY
kapsam = v2a.kapsam
K_TASARIM_GERCEK = v2a.K_TASARIM

W = '/home/z/my-project/work/v393'
CKPT = f'{W}/v418_2c_ckpt_s{SHARD}.jsonl'
SONUC = f'{W}/v418_2c_ucbayt_sonuc_s{SHARD}.json'

P_ILK = {}
for p in UZAY:
    P_ILK.setdefault(min(kapsam[p]), []).append(p)
for j in P_ILK:
    P_ILK[j] = sorted(P_ILK[j])

CHUNK = 2_000_000
KUYRUK_MAX = 2_000_000
FLUSH_PARTI = 2_000_000      # flush içi alt-parti üst sınırı (bellek)

HEDEF_K = [K_TASARIM_GERCEK]   # kontrol modunda değiştirilir (flush okur)

HITS = []
C12_HIT = {'c1': 0, 'c2': 0}   # 1/2-bayt çapraz doğrulama (0 beklenir)
ISTAT = {'fork2': 0, 'fork3': 0, 'serit_adim': 0, 'flush': 0,
         'c1_olen': 0, 'c2_olen': 0, 'c3_olen': 0,
         'c1_biten': 0, 'c2_biten': 0, 'c3_biten': 0}

KUYRUK = []          # (j, ebx, ebp, pos1, val1, pos2, val2, pos3, val3)
KUYRUK_N = 0


def bz4_yap(n, j, pos1, val1, pos2=None, val2=None, pos3=None, val3=None):
    """Adım j fetch penceresine yamaları uygula.
    V418-2e optimizasyonu: dizi maskeleri yerine skalar hızlı-yol — pos bir
    skalarsa (flush gruplarında pos1/pos2 sabit) tek karşılaştırma; dizi ise
    v417_2b mask deseni. np.zeros+n kopya yerine tek kurulum."""
    bz = FETCH_BZ[j]
    bz4 = np.zeros((n, 4), dtype=np.uint8)
    bz4[:, :bz] = FETCH_B4[j]
    ea = FETCH_EA[j]
    son = ea + bz
    if np.isscalar(pos1) or isinstance(pos1, int):
        d = pos1 - ea
        if 0 <= d < bz:
            bz4[:, d] = val1
    else:
        m = (pos1 >= ea) & (pos1 < son)
        if m.any():
            s = np.nonzero(m)[0]
            bz4[s, pos1[s] - ea] = val1[s]
    if pos2 is not None:
        if np.isscalar(pos2) or isinstance(pos2, int):
            d = pos2 - ea
            if 0 <= d < bz:
                bz4[:, d] = val2
        else:
            m = (pos2 >= ea) & (pos2 < son)
            if m.any():
                s = np.nonzero(m)[0]
                bz4[s, pos2[s] - ea] = val2[s]
    if pos3 is not None:
        if np.isscalar(pos3) or isinstance(pos3, int):
            d = pos3 - ea
            if 0 <= d < bz:
                bz4[:, d] = val3
        else:
            m = (pos3 >= ea) & (pos3 < son)
            if m.any():
                s = np.nonzero(m)[0]
                bz4[s, pos3[s] - ea] = val3[s]
    return bz4


def kuyruk_ek(j, ebx, ebp, pos1, val1, pos2, val2, pos3, val3):
    global KUYRUK_N
    if len(ebx) == 0:
        return
    KUYRUK.append((j, ebx, ebp, pos1, val1, pos2, val2, pos3, val3))
    KUYRUK_N += len(ebx)
    if KUYRUK_N >= KUYRUK_MAX:
        kuyruk_flush()


def kuyruk_flush():
    """Seviye-3 sonekleri: j..818 oynat + iniş buda + k-kontrol."""
    global KUYRUK, KUYRUK_N
    if not KUYRUK:
        return
    hedef = HEDEF_K[0]
    grup = {}
    for paket in KUYRUK:
        grup.setdefault(paket[0], []).append(paket[1:])
    KUYRUK, KUYRUK_N = [], 0
    for j in sorted(grup):
        parcalar = grup[j]
        # alt-partiler: toplam şerit ≤ FLUSH_PARTI
        i = 0
        while i < len(parcalar):
            parti = []
            toplam = 0
            while i < len(parcalar) and toplam < FLUSH_PARTI:
                parti.append(parcalar[i])
                toplam += len(parcalar[i][0])
                i += 1
            ebx = np.concatenate([x[0] for x in parti])
            ebp = np.concatenate([x[1] for x in parti])
            pos1 = np.concatenate([x[2] for x in parti])
            val1 = np.concatenate([x[3] for x in parti])
            pos2 = np.concatenate([x[4] for x in parti])
            val2 = np.concatenate([x[5] for x in parti])
            pos3 = np.concatenate([x[6] for x in parti])
            val3 = np.concatenate([x[7] for x in parti])
            ISTAT['flush'] += 1
            for jj in range(j, N):
                bz4 = bz4_yap(len(ebx), jj, pos1, val1, pos2, val2,
                              pos3, val3)
                d, yeni = vadimlar[jj].calistir(bz4, ebx)
                ISTAT['serit_adim'] += len(ebx)
                ebx = yeni
                if (jj + 2) in INIS:
                    ebp = (ebp + d).astype(U32)
                    msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
                    if not msk.all():
                        ISTAT['c3_olen'] += int((~msk).sum())
                        if not msk.any():
                            ebx = ebx[:0]
                            break
                        ebx, ebp = ebx[msk], ebp[msk]
                        pos1, val1 = pos1[msk], val1[msk]
                        pos2, val2 = pos2[msk], val2[msk]
                        pos3, val3 = pos3[msk], val3[msk]
            if len(ebx):
                ISTAT['c3_biten'] += len(ebx)
                for k in np.nonzero(ebx == U32(hedef))[0]:
                    HITS.append({'p1': hex(int(pos1[k])), 'v1': int(val1[k]),
                                 'p2': hex(int(pos2[k])), 'v2': int(val2[k]),
                                 'p3': hex(int(pos3[k])), 'v3': int(val3[k]),
                                 'j_dogum': j})


def eksen(orig):
    return np.array([v for v in range(256) if v != orig], dtype=np.uint8)


def cocuk_tablo(p_listesi):
    cp, cv = [], []
    for p in p_listesi:
        for v in range(256):
            if v != ORIG_BYTE[p]:
                cp.append(p)
                cv.append(v)
    return (np.array(cp, dtype=np.int64), np.array(cv, dtype=np.uint8))


def c2_yurut(j_start, ebx, ebp, pos1, val1, pos2, val2, kisit3=None):
    """Seviye-2 şeritleri: j_start..N yürüt + buda + P_ILK'de seviye-3 fork.
    V418-2e: fork kurulumu parent-major repeat/tile (arange//% + çift-gather
    yerine) — çocuk başına kurulum maliyeti ~3,5× düştü."""
    for j in range(j_start, N):
        # seviye-3 fork (j GİRİŞ durumundan)
        if j in P_ILK and len(ebx):
            p3s = P_ILK[j] if kisit3 is None else \
                [p for p in P_ILK[j] if p in kisit3]
            if p3s:
                cp, cv = cocuk_tablo(p3s)
                m = len(cp)
                n = len(ebx)
                ISTAT['fork3'] += n * m
                pb = max(1, CHUNK // m)      # parent-blok boyutu
                for p0 in range(0, n, pb):
                    p1_ = min(p0 + pb, n)
                    k = p1_ - p0
                    p3_c = np.tile(cp, k)
                    v3_c = np.tile(cv, k)
                    pos2_c = np.repeat(pos2[p0:p1_], m)
                    gecerli = p3_c != pos2_c
                    if j == j_start:
                        gecerli &= (p3_c > pos2_c) & \
                                   (p3_c != np.repeat(pos1[p0:p1_], m))
                    if not gecerli.any():
                        continue
                    ebebeyn = np.repeat(np.arange(p0, p1_), m)[gecerli]
                    kuyruk_ek(j, ebx[ebebeyn], ebp[ebebeyn],
                              pos1[ebebeyn], val1[ebebeyn],
                              pos2[ebebeyn], val2[ebebeyn],
                              p3_c[gecerli], v3_c[gecerli])
        # adımı işle
        if len(ebx) == 0:
            continue
        bz4 = bz4_yap(len(ebx), j, pos1, val1, pos2, val2)
        d, yeni = vadimlar[j].calistir(bz4, ebx)
        ISTAT['serit_adim'] += len(ebx)
        ebx = yeni
        if (j + 2) in INIS:
            ebp = (ebp + d).astype(U32)
            msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
            if not msk.all():
                ISTAT['c2_olen'] += int((~msk).sum())
                if not msk.any():
                    ebx = ebx[:0]; ebp = ebp[:0]
                    pos1 = pos1[:0]; val1 = val1[:0]
                    pos2 = pos2[:0]; val2 = val2[:0]
                    continue
                ebx, ebp = ebx[msk], ebp[msk]
                pos1, val1 = pos1[msk], val1[msk]
                pos2, val2 = pos2[msk], val2[msk]
    if len(ebx):
        ISTAT['c2_biten'] += len(ebx)
        C12_HIT['c2'] += int((ebx == U32(HEDEF_K[0])).sum())


def birim_isle(p1, kisit2=None, kisit3=None):
    """p1 birimi: 255 v1 şeridi — yürüyüş + seviye-2 fork'lar."""
    j1 = min(kapsam[p1])
    vs = eksen(ORIG_BYTE[p1])
    m = len(vs)
    ebx = np.full(m, EBX_ORIG[j1], dtype=U32)
    ebp = np.full(m, EBP_GIRIS[j1], dtype=U32)
    pos1 = np.full(m, p1, dtype=np.int64)
    val1 = vs.copy()
    for j in range(j1, N):
        # seviye-2 fork (j GİRİŞ durumundan) — parent-major repeat/tile
        if j in P_ILK and len(ebx):
            p2s = P_ILK[j] if kisit2 is None else \
                [p for p in P_ILK[j] if p in kisit2]
            if p2s:
                cp, cv = cocuk_tablo(p2s)
                m = len(cp)
                n = len(ebx)
                ISTAT['fork2'] += n * m
                pb = max(1, CHUNK // m)
                for p0 in range(0, n, pb):
                    p1_ = min(p0 + pb, n)
                    k = p1_ - p0
                    p2_c = np.tile(cp, k)
                    pos1_c = np.repeat(pos1[p0:p1_], m)
                    gecerli = p2_c != pos1_c
                    if j == j1:
                        gecerli &= p2_c > pos1_c
                    if not gecerli.any():
                        continue
                    ebeveyn = np.repeat(np.arange(p0, p1_), m)[gecerli]
                    c2_yurut(j, ebx[ebeveyn], ebp[ebeveyn],
                             pos1[ebeveyn], val1[ebeveyn],
                             p2_c[gecerli], np.tile(cv, k)[gecerli],
                             kisit3=kisit3)
        # seviye-1 adımı işle
        if len(ebx) == 0:
            continue
        bz4 = bz4_yap(len(ebx), j, pos1, val1)
        d, yeni = vadimlar[j].calistir(bz4, ebx)
        ISTAT['serit_adim'] += len(ebx)
        ebx = yeni
        if (j + 2) in INIS:
            ebp = (ebp + d).astype(U32)
            msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
            if not msk.all():
                ISTAT['c1_olen'] += int((~msk).sum())
                if not msk.any():
                    ebx = ebx[:0]; ebp = ebp[:0]
                    pos1 = pos1[:0]; val1 = val1[:0]
                    continue
                ebx, ebp = ebx[msk], ebp[msk]
                pos1, val1 = pos1[msk], val1[msk]
    if len(ebx):
        ISTAT['c1_biten'] += len(ebx)
        C12_HIT['c1'] += int((ebx == U32(HEDEF_K[0])).sum())


# ==================== POZİTİF KONTROL ====================
if MOD == 'kontrol':
    print('\n=== POZİTİF KONTROL KURULUMU ===', flush=True)
    INJEKSIYON = v2a.INJEKSIYON
    PIPE_PATCH = v2a.PIPE_PATCH
    adaylar = v2a.adaylar

    # 1) yasal 1-bayt taban: enstrümanlı 1-bayt taraması (buda açık)
    ebx_a = np.empty(0, dtype=U32)
    ebp_a = np.empty(0, dtype=U32)
    id_a = np.empty(0, dtype=np.int64)
    for i in range(N):
        if i in INJEKSIYON:
            lo, hi = INJEKSIYON[i]
            ebx_a = np.concatenate([ebx_a, np.full(hi - lo, EBX_ORIG[i],
                                                   dtype=U32)])
            ebp_a = np.concatenate([ebp_a, np.full(hi - lo, EBP_GIRIS[i],
                                                   dtype=U32)])
            id_a = np.concatenate([id_a, np.arange(lo, hi, dtype=np.int64)])
        if len(ebx_a) == 0:
            continue
        bz = FETCH_BZ[i]
        bz4k = np.zeros((len(ebx_a), 4), dtype=np.uint8)
        bz4k[:, :bz] = FETCH_B4[i]
        pp = PIPE_PATCH[i]
        if pp is not None and len(id_a):
            yer = np.clip(np.searchsorted(id_a, pp[:, 0]), 0, len(id_a) - 1)
            gecerli = id_a[yer] == pp[:, 0]
            bz4k[yer[gecerli], pp[gecerli, 1]] = pp[gecerli, 2].astype(np.uint8)
        d, yeni = vadimlar[i].calistir(bz4k, ebx_a)
        ebx_a = yeni
        if (i + 2) in INIS:
            ebp_a = (ebp_a + d).astype(U32)
            msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
            if not msk.all():
                if msk.any():
                    ebx_a, ebp_a, id_a = ebx_a[msk], ebp_a[msk], id_a[msk]
                else:
                    ebx_a, ebp_a, id_a = ebx_a[:0], ebp_a[:0], id_a[:0]
    print(f'yasal 1-bayt biten: {len(id_a)} (3352 beklenir)', flush=True)
    assert len(id_a) == 3352
    kp1, kv1, kj1 = adaylar[int(id_a[0])]
    print(f'taban: p1=0x{kp1:x} v1=0x{kv1:02x} (j1={kj1})')

    # 2) taban yörüngesi: (ebx, ebp) anlık görüntüleri
    taban_ebx = np.empty(N + 1, dtype=np.uint64)
    taban_ebp = np.empty(N + 1, dtype=np.uint64)
    ebx_s = np.array([EBX_ORIG[0]], dtype=U32)
    ebp_s = np.array([EBP_GIRIS[0]], dtype=U32)
    yama1 = {kp1: kv1}
    for i in range(N):
        taban_ebx[i] = int(ebx_s[0])
        taban_ebp[i] = int(ebp_s[0])
        bz4t = np.zeros((1, 4), dtype=np.uint8)
        bz4t[0, :FETCH_BZ[i]] = FETCH_B4[i]
        ea = FETCH_EA[i]
        for pos, val in yama1.items():
            dd = pos - ea
            if 0 <= dd < FETCH_BZ[i]:
                bz4t[0, dd] = val
        d, yeni = vadimlar[i].calistir(bz4t, ebx_s)
        ebx_s = yeni
        if (i + 2) in INIS:
            ebp_s = (ebp_s + d).astype(U32)
            assert int(ebp_s[0]) >= IMG_LO and int(ebp_s[0]) < IMG_HI
    taban_ebx[N] = int(ebx_s[0])
    taban_ebp[N] = int(ebp_s[0])
    print(f'taban k: 0x{int(ebx_s[0]):08x}')

    # 3) yasal 2-bayt uzantı — vektörel arama (taban durumundan enjeksiyon)
    #    AĞACIN NUMARALANDIRMA KISITLARI: j1 <= j2 (aynı-adım → p2 > p1) ve
    #    j2 <= son_inis_pipe (j3 > son_inis_pipe >= j2 → j2 < j3 garantisi)
    import random
    random.seed(418)
    son_inis_pipe = max(INIS) - 2
    p2_adaylar = [p for p in UZAY
                  if p != kp1 and kj1 <= min(kapsam[p]) <= son_inis_pipe
                  and (min(kapsam[p]) > kj1 or p > kp1)]
    random.shuffle(p2_adaylar)
    p2_adaylar = p2_adaylar[:1500]
    combo_p, combo_v, combo_j = [], [], []
    for p2 in p2_adaylar:
        j2 = min(kapsam[p2])
        for v2 in range(256):
            if v2 != ORIG_BYTE[p2]:
                combo_p.append(p2)
                combo_v.append(v2)
                combo_j.append(j2)
    combo_p = np.array(combo_p, dtype=np.int64)
    combo_v = np.array(combo_v, dtype=np.uint8)
    combo_j = np.array(combo_j, dtype=np.int64)
    print(f'2-bayt uzantı adayları: {len(combo_p)} şerit — vektörel test')
    ebx_a = np.empty(0, dtype=U32)
    ebp_a = np.empty(0, dtype=U32)
    idx_a = np.empty(0, dtype=np.int64)
    for i in range(N):
        dogum = np.nonzero(combo_j == i)[0]
        if len(dogum):
            ebx_a = np.concatenate(
                [ebx_a, np.array([taban_ebx[i]] * len(dogum), dtype=U32)])
            ebp_a = np.concatenate(
                [ebp_a, np.array([taban_ebp[i]] * len(dogum), dtype=U32)])
            idx_a = np.concatenate([idx_a, dogum])
        if len(ebx_a) == 0:
            continue
        bz4k = np.zeros((len(ebx_a), 4), dtype=np.uint8)
        bz4k[:, :FETCH_BZ[i]] = FETCH_B4[i]
        ea = FETCH_EA[i]
        m = (combo_p[idx_a] >= ea) & (combo_p[idx_a] < ea + FETCH_BZ[i])
        if m.any():
            s = np.nonzero(m)[0]
            bz4k[s, combo_p[idx_a[s]] - ea] = combo_v[idx_a[s]]
        # p1 yaması da uygula
        dd = kp1 - ea
        if 0 <= dd < FETCH_BZ[i]:
            bz4k[:, dd] = kv1
        d, yeni = vadimlar[i].calistir(bz4k, ebx_a)
        ebx_a = yeni
        if (i + 2) in INIS:
            ebp_a = (ebp_a + d).astype(U32)
            msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
            if not msk.all():
                if msk.any():
                    ebx_a, ebp_a, idx_a = ebx_a[msk], ebp_a[msk], idx_a[msk]
                else:
                    ebx_a, ebp_a, idx_a = ebx_a[:0], ebp_a[:0], idx_a[:0]
    print(f'yasal 2-bayt biten: {len(idx_a)}')
    assert len(idx_a) > 0, 'yasal 2-bayt uzantı bulunamadı'
    kp2 = int(combo_p[idx_a[0]])
    kv2 = int(combo_v[idx_a[0]])
    print(f'uzantı: p2=0x{kp2:x} v2=0x{kv2:02x}')

    # 4) 3. yama: son iniş sonrası ilk-okuma pozisyonu (yasallık otomatik)
    son_inis_pipe = max(INIS) - 2
    gec_poz = [p for j in sorted(P_ILK) if j > son_inis_pipe for p in P_ILK[j]]
    print(f'son iniş borusu: {son_inis_pipe} · geç pozisyon: {len(gec_poz)}')
    assert gec_poz, 'geç pozisyon yok'
    kp3 = gec_poz[0]
    kv3 = ORIG_BYTE[kp3] ^ 0xA5
    if kv3 == ORIG_BYTE[kp3]:
        kv3 = ORIG_BYTE[kp3] ^ 0x5A
    yama3 = {kp1: kv1, kp2: kv2, kp3: kv3}
    k_hedef = v2a.skalar_tam(yama3)
    print(f'3-bayt kontrol yaması: {[(hex(p), hex(v)) for p, v in yama3.items()]}')
    print(f'hedef k (skalar): 0x{k_hedef:08x}')
    # vektörel yasallık + k teyidi
    ebx_s = np.array([EBX_ORIG[0]], dtype=U32)
    ebp_s = np.array([EBP_GIRIS[0]], dtype=U32)
    yasal = True
    for i in range(N):
        bz4t = np.zeros((1, 4), dtype=np.uint8)
        bz4t[0, :FETCH_BZ[i]] = FETCH_B4[i]
        ea = FETCH_EA[i]
        for pos, val in yama3.items():
            dd = pos - ea
            if 0 <= dd < FETCH_BZ[i]:
                bz4t[0, dd] = val
        d, yeni = vadimlar[i].calistir(bz4t, ebx_s)
        ebx_s = yeni
        if (i + 2) in INIS:
            ebp_s = (ebp_s + d).astype(U32)
            if not (int(ebp_s[0]) >= IMG_LO and int(ebp_s[0]) < IMG_HI):
                yasal = False
                break
    print(f'kontrol yaması yasal: {yasal} · vektör k=0x{int(ebx_s[0]):08x}')
    assert yasal and int(ebx_s[0]) == k_hedef

    # 5) KISITLI TARAMA — sadece {kp1}×{kp2}×{kp3}, hedef = k_hedef
    HEDEF_K[0] = k_hedef
    print('\nKISITLI TARAMA (3 pozisyon) — TEK hit beklenir...', flush=True)
    birim_isle(kp1, kisit2={kp2}, kisit3={kp3})
    kuyruk_flush()
    print(f'KONTROL HIT: {len(HITS)} (1 olmalı)')
    for h in HITS:
        yama = {int(h['p1'], 16): h['v1'], int(h['p2'], 16): h['v2'],
                int(h['p3'], 16): h['v3']}
        k_d = v2a.skalar_tam(yama)
        h['k_skalar'] = hex(k_d)
        h['dogrulandi'] = k_d == k_hedef
        print('  ★', h)
    json.dump({'hit': HITS, 'mod': 'kontrol', 'hedef_k': hex(k_hedef),
               'yama': {hex(k): v for k, v in yama3.items()},
               'istat': ISTAT, 'c12_hit': C12_HIT},
              open(f'{W}/v418_2c_kontrol_sonuc.json', 'w'), indent=1)
    print(f"çapraz doğrulama: c1_hit={C12_HIT['c1']} c2_hit={C12_HIT['c2']} "
          f"(ikisi de 0 olmalı)")
    sys.exit(0)

# ==================== TAM TARAMA ====================
BIRIMLER = sorted(UZAY, key=lambda p: min(kapsam[p]))   # erken j1 önce
SHARD_SAYI = 2
benim = [p for i, p in enumerate(BIRIMLER) if i % SHARD_SAYI == SHARD]

tamamlanan = set()
hit_kayit = []
if os.path.exists(CKPT):
    with open(CKPT) as f:
        for satir in f:
            r = json.loads(satir)
            tamamlanan.add(r['birim'])
            hit_kayit.extend(r['hit'])
            ISTAT['serit_adim'] += r['lane']
    print(f'checkpoint: {len(tamamlanan)} birim tamam · {len(hit_kayit)} hit',
          flush=True)

print(f'tarama: {len(benim)} birim (shard {SHARD}) · '
      f'hedef k=0x{K_TASARIM_GERCEK:08x}', flush=True)
ckpt_f = open(CKPT, 'a')
for i, p1 in enumerate(benim):
    if p1 in tamamlanan:
        continue
    HITS.clear()
    onceki = ISTAT['serit_adim']
    birim_isle(p1)
    kuyruk_flush()
    kayit = {'birim': p1, 'hit': list(HITS),
             'lane': ISTAT['serit_adim'] - onceki,
             'fork2': ISTAT['fork2'], 'fork3': ISTAT['fork3'],
             'c1_biten': ISTAT['c1_biten'], 'c2_biten': ISTAT['c2_biten'],
             'c3_biten': ISTAT['c3_biten'],
             'sure_sn': round(time.time() - t0, 1)}
    ckpt_f.write(json.dumps(kayit) + '\n')
    ckpt_f.flush()
    if i % 5 == 0 or i == len(benim) - 1:
        hiz = ISTAT['serit_adim'] / max(1e-9, time.time() - t0)
        print(f'  birim {i+1}/{len(benim)} p1=0x{p1:x} '
              f'lane={ISTAT["serit_adim"]:.4g} ({hiz:.3g}/sn) '
              f'fork3={ISTAT["fork3"]:.4g} '
              f'hit={len(hit_kayit)+len(HITS)} {time.time()-t0:.0f} sn',
              flush=True)

tum_hit = list(hit_kayit)
for h in tum_hit:
    if 'k_skalar' not in h:
        yama = {int(h['p1'], 16): h['v1'], int(h['p2'], 16): h['v2'],
                int(h['p3'], 16): h['v3']}
        k = v2a.skalar_tam(yama)
        h['k_skalar'] = hex(k)
        h['dogrulandi'] = k == K_TASARIM_GERCEK
json.dump({'hit': tum_hit, 'istat': ISTAT, 'shard': SHARD,
           'c12_hit': C12_HIT,
           'k_hedef': hex(K_TASARIM_GERCEK),
           'sure_sn': round(time.time() - t0, 1)},
          open(SONUC, 'w'), indent=1)
print(f'\nSHARD {SHARD} bitti: hit={len(tum_hit)} · '
      f'lane={ISTAT["serit_adim"]:.4g} · {time.time()-t0:.0f} sn → {SONUC}')
