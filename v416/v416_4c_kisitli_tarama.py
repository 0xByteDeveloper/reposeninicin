#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-4c: 3-BAYT SINIFI KISITLI TARAMA (gözlenen-site budaması — süper-set DEĞİL,
sadece hızlı ön sinyal; kesin sonuç 4b'nin imaj-içi budamasından gelir).

Uzay: 100 bayt [0x10615b67, 0x10615bca] · hedef k=K_TASARIM=0x79d9bb98 (Δk=0x8a231d78)
Tam uzay C(100,3)×255³ ≈ 2.7e12 — kaba kuvvet imkânsız.

YAPISAL KISIT — İNİŞ MODELİ (Y293):
  EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ EBP-adımları]
  doğrulama: orijinal 360/360 birebir; m3 yamalı 343/343 birebir; m3 çöküşü
  adım-344 + kesin adres 0x105bda2a öngörüsü.
  Buda: iniş ∈ imaj [0x10000000, 0x10c03000) — EBP-adımları [330,359] yoğun (20).

Yöntem: DFS (önek paylaşımı) + numpy ızgara genişleme (parça bloklu).
Sınıflar: (A) 3 bayt aynı fetch · (B) 2+1 · (C) 1+1+1.
Çıktı: v416_4c_kisitli_sonuc.json
"""
import json
import sys
import time
import numpy as np
from itertools import combinations

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import (borulari_kur, RESET_EBX, IMG, va2off,
                                 W, REG32_SET, LANE)
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
from v415_1a2_duyarlilik import adim_analiz

K_ORIG = 0xf3faa6e0
K_TASARIM = 0x79d9bb98
DK_HEDEF = K_ORIG ^ K_TASARIM
REKEY_SON = 329
IMG_LO, IMG_HI = 0x10000000, 0x10c03000
U32 = np.uint32
M32PY = 0xFFFFFFFF
CHUNK = 2_000_000

t0 = time.time()
borular = borulari_kur()
N = len(borular)

EBX_ORIG = [RESET_EBX]
for a in borular:
    _, yeni, _, _, _ = a.replay(EBX_ORIG[-1])
    EBX_ORIG.append(yeni)
assert EBX_ORIG[-1] == K_ORIG

kl = json.load(open(f'{W}/v414k1_keylog.json'))
i0 = next(i for i, r in enumerate(kl) if r[0] == 128056235)
walk = kl[i0:i0 + 361]
ebp_adimlar = {j for j in range(2, len(walk)) if walk[j][4] != walk[j-1][4]}
EBP0 = walk[REKEY_SON][4]

SITE_KUMESI = set()
with open(f'{W}/v414k1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < 128056231:
                continue
            if n >= 128066660:
                break
            SITE_KUMESI.add(int(p[1], 16))
SITE_KUMESI |= {r[4] for r in walk}

SITE_DIZI = np.array(sorted(SITE_KUMESI), dtype=U32)
print(f'gözlenen site: {len(SITE_DIZI)}')

adim_fetch = {}
for j in range(REKEY_SON, N):
    a = borular[j]
    if a.fetch:
        adim_fetch[j] = (a.fetch['ea'], a.fetch['boyut'],
                         list(range(a.fetch['ea'], a.fetch['ea'] + a.fetch['boyut'])))
ORIG_BYTE = {p: IMG[va2off(p)] for (ea, b, ps) in adim_fetch.values() for p in ps}
ADIMLAR = sorted(adim_fetch)
print(f'uzay: {len(ORIG_BYTE)} bayt · {len(ADIMLAR)} fetch-adım · '
      f'EBP-adım [330,359]: {len([j for j in ebp_adimlar if 330 <= j <= 359])}')


def bayt_dizi(ea):
    return np.frombuffer(IMG[va2off(ea):va2off(ea) + 4], dtype=np.uint8).copy()


class VAdim:
    def __init__(self, a):
        self.a = a
        self.boyut = a.fetch['boyut'] if a.fetch else 0
        soy, _, _ = adim_analiz(a)
        self.ops = [a.emul[idx] for idx in sorted(soy)]
        self.donmus = dict(a.donmus)

    def calistir(self, bytes4, ebx):
        R = {ad: np.full(ebx.shape, self.donmus[ad], dtype=U32) for ad in self.donmus}
        R['ebx'] = ebx.astype(U32).copy()

        def oku(op, t):
            if op.type == X86_OP_REG:
                return self._oku_reg(R, t.reg_name(op.reg))
            if op.type == X86_OP_IMM:
                return np.full(ebx.shape, op.imm & M32PY, dtype=U32)
            raise RuntimeError('mem operand')

        for (n, t, tur) in self.ops:
            mn, ops = t.mnemonic, t.operands
            if tur == 'FETCH':
                b = bytes4
                if self.boyut == 4:
                    v = (b[:, 0].astype(U32) | (b[:, 1].astype(U32) << U32(8)) |
                         (b[:, 2].astype(U32) << U32(16)) | (b[:, 3].astype(U32) << U32(24)))
                elif self.boyut == 2:
                    v = b[:, 0].astype(U32) | (b[:, 1].astype(U32) << U32(8))
                else:
                    v = b[:, 0].astype(U32)
                self._yaz(R, self.a.fetch['hedef'], v)
                continue
            if mn == 'mov':
                self._yaz(R, t.reg_name(ops[0].reg), oku(ops[1], t))
            elif mn in ('movzx', 'movsx'):
                self._yaz(R, t.reg_name(ops[0].reg), oku(ops[1], t))
            elif mn == 'lea':
                m = ops[1].mem
                toplam = np.zeros(ebx.shape, dtype=U32)
                if m.base != 0:
                    toplam = toplam + self._oku_reg(R, t.reg_name(m.base))
                if m.index != 0:
                    toplam = toplam + self._oku_reg(R, t.reg_name(m.index)) * U32(m.scale)
                self._yaz(R, t.reg_name(ops[0].reg),
                          toplam + np.full(ebx.shape, m.disp & M32PY, dtype=U32))
            elif mn in ('xor', 'or', 'and', 'add', 'sub'):
                x, y = oku(ops[0], t), oku(ops[1], t)
                self._yaz(R, t.reg_name(ops[0].reg),
                          {'xor': x ^ y, 'or': x | y, 'and': x & y,
                           'add': x + y, 'sub': x - y}[mn])
            elif mn == 'not':
                self._yaz(R, t.reg_name(ops[0].reg), ~oku(ops[0], t))
            elif mn == 'neg':
                self._yaz(R, t.reg_name(ops[0].reg), U32(0) - oku(ops[0], t))
            elif mn in ('inc', 'dec'):
                x = oku(ops[0], t)
                bir = np.full(ebx.shape, 1, dtype=U32)
                self._yaz(R, t.reg_name(ops[0].reg), x + bir if mn == 'inc' else x - bir)
            elif mn in ('rol', 'ror'):
                x = oku(ops[0], t)
                k = ops[1].imm if ops[1].type == X86_OP_IMM else 0
                gen = self._genislik(t.reg_name(ops[0].reg))
                kk = k % gen if gen else 0
                msk = np.full(x.shape, (1 << gen) - 1, dtype=U32)
                xx = x & msk
                if kk:
                    if mn == 'rol':
                        s = ((xx << U32(kk)) | (xx >> U32(gen - kk))) & msk
                    else:
                        s = ((xx >> U32(kk)) | (xx << U32(gen - kk))) & msk
                else:
                    s = xx
                self._yaz(R, t.reg_name(ops[0].reg), s, gen)
            elif mn == 'bswap':
                x = oku(ops[0], t)
                s = ((x & U32(0xff)) << U32(24)) | ((x & U32(0xff00)) << U32(8)) | \
                    ((x >> U32(8)) & U32(0xff00)) | ((x >> U32(24)) & U32(0xff))
                self._yaz(R, t.reg_name(ops[0].reg), s)
            else:
                raise RuntimeError(f'derleyici: {mn} {t.op_str}')
        yeni = R['ebx']
        return yeni ^ ebx.astype(U32), yeni

    def _genislik(self, ad):
        return 32 if ad in REG32_SET else LANE[ad][2]

    def _oku_reg(self, R, ad):
        if ad in REG32_SET:
            return R[ad]
        tam, sh, bit = LANE[ad]
        return (R[tam] >> U32(sh)) & U32((1 << bit) - 1)

    def _yaz(self, R, ad, deger, gen=None):
        if ad in REG32_SET:
            R[ad] = deger.astype(U32)
        else:
            tam, sh, bit = LANE[ad]
            maske = U32(((1 << bit) - 1) << sh)
            R[tam] = (R[tam] & ~maske) | ((deger.astype(U32) << U32(sh)) & maske)


vadimlar = {j: VAdim(borular[j]) for j in adim_fetch}
ORIG_B4 = {j: bayt_dizi(adim_fetch[j][0]) for j in adim_fetch}

rng = np.random.default_rng(416)
dog_hata = 0
for j in ADIMLAR:
    ea, boyut, ps = adim_fetch[j]
    for _ in range(10):
        b4 = rng.integers(0, 256, size=(24, 4), dtype=np.uint8)
        ev = rng.integers(0, 2**32, size=24, dtype=np.uint64).astype(np.uint32)
        d_v, _ = vadimlar[j].calistir(b4, ev)
        for lane in range(24):
            yama = {p: int(b4[lane, i]) for i, p in enumerate(ps)}
            d_s, _, _, _, _ = borular[j].replay(int(ev[lane]), yama=yama)
            if int(d_v[lane]) != d_s:
                dog_hata += 1
print(f'derleyici↔skalar uyumsuzluk: {dog_hata} (0 olmalı) · {time.time()-t0:.0f} sn')

# ---- değer ızgarası çözümleyici ----
def eksen(orig):
    return np.array([v for v in range(256) if v != orig], dtype=np.uint8)


def grid_blok(poz_komb, eksenler, lo, hi):
    """poz_komb: (c,) pozisyon indeksleri · eksenler: c×(255,) değer listeleri.
    Satır indeksi [lo,hi) → (değerler (m,c), pozisyonlar (m,c)). Taban 255."""
    c = len(poz_komb)
    idx = np.arange(lo, hi, dtype=np.int64)
    deger = np.empty((hi - lo, c), dtype=np.uint8)
    kalan = idx
    for k in range(c):
        taban = int(255 ** (c - k - 1))
        e_idx = (kalan // taban) % 255
        deger[:, k] = eksenler[k][e_idx]
        kalan = kalan - (kalan // taban) * taban
    poz = np.tile(np.array(poz_komb, dtype=np.uint8), (hi - lo, 1))
    return deger, poz


def poz_kombler(j, c):
    n = len(adim_fetch[j][2])
    return list(combinations(range(n), c))


HITS = []
ISTAT = {'dal': 0, 'blok': 0, 'lane_adim': 0}

# sabit: tarama öncesi kayıt 329'un orijinal deltası (borular[328])
# (kayıt 329'un fetch'i yama uzayı DIŞINDA — değişmez)
_D329, _, _, _, _ = borular[328].replay(EBX_ORIG[328])
DPENDING0 = np.array([_D329], dtype=U32)


def adim_j(j, ebx, ebp, vals, dpending, b4):
    """Önce kayıt j+1'in EBP güncellemesi (önceki delta ile) + buda;
    sonra borular[j]'i çalıştır. Dönüş: (ebx, ebp, vals, delta_j) veya None."""
    if (j + 1) in ebp_adimlar:
        ebp = (ebp + dpending).astype(U32)
        poz = np.searchsorted(SITE_DIZI, ebp)
        poz = np.clip(poz, 0, len(SITE_DIZI) - 1)
        m = SITE_DIZI[poz] == ebp
        if not m.all():
            if not m.any():
                return None
            ebx, ebp, b4 = ebx[m], ebp[m], b4[m]
            vals = vals[m] if vals is not None else None
            dpending = dpending[m]
    delta, yeni = vadimlar[j].calistir(b4, ebx)
    ISTAT['lane_adim'] += len(ebx)
    return yeni, ebp, vals, delta


