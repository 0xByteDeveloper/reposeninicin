#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-2d: SING 3-BAYT SINIF TARAMASI — KARDEŞ-PAYLAŞIMI (2D) motoru.
V418-2c ile AYNI arama uzayı + AYNI kontrol-noktası dosyası (kayıpsız sürdürme);
motor: doğum-adımı koni izolasyonu (profil: calistir %37,7 + bz4 %31,8 +
flush %10 → hedeflenen 2-4×).

YAPISAL DEĞİŞİKLİKLER (uzay/semantic KORUNUR — sayaçlar bit-exact doğrulanır):
  1) DOĞRUDAN-v: fetch bayt matrisi (n,4) kurulmaz; adım-başı temel u32
     (BASE32) + yama sütunları doğrudan birleştirilir. bz4_yap YOK.
  2) GRUP SABİTLERİ: pos1 = p1 (birim sabiti) · pos2 = p2 (c2 grup sabiti)
     · p3 = kafes sabiti → geçerlilik filtreleri SKALER (per-lane maske yok).
  3) p3 DOĞUM KAFESİ: [ebeveyn × 255 v3] — 2D yayın ile v kurulumu
     (ebeveyn ekseni: val1/val2 sütunları; çocuk ekseni: v3 sütunu).
     İlk inişe dek yürütülür (ölümler kafeste) — SAĞKALANLAR kuyruğa
     resume-durumlu girer (ölü şeritler asla materialize olmaz).
  4) FLUSH: resume-adım gruplu; sağkalanlar N'e kadar yürür.

DOĞRULAMA:
  dogrula <p1-hex>  — birim sayaçları bit-exact karşılaştırır
  kontrol           — pozitif kontrol (yasal taban+uzantı+geç yama → TEK hit)
  tara <shard>      — 2 shard, JSONL kontrol-noktası (v418_2c dosyaları)
"""
import importlib.util
import inspect
import textwrap
import json
import os
import sys
import time

import numpy as np

MOD = sys.argv[1] if len(sys.argv) > 1 else 'tara'
if MOD == 'dogrula':
    SHARD = 0
else:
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
EBX_ORIG, EBP_GIRIS = v2a.EBX_ORIG, v2a.EBP_GIRIS
ORIG_BYTE = v2a.ORIG_BYTE
UZAY = v2a.UZAY
kapsam = v2a.kapsam
K_TASARIM_GERCEK = v2a.K_TASARIM
FETCH_B4, FETCH_BZ = v2a.FETCH_B4, v2a.FETCH_BZ
X86_OP_REG = v2a.X86_OP_REG
X86_OP_IMM = v2a.X86_OP_IMM
REG32_SET = v2a.REG32_SET
LANE = v2a.LANE
M32PY = v2a.M32PY

W = '/home/z/my-project/work/v393'
CKPT = f'{W}/v418_2c_ckpt_s{SHARD}.jsonl'   # v418_2c ile ORTAK (sürüme kayıpsız)
SONUC = f'{W}/v419_2d_ucbayt_sonuc_s{SHARD}.json'

# ---- adım tabloları ----
FETCH_EA = [a.fetch['ea'] if a.fetch else None for a in v2a.borular]
BASE32 = []      # adım fetch u32 tabanı (fetch yoksa None)
AKTIF = []       # [(p, d)] — adım penceresindeki UZAY konumları
for j in range(N):
    bz = FETCH_BZ[j]
    if bz == 0:
        BASE32.append(None)
        AKTIF.append([])
        continue
    b = FETCH_B4[j]
    base = 0
    for i in range(bz):
        base |= int(b[i]) << (8 * i)
    BASE32.append(base)
    ea = FETCH_EA[j]
    AKTIF.append([(ea + d, d) for d in range(bz) if (ea + d) in ORIG_BYTE])

P_ILK = {}
for p in UZAY:
    P_ILK.setdefault(min(kapsam[p]), []).append(p)
for j in P_ILK:
    P_ILK[j] = sorted(P_ILK[j])

EKSEN_U32 = {p: np.array([v for v in range(256) if v != ORIG_BYTE[p]],
                         dtype=U32) for p in UZAY}

# ==================== VAdimV: doğrudan-v calistir ====================
_kaynak = textwrap.dedent(inspect.getsource(v2a.VAdim.calistir))
_eski = """        if tur == 'FETCH':
            boyut = self.boyut
            if boyut == 4:
                v = (b4[:, 0].astype(U32) | (b4[:, 1].astype(U32) << U32(8)) |
                     (b4[:, 2].astype(U32) << U32(16)) |
                     (b4[:, 3].astype(U32) << U32(24)))
            elif boyut == 2:
                v = b4[:, 0].astype(U32) | (b4[:, 1].astype(U32) << U32(8))
            else:
                v = b4[:, 0].astype(U32)
            if mn == 'movsx':
