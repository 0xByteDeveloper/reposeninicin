#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-1a: MOB 3-BAYT KESİN TARAMASI — v416_4b'nin sürdürülmesi +
SURVIVOR-CHUNK iyileştirmesi + kontrol-noktası (checkpoint) + paralel shard.

Uzay: 100 bayt [0x10615b67, 0x10615bca] · hedef k=K_TASARIM=0x79d9bb98
(Δk=0x8a231d78) · tam uzay C(100,3)×255³ ≈ 2.7e12.

İYİLEŞTİRMELER (V416'da kesilen koşuya göre):
  1) SURVIVOR-CHUNK: budget=0 sonek-replay'leri anında değil KUYRUKTA
     toplanır; aynı (j, c) grubundaki sonekler tek büyük partide oynatılır
     → adım-başı numpy çağrı amortismanı (derin sınıf-B/C ağaçlarında
     küçük partilerin ölü maliyeti yok edilir).
  2) CHECKPOINT: her seviye-1 dalı (j1, c1, pk1) bağımsız iş birimi;
     tamamlanan birimler JSONL'e yazılır, yeniden başlatmada atlanır.
  3) PARALEL SHARD: --shard 0/1 ile birimler iki çekirdeğe bölünür.

YAPISAL KISIT — İNİŞ MODELİ (Y293, v416'da doğrulanmış):
  EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ EBP-adımları] · iniş ∈ imaj.

Kullanım:
  python3 v417_1a_ucbayt_kesin.py kontrol        # m1 pozitif kontrolü (bütçe 1)
  python3 v417_1a_ucbayt_kesin.py tara <shard>   # tam tarama (bütçe 3)