def dfs(ebx, ebp, vals, dpending, j, budget, yol):
    if budget == 0:
        for jj in range(j, N):
            if jj not in adim_fetch:
                continue
            b4 = np.tile(ORIG_B4[jj], (len(ebx), 1))
            r = adim_j(jj, ebx, ebp, vals, dpending, b4)
            if r is None:
                return
            ebx, ebp, vals, dpending = r
        for i in np.nonzero(ebx == U32(K_TASARIM))[0]:
            HITS.append({'yol': [list(x) for x in yol],
                         'degerler': [int(x) for x in vals[i]]})
        return
    if j >= N:
        return
    if j in adim_fetch:
        # (A) yamasız
        b4 = np.tile(ORIG_B4[j], (len(ebx), 1))
        r = adim_j(j, ebx, ebp, vals, dpending, b4)
        if r is not None:
            dfs(r[0], r[1], r[2], r[3], j + 1, budget, yol)
        # (B) yamalı
        n = len(ebx)
        for c in (1, 2, 3):
            if c > budget:
                continue
            kombler = poz_kombler(j, c)
            toplam_per_komb = 255 ** c
            for pk in kombler:
                eksenler = [eksen(ORIG_BYTE[adim_fetch[j][2][i]]) for i in pk]
                blok = max(1, CHUNK // max(n, 1))
                for lo in range(0, toplam_per_komb, blok):
                    hi = min(lo + blok, toplam_per_komb)
                    dv, pv = grid_blok(pk, eksenler, lo, hi)
                    m = hi - lo
                    yeni_n = n * m
                    b4 = np.tile(ORIG_B4[j], (yeni_n, 1))
                    satir = np.arange(yeni_n)
                    for k in range(c):
                        b4[satir, np.tile(pv[:, k], n)] = np.tile(dv[:, k], n)
                    ebx_x = np.repeat(ebx, m)
                    ebp_x = np.repeat(ebp, m)
                    if vals is None:
                        vals_x = np.tile(dv, (n, 1))
                    else:
                        vals_x = np.concatenate([np.repeat(vals, m, axis=0),
                                                 np.tile(dv, (n, 1))], axis=1)
                    ISTAT['blok'] += 1
                    r = adim_j(j, ebx_x, ebp_x, vals_x,
                               np.repeat(dpending, m), b4)
                    if r is None:
                        continue
                    dfs(r[0], r[1], r[2], r[3], j + 1, budget - c,
                        yol + [(j, c, [int(adim_fetch[j][2][i]) for i in pk])])
        ISTAT['dal'] += 1
    else:
        dfs(ebx, ebp, vals, dpending, j + 1, budget, yol)


# ---- POZİTİF KONTROL: m1 yaması (0x10615b67: 0x7d→0xe3, k=0xf3faa488) ----
print('\nPOZİTİF KONTROL (m1, 1-bayt, k=0xf3faa488)...', flush=True)
_KG = K_TASARIM
K_TASARIM = 0xf3faa488
dfs(np.array([EBX_ORIG[REKEY_SON]], dtype=U32),
    np.array([EBP0], dtype=U32),
    None, DPENDING0, REKEY_SON, 1, [])
print(f'POZİTİF KONTROL HIT: {len(HITS)} (≥1 olmalı: 0x10615b67→0xe3)', flush=True)
for h in HITS:
    print('  ✓', h)
K_TASARIM = _KG
HITS.clear()
ISTAT.update({'dal': 0, 'blok': 0, 'lane_adim': 0})


print('\nTARAMA başlıyor...', flush=True)
dfs(np.array([EBX_ORIG[REKEY_SON]], dtype=U32),
    np.array([EBP0], dtype=U32),
    None, DPENDING0, REKEY_SON, 3, [])
print(f'\nHIT: {len(HITS)} · istat: {ISTAT} · süre {time.time()-t0:.0f} sn')
for h in HITS[:50]:
    print('  ★', h)

# ---- hit doğrulaması: skalar motorla tam yürüyüş ----
def hit_yama(h):
    yama = {}
    ofset = 0
    for (j_adim, c, mutlak) in h['yol']:
        for m in range(c):
            yama[mutlak[m]] = h['degerler'][ofset + m]
        ofset += c
    return yama


def skalar_yuruyus(yama):
    ebx = EBX_ORIG[REKEY_SON]
    for j in range(REKEY_SON, N):
        _, ebx, _, _, _ = borular[j].replay(ebx, yama=yama)
    return ebx


dog_hit = []
for h in HITS:
    k = skalar_yuruyus(hit_yama(h))
    h['k_skalar'] = hex(k)
    h['dogrulandi'] = (k == K_TASARIM)
    dog_hit.append(h['dogrulandi'])
print(f'skalar doğrulama: {sum(dog_hit)}/{len(HITS)}')

json.dump({'hit': HITS, 'istat': ISTAT, 'dk_hedef': hex(DK_HEDEF),
           'k_tasarim': hex(K_TASARIM), 'sure_sn': round(time.time() - t0, 1)},
          open(f'{W}/v416_4c_kisitli_sonuc.json', 'w'), indent=1)
print('→ v416_4c_kisitli_sonuc.json')