"""
_yeni = """        if tur == 'FETCH':
            boyut = self.boyut
            v = v_giris
            if mn == 'movsx':
"""
assert _eski in _kaynak, 'FETCH bloğu kaynakta bulunamadı'
_v2_kaynak = _kaynak.replace(_eski, _yeni).replace(
    'def calistir(self, b4, ebx):', 'def calistir_v(self, v_giris, ebx):')
assert 'def calistir_v(self, v_giris, ebx):' in _v2_kaynak

# ---- FAZ-2: bayrak-canlılık (ölü yazmalar atlanır — birebir değer) ----
_B = []

# (A) aritmetik bloğu — 12/16 girinti
_eskiA = """            if mn in ('add', 'adc'):
                cf, zf, sf, ofl = binop_fl(a1, b1, s, 'add')
            elif mn in ('sub', 'sbb'):
                cf, zf, sf, ofl = binop_fl(a1, b1, s, 'sub')
            else:
                cf, zf, sf, ofl = SIFIR, (s == 0).astype(U32), \\
                    (s >> U32(31)).astype(U32), SIFIR"""
_yeniA = """            canli = self._flag_canli.get(n, ())
            if mn in ('add', 'adc'):
                cf = (s < a1).astype(U32) if 'cf' in canli else None
                zf = (s == 0).astype(U32) if 'zf' in canli else None
                sf = (s >> U32(31)).astype(U32) if 'sf' in canli else None
                ofl = (((~(a1 ^ b1)) & (a1 ^ s)) >> U32(31)).astype(U32) \\
                    if 'ofl' in canli else None
            elif mn in ('sub', 'sbb'):
                cf = (a1 < b1).astype(U32) if 'cf' in canli else None
                zf = (s == 0).astype(U32) if 'zf' in canli else None
                sf = (s >> U32(31)).astype(U32) if 'sf' in canli else None
                ofl = (((a1 ^ b1) & (a1 ^ s)) >> U32(31)).astype(U32) \\
                    if 'ofl' in canli else None
            else:
                cf = SIFIR if 'cf' in canli else None
                zf = (s == 0).astype(U32) if 'zf' in canli else None
                sf = (s >> U32(31)).astype(U32) if 'sf' in canli else None
                ofl = SIFIR if 'ofl' in canli else None"""
_B.append((_eskiA, _yeniA, 'aritmetik'))

# (B) neg kuyruğu — 12 girinti
_eskiB = """            self._yaz(R, t.reg_name(ops[0].reg), s)
            cf, zf, sf, ofl = binop_fl(SIFIR, a1, s, 'sub')"""
_yeniB = """            self._yaz(R, t.reg_name(ops[0].reg), s)
            canli = self._flag_canli.get(n, ())
            cf = (SIFIR < a1).astype(U32) if 'cf' in canli else None
            zf = (s == 0).astype(U32) if 'zf' in canli else None
            sf = (s >> U32(31)).astype(U32) if 'sf' in canli else None
            ofl = (((SIFIR ^ a1) & (SIFIR ^ s)) >> U32(31)).astype(U32) \\
                if 'ofl' in canli else None"""
_B.append((_eskiB, _yeniB, 'neg'))

# (C) kaydırma kuyruğu — 12 girinti
_eskiC = """            cf = cfn
            zf = (s == 0).astype(U32)
            sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32)
            ofl = SIFIR"""
_yeniC = """            canli = self._flag_canli.get(n, ())
            cf = cfn if 'cf' in canli else None
            zf = (s == 0).astype(U32) if 'zf' in canli else None
            sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32) \\
                if 'sf' in canli else None
            ofl = SIFIR if 'ofl' in canli else None"""
_B.append((_eskiC, _yeniC, 'kaydirma'))

# (D) bt kuyruğu — 12 girinti (sf koşullu yazma korunur)
_eskiD = """            cf = eski
            zf = (s == 0).astype(U32)
            sf = ((s >> U32(31)) & U32(1)).astype(U32) if genis == 32 else \\
                (sf if sf is not None else SIFIR)
            ofl = SIFIR"""
_yeniD = """            canli = self._flag_canli.get(n, ())
            cf = eski if 'cf' in canli else None
            zf = (s == 0).astype(U32) if 'zf' in canli else None
            if 'sf' in canli:
                sf = ((s >> U32(31)) & U32(1)).astype(U32) \\
                    if genis == 32 else (sf if sf is not None else SIFIR)
            ofl = SIFIR if 'ofl' in canli else None"""
_B.append((_eskiD, _yeniD, 'bt'))

# (E) xadd kuyruğu — 12 girinti
_eskiE = """            self._yaz(R, t.reg_name(ops[0].reg), a1)
            cf, zf, sf, ofl = binop_fl(a1, b1, a1 + b1, 'add')"""
_yeniE = """            self._yaz(R, t.reg_name(ops[0].reg), a1)
            canli = self._flag_canli.get(n, ())
            _s2 = a1 + b1
            cf = (_s2 < a1).astype(U32) if 'cf' in canli else None
            zf = (_s2 == 0).astype(U32) if 'zf' in canli else None
            sf = (_s2 >> U32(31)).astype(U32) if 'sf' in canli else None
            ofl = (((~(a1 ^ b1)) & (a1 ^ _s2)) >> U32(31)).astype(U32) \\
                if 'ofl' in canli else None"""
_B.append((_eskiE, _yeniE, 'xadd'))

# (F) shld/shrd kuyruğu — 12 girinti
_eskiF = """            cf = SIFIR
            zf = (s == 0).astype(U32)
            sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32)
            ofl = SIFIR"""
_yeniF = """            canli = self._flag_canli.get(n, ())
            cf = SIFIR if 'cf' in canli else None
            zf = (s == 0).astype(U32) if 'zf' in canli else None
            sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32) \\
                if 'sf' in canli else None
            ofl = SIFIR if 'ofl' in canli else None"""
_B.append((_eskiF, _yeniF, 'shld/shrd'))

for _eski_b, _yeni_b, _ad in _B:
    assert _eski_b in _v2_kaynak, f'blok bulunamadı: {_ad}'
    _v2_kaynak = _v2_kaynak.replace(_eski_b, _yeni_b)
print(f'faz-2 bayrak-canlılık: {len(_B)} blok değiştirildi')
_glb = {'np': np, 'U32': U32, 'M32PY': M32PY, 'X86_OP_REG': X86_OP_REG,
        'X86_OP_IMM': X86_OP_IMM, 'REG32_SET': REG32_SET, 'LANE': LANE}
exec(compile(_v2_kaynak, '<calistir_v>', 'exec'), _glb)


KOSUL_BAYRAK = {
    'o': frozenset({'ofl'}), 'no': frozenset({'ofl'}),
    'b': frozenset({'cf'}), 'c': frozenset({'cf'}), 'nae': frozenset({'cf'}),
    'ae': frozenset({'cf'}), 'nb': frozenset({'cf'}), 'nc': frozenset({'cf'}),
    'e': frozenset({'zf'}), 'z': frozenset({'zf'}),
    'ne': frozenset({'zf'}), 'nz': frozenset({'zf'}),
    'be': frozenset({'cf', 'zf'}), 'na': frozenset({'cf', 'zf'}),
    'a': frozenset({'cf', 'zf'}), 'nbe': frozenset({'cf', 'zf'}),
    's': frozenset({'sf'}), 'ns': frozenset({'sf'}),
    'l': frozenset({'sf', 'ofl'}), 'nge': frozenset({'sf', 'ofl'}),
    'ge': frozenset({'sf', 'ofl'}), 'nl': frozenset({'sf', 'ofl'}),
    'le': frozenset({'sf', 'ofl', 'zf'}), 'ng': frozenset({'sf', 'ofl', 'zf'}),
    'g': frozenset({'sf', 'ofl', 'zf'}), 'nle': frozenset({'sf', 'ofl', 'zf'}),
}


def _flag_io(mn):
    """(okuyanlar, yazanlar) — calistir bayrak akışının birebir haritası."""
    if mn in ('xor', 'or', 'and', 'add', 'sub', 'adc', 'sbb', 'neg', 'xadd'):
        okur = {'cf'} if mn in ('adc', 'sbb') else set()
        return okur, {'cf', 'zf', 'sf', 'ofl'}
    if mn in ('rol', 'ror', 'shl', 'sal', 'shr', 'sar', 'rcl', 'rcr',
              'bts', 'btr', 'btc', 'bt', 'shld', 'shrd'):
        okur = {'cf'} if mn in ('rcl', 'rcr') else set()
        return okur, {'cf', 'zf', 'sf', 'ofl'}
    if mn.startswith('cmov'):
        return KOSUL_BAYRAK.get(mn[4:], set()), set()
    if mn.startswith('set'):
        return KOSUL_BAYRAK.get(mn[3:], set()), set()
    return set(), set()


class VAdimV(v2a.VAdim):
    calistir_v = _glb['calistir_v']

    def flag_canli_hesapla(self):
        """Ters tarama ile ölü-bayrak analizi: her yazıcının, KENDİSİNDEN
        SONRA okunan yazmaçları hesaplanır (canli olmayan yazmalar atlanır)."""
        canli = set()
        self._flag_canli = {}
        for (n, t, tur) in reversed(self.emul):
            if n in self.dondur_yapisal or n in self.sabit_kosul:
                continue
            okur, yazar = _flag_io(t.mnemonic)
            self._flag_canli[n] = frozenset(canli & yazar)
            canli = (canli - yazar) | okur

    def _kosul_v(self, cc, cf, zf, sf, ofl):
        """Sadece koşulun okuduğu bayrakları dönüştürür (ölü bayrak None
        kalabilir — analiz hatası olursa YÜKSEK sesle patlar)."""
        if cc in ('o', 'no'):
            x = ofl.astype(bool)
            return x if cc == 'o' else ~x
        if cc in ('b', 'c', 'nae'):
            return cf.astype(bool)
        if cc in ('ae', 'nb', 'nc'):
            return ~cf.astype(bool)
        if cc in ('e', 'z'):
            return zf.astype(bool)
        if cc in ('ne', 'nz'):
            return ~zf.astype(bool)
        if cc in ('be', 'na'):
            return cf.astype(bool) | zf.astype(bool)
        if cc in ('a', 'nbe'):
            return ~cf.astype(bool) & ~zf.astype(bool)
        if cc == 's':
            return sf.astype(bool)
        if cc == 'ns':
            return ~sf.astype(bool)
        if cc in ('l', 'nge'):
            return sf.astype(bool) != ofl.astype(bool)
        if cc in ('ge', 'nl'):
            return sf.astype(bool) == ofl.astype(bool)
        if cc in ('le', 'ng'):
            return (sf.astype(bool) != ofl.astype(bool)) | zf.astype(bool)
        if cc in ('g', 'nle'):
            return (sf.astype(bool) == ofl.astype(bool)) & ~zf.astype(bool)
        raise RuntimeError(f'kosul {cc}?')


VADIMLAR = []
for _v in v2a.vadimlar:
    _vv = VAdimV.__new__(VAdimV)
    _vv.__dict__.update(_v.__dict__)
    _vv.flag_canli_hesapla()
    VADIMLAR.append(_vv)
print(f'VAdimV: {len(VADIMLAR)} adım · bayrak-canlılık analizi ✓ · '
      f'{time.time()-t0:.0f} sn', flush=True)

# ---- calistir_v ≡ calistir eşdeğerlik öz-denetimi ----
_rng = np.random.default_rng(41921)
for j in range(N):
    if FETCH_BZ[j] == 0:
        continue
    bz = FETCH_BZ[j]
    v_t = _rng.integers(0, 1 << (8 * bz), size=16,
                        dtype=np.uint64).astype(U32)
    b4 = np.zeros((16, 4), dtype=np.uint8)
    for i in range(bz):
        b4[:, i] = ((v_t >> U32(8 * i)) & U32(0xFF)).astype(np.uint8)
    ev = _rng.integers(0, 2 ** 32, size=16, dtype=np.uint64).astype(np.uint32)
    d1, y1 = v2a.vadimlar[j].calistir(b4, ev)
    d2, y2 = VADIMLAR[j].calistir_v(v_t, ev)
    assert np.array_equal(d1, d2) and np.array_equal(y1, y2), \
        f'calistir_v uyumsuz @adim {j}'
print(f'calistir_v eşdeğerlik: {sum(1 for j in range(N) if FETCH_BZ[j])} '
      f'adım TAM ✓', flush=True)

# ==================== TARAMA DURUMU ====================
CHUNK = 2_000_000
KUYRUK_MAX = 2_000_000
FLUSH_PARTI = 2_000_000
HEDEF_K = [K_TASARIM_GERCEK]
HITS = []
C12_HIT = {'c1': 0, 'c2': 0}
ISTAT = {'fork2': 0, 'fork3': 0, 'serit_adim': 0, 'flush': 0,
         'c1_olen': 0, 'c2_olen': 0, 'c3_olen': 0,
         'c1_biten': 0, 'c2_biten': 0, 'c3_biten': 0}
KUYRUK = []          # (resume, dogum, ebx, ebp, val1, pos2, val2, pos3, val3)
KUYRUK_N = 0
UNIT_P1 = [None]


def kuyruk_ek(resume, dogum, ebx, ebp, val1, pos2, val2, pos3, val3):
    global KUYRUK_N
    if len(ebx) == 0:
        return
    KUYRUK.append((resume, dogum, ebx, ebp, val1, pos2, val2, pos3, val3))
    KUYRUK_N += len(ebx)
    if KUYRUK_N >= KUYRUK_MAX:
        kuyruk_flush()


def v_flush(j, n, p1, val1, pos2, val2, pos3, val3):
    base = BASE32[j]
    if base is None:
        return None
    v = np.full(n, base, dtype=U32)
    for (p, d) in AKTIF[j]:
        cm = ~U32(0xFF << (8 * d))
        if p == p1:
            v &= cm
            v |= val1 << U32(8 * d)
        else:
            m = (pos2 == p)
            if m.any():
                v[m] = (v[m] & cm) | (val2[m] << U32(8 * d))
            m = (pos3 == p)
            if m.any():
                v[m] = (v[m] & cm) | (val3[m] << U32(8 * d))
    return v


def kuyruk_flush():
    global KUYRUK, KUYRUK_N
    if not KUYRUK:
        return
    hedef = HEDEF_K[0]
    p1 = UNIT_P1[0]
    grup = {}
    for paket in KUYRUK:
        grup.setdefault(paket[0], []).append(paket[1:])
    KUYRUK, KUYRUK_N = [], 0
    for resume in sorted(grup):
        parcalar = grup[resume]
        i = 0
        while i < len(parcalar):
            parti = []
            toplam = 0
            while i < len(parcalar) and toplam < FLUSH_PARTI:
                parti.append(parcalar[i])
                toplam += len(parcalar[i][2])
                i += 1
            dogum = np.concatenate([x[0] for x in parti])
            ebx = np.concatenate([x[1] for x in parti])
            ebp = np.concatenate([x[2] for x in parti])
            val1 = np.concatenate([x[3] for x in parti])
            pos2 = np.concatenate([x[4] for x in parti])
            val2 = np.concatenate([x[5] for x in parti])
            pos3 = np.concatenate([x[6] for x in parti])
            val3 = np.concatenate([x[7] for x in parti])
            ISTAT['flush'] += 1
            n = len(ebx)
            for jj in range(resume, N):
                v = v_flush(jj, n, p1, val1, pos2, val2, pos3, val3)
                d, yeni = VADIMLAR[jj].calistir_v(v, ebx)
                ISTAT['serit_adim'] += n
                ebx = yeni
                if (jj + 2) in INIS:
                    ebp = (ebp + d).astype(U32)
                    msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
                    if not msk.all():
                        ISTAT['c3_olen'] += int((~msk).sum())
                        if not msk.any():
                            ebx = ebx[:0]
                            break
                        ebx = ebx[msk]
                        ebp = ebp[msk]
                        val1 = val1[msk]
                        pos2 = pos2[msk]
                        val2 = val2[msk]
                        pos3 = pos3[msk]
                        val3 = val3[msk]
                        dogum = dogum[msk]
                        n = len(ebx)
            if len(ebx):
                ISTAT['c3_biten'] += len(ebx)
                for k in np.nonzero(ebx == U32(hedef))[0]:
                    HITS.append({'p1': hex(p1), 'v1': int(val1[k]),
                                 'p2': hex(int(pos2[k])), 'v2': int(val2[k]),
                                 'p3': hex(int(pos3[k])), 'v3': int(val3[k]),
                                 'j_dogum': int(dogum[k])})


def v_kafes(jj, p1, val1_p, p2, val2_p, p3, v3_u32, n_p):
    """p3 doğum kafesi v'si: ebeveyn ekseni (val1@p1, val2@p2 sütunları) ⊕
    çocuk ekseni (v3@p3 sütunu) → (n_p, 255) ravel."""
    base = BASE32[jj]
    if base is None:
        return None
    pu = np.full(n_p, base, dtype=U32)
    d3 = None
    for (p, d) in AKTIF[jj]:
        cm = ~U32(0xFF << (8 * d))
        if p == p1:
            pu &= cm
            pu |= val1_p << U32(8 * d)
        elif p == p2:
            pu &= cm
            pu |= val2_p << U32(8 * d)
        elif p == p3:
            d3 = d
    if d3 is None:
        return np.repeat(pu, 255)
    cm3 = ~U32(0xFF << (8 * d3))
    v = (pu[:, None] & cm3) | (v3_u32[None, :] << U32(8 * d3))
    return v.ravel()


def p3_dogum_izgara(j_dogum, ebx_p, ebp_p, val1_p, val2_p, p2, p3):
    """p3 çocukları: [ebeveyn × 255] — ilk inişe dek 2D yürüyüş; ölenler
    kafeste ayıklanır, sağkalanlar resume-durumlu kuyruğa."""
    v3_u32 = EKSEN_U32[p3]
    pb = max(1, CHUNK // 255)
    for p0 in range(0, len(ebx_p), pb):
        p1_ = min(p0 + pb, len(ebx_p))
        ex = ebx_p[p0:p1_]
        ep = ebp_p[p0:p1_]
        v1 = val1_p[p0:p1_]
        v2 = val2_p[p0:p1_]
        n_p = len(ex)
        # ilk iniş adımı: L = min{jj >= j_dogum : (jj+2) in INIS} (veya N)
        L = j_dogum
        while L < N and (L + 2) not in INIS:
            L += 1
        son = min(L, N - 1)
        ebx = np.repeat(ex, 255)
        ebp = np.repeat(ep, 255)
        val1 = np.repeat(v1, 255)
        val2 = np.repeat(v2, 255)
        val3 = np.tile(v3_u32, n_p)
        n = len(ebx)
        d = None
        for jj in range(j_dogum, son + 1):
            v = v_kafes(jj, UNIT_P1[0], v1, p2, v2, p3, v3_u32, n_p)
            d, yeni = VADIMLAR[jj].calistir_v(v, ebx)
            ISTAT['serit_adim'] += n
            ebx = yeni
        if L < N:
            ebp = (ebp + d).astype(U32)
            msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
            if not msk.all():
                ISTAT['c3_olen'] += int((~msk).sum())
            if msk.any():
                ksay = int(msk.sum())
                kuyruk_ek(L + 1, np.full(ksay, j_dogum, dtype=np.int64),
                          ebx[msk], ebp[msk], val1[msk],
                          np.full(ksay, p2, dtype=np.int64), val2[msk],
                          np.full(ksay, p3, dtype=np.int64), val3[msk])
        else:
            if len(ebx):
                ISTAT['c3_biten'] += len(ebx)
                for k in np.nonzero(ebx == U32(HEDEF_K[0]))[0]:
                    HITS.append({'p1': hex(UNIT_P1[0]), 'v1': int(val1[k]),
                                 'p2': hex(p2), 'v2': int(val2[k]),
                                 'p3': hex(p3), 'v3': int(val3[k]),
                                 'j_dogum': j_dogum})


def v_c2(jj, n, p1, val1, p2, val2):
    base = BASE32[jj]
    if base is None:
        return None
    v = np.full(n, base, dtype=U32)
    for (p, d) in AKTIF[jj]:
        cm = ~U32(0xFF << (8 * d))
        if p == p1:
            v &= cm
            v |= val1 << U32(8 * d)
        elif p == p2:
            v &= cm
            v |= val2 << U32(8 * d)
    return v


def c2_yuruyus(j_dogum, ebx_p, ebp_p, val1_p, p2, kisit3=None):
    """c2 grubu (pos2 = p2 SABİT): doğumdan N'e yürüyüş + p3 kafesleri.
    p3 doğrulama kuralları (v2c birebir): p3 != p2 (her zaman);
    jj == j_dogum → p3 > p2 ve p3 != p1."""
    p1 = UNIT_P1[0]
    n_p = len(ebx_p)
    if n_p == 0:
        return
    ebx = np.repeat(ebx_p, 255)
    ebp = np.repeat(ebp_p, 255)
    val1 = np.repeat(val1_p, 255)
    val2 = np.tile(EKSEN_U32[p2], n_p)
    n = len(ebx)
    for jj in range(j_dogum, N):
        if jj in P_ILK and n:
            for p3 in P_ILK[jj]:
                if kisit3 is not None and p3 not in kisit3:
                    continue
                ISTAT['fork3'] += n * 255      # teorik (geçerlilik öncesi)
                gecerli = (p3 != p2)
                if jj == j_dogum:
                    gecerli = gecerli and (p3 > p2) and (p3 != p1)
                if gecerli:
                    p3_dogum_izgara(jj, ebx, ebp, val1, val2, p2, p3)
        if n == 0:
            continue
        v = v_c2(jj, n, p1, val1, p2, val2)
        d, yeni = VADIMLAR[jj].calistir_v(v, ebx)
        ISTAT['serit_adim'] += n
        ebx = yeni
        if (jj + 2) in INIS:
            ebp = (ebp + d).astype(U32)
            msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
            if not msk.all():
                ISTAT['c2_olen'] += int((~msk).sum())
                if not msk.any():
                    return
                ebx = ebx[msk]
                ebp = ebp[msk]
                val1 = val1[msk]
                val2 = val2[msk]
                n = len(ebx)
    if n:
        ISTAT['c2_biten'] += n
        C12_HIT['c2'] += int((ebx == U32(HEDEF_K[0])).sum())


def v_c1(j, n, p1, val1):
    base = BASE32[j]
    if base is None:
        return None
    v = np.full(n, base, dtype=U32)
    for (p, d) in AKTIF[j]:
        if p == p1:
            cm = ~U32(0xFF << (8 * d))
            v &= cm
            v |= val1 << U32(8 * d)
    return v


def birim_isle(p1, kisit2=None, kisit3=None):
    """p1 birimi: c1 yürüyüşü + c2 grup doğumları (v2c uzayı birebir)."""
    UNIT_P1[0] = p1
    j1 = min(kapsam[p1])
    val1 = EKSEN_U32[p1]
    n = len(val1)
    ebx = np.full(n, EBX_ORIG[j1], dtype=U32)
    ebp = np.full(n, EBP_GIRIS[j1], dtype=U32)
    for j in range(j1, N):
        if j in P_ILK and n:
            for p2 in P_ILK[j]:
                if kisit2 is not None and p2 not in kisit2:
                    continue
                ISTAT['fork2'] += n * 255       # teorik (geçerlilik öncesi)
                gecerli = (p2 != p1)
                if j == j1:
                    gecerli = gecerli and (p2 > p1)
                if gecerli:
                    c2_yuruyus(j, ebx, ebp, val1, p2, kisit3=kisit3)
        if n == 0:
            continue
        v = v_c1(j, n, p1, val1)
        d, yeni = VADIMLAR[j].calistir_v(v, ebx)
        ISTAT['serit_adim'] += n
        ebx = yeni
        if (j + 2) in INIS:
            ebp = (ebp + d).astype(U32)
            msk = (ebp >= U32(IMG_LO)) & (ebp < U32(IMG_HI))
            if not msk.all():
                ISTAT['c1_olen'] += int((~msk).sum())
                if not msk.any():
                    ebx = ebx[:0]
                    ebp = ebp[:0]
                    n = 0
                    continue
                ebx = ebx[msk]
                ebp = ebp[msk]
                val1 = val1[msk]
                n = len(ebx)
    if n:
        ISTAT['c1_biten'] += n
        C12_HIT['c1'] += int((ebx == U32(HEDEF_K[0])).sum())


# ==================== POZİTİF KONTROL (v2c birebir port) ====================
if MOD == 'kontrol':
    print('\n=== POZİTİF KONTROL KURULUMU (2D motor) ===', flush=True)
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
        d, yeni = v2a.vadimlar[i].calistir(bz4k, ebx_a)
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

    # 2) taban yörüngesi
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
        d, yeni = v2a.vadimlar[i].calistir(bz4t, ebx_s)
        ebx_s = yeni
        if (i + 2) in INIS:
            ebp_s = (ebp_s + d).astype(U32)
            assert int(ebp_s[0]) >= IMG_LO and int(ebp_s[0]) < IMG_HI
    taban_ebx[N] = int(ebx_s[0])
    taban_ebp[N] = int(ebp_s[0])
    print(f'taban k: 0x{int(ebx_s[0]):08x}')

    # 3) yasal 2-bayt uzantı — vektörel arama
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
        dd = kp1 - ea
        if 0 <= dd < FETCH_BZ[i]:
            bz4k[:, dd] = kv1
        d, yeni = v2a.vadimlar[i].calistir(bz4k, ebx_a)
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

    # 4) 3. yama: son iniş sonrası ilk-okuma pozisyonu
    gec_poz = [p for j in sorted(P_ILK) if j > son_inis_pipe for p in P_ILK[j]]
    print(f'son iniş borusu: {son_inis_pipe} · geç pozisyon: {len(gec_poz)}')
    assert gec_poz, 'geç pozisyon yok'
    kp3 = gec_poz[0]
    kv3 = ORIG_BYTE[kp3] ^ 0xA5
    if kv3 == ORIG_BYTE[kp3]:
        kv3 = ORIG_BYTE[kp3] ^ 0x5A
    yama3 = {kp1: kv1, kp2: kv2, kp3: kv3}
    k_hedef = v2a.skalar_tam(yama3)
    print(f'3-bayt kontrol yaması: '
          f'{[(hex(p), hex(v)) for p, v in yama3.items()]}')
    print(f'hedef k (skalar): 0x{k_hedef:08x}')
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
        d, yeni = v2a.vadimlar[i].calistir(bz4t, ebx_s)
        ebx_s = yeni
        if (i + 2) in INIS:
            ebp_s = (ebp_s + d).astype(U32)
            if not (int(ebp_s[0]) >= IMG_LO and int(ebp_s[0]) < IMG_HI):
                yasal = False
                break
    print(f'kontrol yaması yasal: {yasal} · vektör k=0x{int(ebx_s[0]):08x}')
    assert yasal and int(ebx_s[0]) == k_hedef

    # 5) KISITLI TARAMA — 2D motorla
    HEDEF_K[0] = k_hedef
    print('\nKISITLI TARAMA (3 pozisyon, 2D motor) — TEK hit beklenir...',
          flush=True)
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
    json.dump({'hit': HITS, 'mod': 'kontrol_2d', 'hedef_k': hex(k_hedef),
               'yama': {hex(k): v for k, v in yama3.items()},
               'istat': ISTAT, 'c12_hit': C12_HIT},
              open(f'{W}/v419_2d_kontrol_sonuc.json', 'w'), indent=1)
    print(f"çapraz doğrulama: c1_hit={C12_HIT['c1']} c2_hit={C12_HIT['c2']} "
          f"(ikisi de 0 olmalı)")
    assert len(HITS) == 1 and HITS[0]['dogrulandi'], 'KONTROL BAŞARISIZ'
    print('2D POZİTİF KONTROL ✓')
    sys.exit(0)

# ==================== BİRİM DOĞRULAMA (bit-exact) ====================
if MOD == 'dogrula':
    p1 = int(sys.argv[2], 16)
    BEKLENIYEN = {
        0x1070e213: {'lane': 50150145, 'fork2': 260100, 'fork3': 199081050,
                     'c1_olen': 255, 'c2_olen': 195075, 'c3_olen': 49848675,
                     'c1_biten': 0, 'c2_biten': 0, 'c3_biten': 0, 'hit': 0},
        0x1070e219: {'lane': 731335236, 'fork2': 586500, 'fork3': 708953805,
                     'c1_biten': 0, 'c2_biten': 163, 'c3_biten': 546456,
                     'hit': 0},
    }
    print(f'\n=== BİRİM DOĞRULAMA: p1=0x{p1:x} (2D motor) ===', flush=True)
    t_birim = time.time()
    birim_isle(p1)
    kuyruk_flush()
    print(f'birim süresi: {time.time()-t_birim:.1f} sn')
    bek = BEKLENIYEN.get(p1)
    print(f'ISTAT: {ISTAT}')
    print(f'HITS:  {HITS}')
    if bek:
        alan = {'lane': ISTAT['serit_adim'], 'fork2': ISTAT['fork2'],
                'fork3': ISTAT['fork3'], 'c1_olen': ISTAT['c1_olen'],
                'c2_olen': ISTAT['c2_olen'], 'c3_olen': ISTAT['c3_olen'],
                'c1_biten': ISTAT['c1_biten'], 'c2_biten': ISTAT['c2_biten'],
                'c3_biten': ISTAT['c3_biten'], 'hit': len(HITS)}
        tam = True
        for k, v in bek.items():
            if alan[k] != v:
                print(f'  ✗ {k}: 2D={alan[k]} beklenen={v}')
                tam = False
            else:
                print(f'  ✓ {k}: {v}')
        print('BİRİM DOĞRULAMA: ' + ('TAM ✓ (bit-exact)' if tam else 'HATA'))
        sys.exit(0 if tam else 1)
    print('(bu birim için beklenen değer kayıtlı değil — sayaçlar yukarıda)')
    sys.exit(0)

# ==================== TAM TARAMA (v2c ile ortak kontrol-noktası) ====================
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

print(f'tarama (2D): {len(benim)} birim (shard {SHARD}) · '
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
           'c12_hit': C12_HIT, 'motor': 'v419_2d',
           'k_hedef': hex(K_TASARIM_GERCEK),
           'sure_sn': round(time.time() - t0, 1)},
          open(SONUC, 'w'), indent=1)
print(f'\nSHARD {SHARD} (2D) bitti: hit={len(tum_hit)} · '
      f'lane={ISTAT["serit_adim"]:.4g} · {time.time()-t0:.0f} sn → {SONUC}')