"""
import json
import sys
import time
import os
import numpy as np
from itertools import combinations

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import (borulari_kur, RESET_EBX, IMG, va2off,
                                 W, REG32_SET, LANE)
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
from v415_1a2_duyarlilik import adim_analiz

K_ORIG = 0xf3faa6e0
K_TASARIM_TAM = 0x79d9bb98
DK_HEDEF = K_ORIG ^ K_TASARIM_TAM
REKEY_SON = 329
IMG_LO, IMG_HI = 0x10000000, 0x10c03000
U32 = np.uint32
M32PY = 0xFFFFFFFF
CHUNK = 2_000_000
KUYRUK_MAX = 2_000_000

MOD = sys.argv[1] if len(sys.argv) > 1 else 'tara'
SHARD = int(sys.argv[2]) if len(sys.argv) > 2 else 0
CKPT = f'{W}/v417_1a_ckpt_s{SHARD}.jsonl'
SONUC = f'{W}/v417_1a_ucbayt_sonuc_s{SHARD}.json'

t0 = time.time()
borular = borulari_kur()
N = len(borular)

EBX_ORIG = [RESET_EBX]
for a in borular:
    _, yeni, _, _, _ = a.replay(EBX_ORIG[-1])
    EBX_ORIG.append(yeni)
assert EBX_ORIG[-1] == K_ORIG

D_ORIG = {}
for j in range(REKEY_SON - 1, N):
    D_ORIG[j], _, _, _, _ = borular[j].replay(EBX_ORIG[j])

kl = json.load(open(f'{W}/v414k1_keylog.json'))
i0 = next(i for i, r in enumerate(kl) if r[0] == 128056235)
walk = kl[i0:i0 + 361]
ebp_adimlar = {j for j in range(2, len(walk)) if walk[j][4] != walk[j-1][4]}
EBP0 = walk[REKEY_SON][4]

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
    """v416_4b ile birebir (vektörel derleyici)."""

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

rng = np.random.default_rng(417)
dog_hata = 0
for j in ADIMLAR:
    ea, boyut, ps = adim_fetch[j]
    for _ in range(4):
        b4 = rng.integers(0, 256, size=(16, 4), dtype=np.uint8)
        ev = rng.integers(0, 2**32, size=16, dtype=np.uint64).astype(np.uint32)
        d_v, _ = vadimlar[j].calistir(b4, ev)
        for lane in range(16):
            yama = {p: int(b4[lane, i]) for i, p in enumerate(ps)}
            d_s, _, _, _, _ = borular[j].replay(int(ev[lane]), yama=yama)
            if int(d_v[lane]) != d_s:
                dog_hata += 1
print(f'derleyici↔skalar uyumsuzluk: {dog_hata} (0 olmalı) · {time.time()-t0:.0f} sn')


def eksen(orig):
    return np.array([v for v in range(256) if v != orig], dtype=np.uint8)


def grid_blok(poz_komb, eksenler, lo, hi):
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
ISTAT = {'dal': 0, 'blok': 0, 'lane_adim': 0, 'sonek_flush': 0}

# ---- YOL ağacı (parent-işaretli; hit anında çözülür) ----
YOLLAR = {0: None}   # yol_id -> (parent_id, j, c, pozisyonlar)
_yol_sayac = 0


def yol_ek(parent, j, c, pozisyonlar):
    global _yol_sayac
    _yol_sayac += 1
    YOLLAR[_yol_sayac] = (parent, j, c, pozisyonlar)
    return _yol_sayac


def yol_coz(yol_id):
    parcalar = []
    while yol_id:
        parent, j, c, poz = YOLLAR[yol_id]
        parcalar.append((j, c, poz))
        yol_id = parent
    return parcalar[::-1]


# ---- SURVIVOR-CHUNK kuyruğu ----
KUYRUK = []
KUYRUK_LANE = 0
K_TASARIM = K_TASARIM_TAM


def adim_j(j, ebx, ebp, dpending, b4, vals):
    """v416_4b adim_j ile aynı semantik: EBP güncellemesi + buda İÇTE."""
    if (j + 1) in ebp_adimlar:
        ebp = (ebp + dpending).astype(U32)
        m = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
        if not m.all():
            if not m.any():
                return None
            ebx, ebp, b4 = ebx[m], ebp[m], b4[m]
            vals = vals[m] if vals is not None else None
            dpending = dpending[m]
    delta, yeni = vadimlar[j].calistir(b4, ebx)
    ISTAT['lane_adim'] += len(ebx)
    return yeni, ebp, vals, delta


def kuyruk_ek(j, ebx, ebp, dpending, vals, yol_id):
    global KUYRUK_LANE
    if len(ebx) == 0:
        return
    yol_dizi = np.full(len(ebx), yol_id, dtype=np.int64)
    KUYRUK.append((j, ebx, ebp, dpending, vals, yol_dizi))
    KUYRUK_LANE += len(ebx)
    if KUYRUK_LANE >= KUYRUK_MAX:
        kuyruk_flush()


def kuyruk_flush():
    """Aynı (j, vals-sütunu) grubundaki sonekleri tek partide oynat."""
    global KUYRUK, KUYRUK_LANE
    if not KUYRUK:
        return
    grup = {}
    for (j, ebx, ebp, dpending, vals, yol) in KUYRUK:
        c = vals.shape[1] if vals is not None else 0
        anahtar = (j, c)
        g = grup.setdefault(anahtar, [[], [], [], [], [], []])
        g[0].append(ebx); g[1].append(ebp); g[2].append(dpending)
        g[3].append(vals); g[4].append(yol)
    KUYRUK, KUYRUK_LANE = [], 0
    for (j, c) in sorted(grup):
        g = grup[(j, c)]
        ebx = np.concatenate(g[0]); ebp = np.concatenate(g[1])
        dpending = np.concatenate(g[2])
        vals = np.concatenate(g[3], axis=0) if c else None
        yol = np.concatenate(g[4])
        ISTAT['sonek_flush'] += 1
        for jj in range(j, N):
            if jj not in adim_fetch:
                continue
            b4 = np.tile(ORIG_B4[jj], (len(ebx), 1))
            if (jj + 1) in ebp_adimlar:
                ebp = (ebp + dpending).astype(U32)
                m = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
                if not m.any():
                    ebx = np.empty(0, dtype=U32)
                    break
                if not m.all():
                    ebx, ebp, b4 = ebx[m], ebp[m], b4[m]
                    if vals is not None:
                        vals = vals[m]
                    yol, dpending = yol[m], dpending[m]
            delta, yeni = vadimlar[jj].calistir(b4, ebx)
            ISTAT['lane_adim'] += len(ebx)
            ebx, dpending = yeni, delta
        if len(ebx):
            for i in np.nonzero(ebx == U32(K_TASARIM))[0]:
                HITS.append({'yol': [list(x) for x in yol_coz(int(yol[i]))],
                             'degerler': [int(x) for x in vals[i]]})


def dfs(ebx, ebp, vals, dpending, j, budget, yol_id):
    if budget == 0:
        kuyruk_ek(j, ebx, ebp, dpending, vals, yol_id)
        return
    if j >= N:
        return
    if j in adim_fetch:
        n = len(ebx)
        if n == 0:
            return
        # (A) yamasız
        b4 = np.tile(ORIG_B4[j], (n, 1))
        r = adim_j(j, ebx, ebp, dpending, b4, vals)
        if r is not None:
            dfs(r[0], r[1], r[2], r[3], j + 1, budget, yol_id)
        # (B) yamalı
        for c in (1, 2, 3):
            if c > budget:
                continue
            for pk in poz_kombler(j, c):
                eksenler = [eksen(ORIG_BYTE[adim_fetch[j][2][i]]) for i in pk]
                toplam_per_komb = 255 ** c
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
                    r = adim_j(j, ebx_x, ebp_x, np.repeat(dpending, m), b4,
                               vals_x)
                    if r is not None:
                        yid = yol_ek(yol_id, j, c,
                                     [int(adim_fetch[j][2][i]) for i in pk])
                        dfs(r[0], r[1], r[2], r[3], j + 1, budget - c, yid)
        ISTAT['dal'] += 1
    else:
        dfs(ebx, ebp, vals, dpending, j + 1, budget, yol_id)


# ---- EBP orijinal yörüngesi (yamasız önek — birim girişleri) ----
EBP_ORIG_DIZI = {}
_ebp = EBP0
_dpending = D_ORIG[REKEY_SON - 1]
EBP_ORIG_DIZI[REKEY_SON] = _ebp
for j in range(REKEY_SON, N):
    if (j + 1) in ebp_adimlar:
        _ebp = (_ebp + _dpending) & M32PY
    _dpending = D_ORIG[j]
    EBP_ORIG_DIZI[j + 1] = _ebp


def birim_kosut(birim, budget_toplam):
    """Seviye-1 dalının tümü: değer ızgarası + dfs(kalan bütçe)."""
    j1, c1, pk1 = birim
    ebx0 = np.array([EBX_ORIG[j1]], dtype=U32)
    ebp0 = np.array([EBP_ORIG_DIZI[j1]], dtype=U32)
    dp0 = np.array([D_ORIG[j1 - 1]], dtype=U32)
    eksenler = [eksen(ORIG_BYTE[adim_fetch[j1][2][i]]) for i in pk1]
    toplam = 255 ** c1
    yid0 = yol_ek(0, j1, c1, [int(adim_fetch[j1][2][i]) for i in pk1])
    for lo in range(0, toplam, CHUNK):
        hi = min(lo + CHUNK, toplam)
        dv, pv = grid_blok(pk1, eksenler, lo, hi)
        m = hi - lo
        b4 = np.tile(ORIG_B4[j1], (m, 1))
        satir = np.arange(m)
        for k in range(c1):
            b4[satir, pv[:, k]] = dv[:, k]
        r = adim_j(j1, np.repeat(ebx0, m), np.repeat(ebp0, m),
                   np.repeat(dp0, m), b4, dv)
        if r is not None:
            dfs(r[0], r[1], r[2], r[3], j1 + 1, budget_toplam - c1, yid0)
    kuyruk_flush()


BIRIMLER = []
for j1 in ADIMLAR:
    for c1 in (1, 2, 3):
        for pk1 in poz_kombler(j1, c1):
            BIRIMLER.append((j1, c1, pk1))


def birim_maliyet(b):
    j1, c1, pk1 = b
    return (255 ** c1) * max(1, N - j1)


BIRIMLER.sort(key=birim_maliyet, reverse=True)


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


if MOD == 'kontrol':
    K_TASARIM = 0xf3faa488
    print('\nPOZİTİF KONTROL (m1, 1-bayt, k=0xf3faa488) — bütçe 1, c1=1...', flush=True)
    for b in [x for x in BIRIMLER if x[1] == 1]:
        birim_kosut(b, 1)
    kuyruk_flush()
    print(f'POZİTİF KONTROL HIT: {len(HITS)} (1 olmalı)', flush=True)
    for h in HITS:
        k_s = skalar_yuruyus(hit_yama(h))
        h['k_skalar'] = hex(k_s)
        h['dogrulandi'] = (k_s == K_TASARIM)
        print('  ✓', h, flush=True)
    json.dump({'hit': HITS, 'mod': 'kontrol'},
              open(f'{W}/v417_1a_kontrol_sonuc.json', 'w'), indent=1)
    sys.exit(0)

# ---- tam tarama: shard + checkpoint ----
tamamlanan = set()
hit_kayit = []
if os.path.exists(CKPT):
    with open(CKPT) as f:
        for satir in f:
            r = json.loads(satir)
            tamamlanan.add((r['birim'][0], r['birim'][1], tuple(r['birim'][2])))
            hit_kayit.extend(r['hit'])
            ISTAT['lane_adim'] += r['lane']
    print(f'checkpoint: {len(tamamlanan)} birim tamam · {len(hit_kayit)} hit', flush=True)

SHARD_SAYI = 2
benim = [b for i, b in enumerate(BIRIMLER) if i % SHARD_SAYI == SHARD]
print(f'tarama: {len(benim)} birim (shard {SHARD}) · hedef k=0x{K_TASARIM:08x}', flush=True)

ckpt_f = open(CKPT, 'a')
for i, b in enumerate(benim):
    anahtar = (b[0], b[1], tuple(b[2]))
    if anahtar in tamamlanan:
        continue
    HITS.clear()
    onceki_lane = ISTAT['lane_adim']
    birim_kosut(b, 3)
    kuyruk_flush()
    kayit = {'birim': [b[0], b[1], list(b[2])],
             'hit': list(HITS),
             'lane': ISTAT['lane_adim'] - onceki_lane,
             'sure_sn': round(time.time() - t0, 1)}
    ckpt_f.write(json.dumps(kayit) + '\n')
    ckpt_f.flush()
    if i % 10 == 0 or i == len(benim) - 1:
        hiz = ISTAT['lane_adim'] / max(1e-9, time.time() - t0)
        print(f'  birim {i+1}/{len(benim)} j1={b[0]} c1={b[1]} '
              f'lane={ISTAT["lane_adim"]:.4g} ({hiz:.3g}/sn) '
              f'hit={len(hit_kayit)+len(HITS)} {time.time()-t0:.0f} sn', flush=True)

tum_hit = list(hit_kayit)
for h in tum_hit:
    if 'k_skalar' not in h:
        k = skalar_yuruyus(hit_yama(h))
        h['k_skalar'] = hex(k)
        h['dogrulandi'] = (k == K_TASARIM_TAM)
json.dump({'hit': tum_hit, 'istat': ISTAT, 'dk_hedef': hex(DK_HEDEF),
           'k_tasarim': hex(K_TASARIM_TAM), 'shard': SHARD,
           'sure_sn': round(time.time() - t0, 1)},
          open(SONUC, 'w'), indent=1)
print(f'\nSHARD {SHARD} bitti: hit={len(tum_hit)} · lane={ISTAT["lane_adim"]:.4g} '
      f'· {time.time()-t0:.0f} sn → {SONUC}')
