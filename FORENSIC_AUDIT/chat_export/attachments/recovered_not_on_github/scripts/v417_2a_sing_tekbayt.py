#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-2a: SING 1-BAYT SINIF KAPANIŞI — Δk_sing=0x862a063d (k=0x8128c1fc →
tasarım 0x0702c7c1) için 2606 baytlık atfüzyon uzayının tam 1-bayt taraması.

YENİ YAPISAL KISIT — SING İNİŞ MODELİ (Y298):
  EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ iniş-adımları]  (818/818 · 517 iniş)
  dağıtım: add ebp,<delta>; jmp ebp (veya push ebp; ret)
  buda: yamalı yürüyüşte iniş ∈ imaj [0x10000000, 0x10bf8200)

VEKTÖREL DERLEYİCİ: v416_2b skalar motorunun tam-program aynası:
  iz-geçişi (36) dondurma · PF/bayrak-yoksun koşullar iz-sabiti ·
  koşullu dondurma (bsf/bsr src=0, kayıt-sayılı shld/shrd) · birebir flag modeli.

ÇIKTI: v417_2a_sing_tekbayt.json
"""
import json
import sys
import time
import importlib.util
import numpy as np
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM

spec = importlib.util.spec_from_file_location(
    'sm', '/home/z/my-project/scripts/v416_2b_sing_motoru.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

W = '/home/z/my-project/work/v393'
M32PY = 0xFFFFFFFF
U32 = np.uint32
IMG_LO, IMG_HI = 0x10000000, 0x10bf8200
K_GOZLENEN = 0x8128c1fc
DK_HEDEF = 0x862a063d
K_TASARIM = K_GOZLENEN ^ DK_HEDEF      # 0x0702c7c1
PF_KOSUL = {'p', 'pe', 'np', 'po'}
REG32_SET = m.REG32_SET
LANE = m.LANE
TAMIZ = m.TAMIZ

t0 = time.time()
borular = m.borulari_kur()
N = len(borular)
adimlar = m.adimlar
IMG = m.IMG
va2off = m.va2off

# ---- orijinal yörüngeler ----
EBX_ORIG = [m.RESET_EBX]
ebx = m.RESET_EBX
deltalar = []
for a in borular:
    d, yeni, _, _, _ = a.replay(ebx)
    deltalar.append(d)
    EBX_ORIG.append(yeni)
    ebx = yeni
assert EBX_ORIG[-1] == K_GOZLENEN

yazici_insn = [k['insn'] for k in adimlar[1:]]
reset_insn = adimlar[0]['insn']
ebp_iz = {}
hedef_insn = set(yazici_insn) | {reset_insn}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n in hedef_insn:
                ebp_iz[n] = int(p[9], 16)
            if n > 141307700:
                break
ebp_serisi = [ebp_iz[reset_insn]] + [ebp_iz[n] for n in yazici_insn]  # 820

# iniş adımları (1-bazlı adım j: EBP_j = EBP_{j-1} + delta_{j-1})
inis = [j for j in range(2, 820)
        if (ebp_serisi[j] - ebp_serisi[j-1]) & M32PY == deltalar[j-2]]
INIS = set(inis)
print(f'iniş adımı: {len(INIS)} · model 818/818 (v417_3a)')

# EBP_GIRIS[i] = pipe i (0-bazlı) GİRİŞİNDEKİ EBP (= ebp_serisi[i+1])
EBP_GIRIS = [ebp_serisi[1]]
for i in range(N):
    _e = EBP_GIRIS[i]
    if (i + 2) in INIS:
        _e = (_e + deltalar[i]) & M32PY
    EBP_GIRIS.append(_e)
seri_ok = all(EBP_GIRIS[i] == ebp_serisi[i + 1] for i in range(N))
print(f'EBP giriş serisi izle birebir: {seri_ok} ({N}/{N} beklenir)')
assert seri_ok

# ---- uzay ----
etki = json.load(open(f'{W}/v416_2c_sing_etki_haritasi.json'))
kapsam = {int(k, 16): v for k, v in etki['etkili_bayt_konum'].items()}
UZAY = sorted(kapsam)
ORIG_BYTE = {p: IMG[va2off(p)] for p in UZAY}
print(f'atfüzyon uzayı: {len(UZAY)} bayt · hedef k=0x{K_TASARIM:08x}')


# ---- VEKTÖREL DERLEYİCİ ----
class VAdim:
    def __init__(self, a):
        self.a = a
        self.fetch = a.fetch
        self.boyut = a.fetch['boyut'] if a.fetch else 0
        self.donmus = dict(a.donmus)
        a.replay(m.RESET_EBX)
        self.gecis = dict(getattr(a, 'gecis', {}))
        self.emul = list(a.emul)
        self.iz = m.iz
        self.sabit_kosul = {}
        self.kosullu_dondur = set()
        self.dondur_yapisal = {}
        self._on_isle()
        # çapraz-denetim: kayıtlı gecis kümesi yapısal planın alt kümesi olmalı
        for n, (ad, val) in self.gecis.items():
            plan = self.dondur_yapisal.get(n)
            assert plan is not None and any(a == ad and v == val for a, v in plan), \
                f'yapısal plan/gecis uyuşmazlığı: {n}'

    def _iz_sonra(self, n):
        return self.iz.get(n + 1)

    def _izden_kosul(self, n, t):
        once, sonra = self.iz[n], self._iz_sonra(n)
        if sonra is None:
            return None
        if t.mnemonic.startswith('cmov'):
            hedef = t.reg_name(t.operands[0].reg)
            tam = hedef if hedef in REG32_SET else LANE[hedef][0]
            return once[TAMIZ[tam]] != sonra[TAMIZ[tam]]
        hedef = t.reg_name(t.operands[0].reg)
        tam = LANE[hedef][0]
        sh = LANE[hedef][1]
        return bool((sonra[TAMIZ[tam]] >> sh) & 1)

    def _donus_degeri(self, n, t):
        """İz-geçişi dondurma değeri: yazılan yazmaç(lar)ın iz-sonrası değeri."""
        sonra = self._iz_sonra(n)
        if sonra is None:
            return None
        cikti = []
        for op in t.operands:
            if op.type == X86_OP_REG:
                ad = t.reg_name(op.reg)
                if ad in REG32_SET:
                    cikti.append((ad, sonra[TAMIZ[ad]]))
                elif ad in LANE:
                    tam, sh, bit = LANE[ad]
                    cikti.append((ad, (sonra[TAMIZ[tam]] >> sh) & ((1 << bit) - 1)))
        return cikti

    def _on_isle(self):
        """YAPISAL dondurma planı — skalar motorun kontrol akışının aynası:
        adc/sbb/rcl/rcr bayrak-yoksun → SESSİZ dondurma (gecis sözlüğüne
        yazmaç değişmediyse kaydedilmez — bu yüzden burada türetilir);
        shld/shrd IMM-sayı > genişlik → dondurma; cmov/set PF veya
        bayrak-yoksun → iz-sabiti koşul."""
        bayrak_var = False
        for (n, t, tur) in self.emul:
            mn = t.mnemonic
            genis_hedef = self._genislik(t.reg_name(t.operands[0].reg)) \
                if t.operands and t.operands[0].type == X86_OP_REG else 32
            yapisal_dondur = False
            if mn in ('adc', 'sbb', 'rcl', 'rcr') and not bayrak_var:
                yapisal_dondur = True
            if mn in ('shld', 'shrd') and len(t.operands) == 3 \
                    and t.operands[2].type == X86_OP_IMM \
                    and (t.operands[2].imm & 31) > genis_hedef:
                yapisal_dondur = True
            if yapisal_dondur:
                degerler = self._donus_degeri(n, t)
                if degerler is not None:
                    self.dondur_yapisal[n] = degerler
                continue
            if mn.startswith(('cmov', 'set')):
                cc = mn[4:] if mn.startswith('cmov') else mn[3:]
                if (cc in PF_KOSUL) or (not bayrak_var):
                    sabit = self._izden_kosul(n, t)
                    if sabit is not None:
                        self.sabit_kosul[n] = sabit
                    else:
                        degerler = self._donus_degeri(n, t)
                        if degerler is not None:
                            self.dondur_yapisal[n] = degerler
            if mn in ('bsf', 'bsr'):
                self.kosullu_dondur.add(n)
            if mn in ('shld', 'shrd') and len(t.operands) == 3 \
                    and t.operands[2].type == X86_OP_REG:
                self.kosullu_dondur.add(n)
            if mn in ('add', 'adc', 'sub', 'sbb', 'xor', 'or', 'and', 'neg',
                      'xadd', 'rol', 'ror', 'shl', 'sal', 'shr', 'sar',
                      'rcl', 'rcr', 'bts', 'btr', 'btc', 'bt', 'shld', 'shrd'):
                bayrak_var = True

    def _oku_reg(self, R, ad):
        if ad in REG32_SET:
            return R[ad]
        tam, sh, bit = LANE[ad]
        return (R[tam] >> U32(sh)) & U32((1 << bit) - 1)

    def _yaz(self, R, ad, deger):
        if ad in REG32_SET:
            R[ad] = deger.astype(U32)
        else:
            tam, sh, bit = LANE[ad]
            maske = U32(((1 << bit) - 1) << sh)
            R[tam] = (R[tam] & ~maske) | ((deger.astype(U32) << U32(sh)) & maske)

    def _genislik(self, ad):
        return 32 if ad in REG32_SET else LANE[ad][2]

    def _dondur_deger(self, n, hedef_ad, n_lane):
        sonra = self._iz_sonra(n)
        if sonra is None:
            return None
        if hedef_ad in REG32_SET:
            return np.full(n_lane, sonra[TAMIZ[hedef_ad]], dtype=U32)
        tam, sh, bit = LANE[hedef_ad]
        return np.full(n_lane, (sonra[TAMIZ[tam]] >> sh) & ((1 << bit) - 1),
                       dtype=U32)

    def _kosul_v(self, cc, cf, zf, sf, ofl):
        if cf is None:
            raise RuntimeError(f'koşul {cc} bayrak yok')
        c, z, s, o = cf.astype(bool), zf.astype(bool), sf.astype(bool), \
            ofl.astype(bool)
        K = {'o': o, 'no': ~o, 'b': c, 'c': c, 'nae': c, 'ae': ~c, 'nb': ~c,
             'nc': ~c, 'e': z, 'z': z, 'ne': ~z, 'nz': ~z, 'be': c | z,
             'na': c | z, 'a': ~c & ~z, 'nbe': ~c & ~z, 's': s, 'ns': ~s,
             'l': s != o, 'nge': s != o, 'ge': s == o, 'nl': s == o,
             'le': (s != o) | z, 'ng': (s != o) | z, 'g': (s == o) & ~z,
             'nle': (s == o) & ~z}
        if cc not in K:
            raise RuntimeError(f'koşul {cc}?')
        return K[cc]

    def calistir(self, b4, ebx):
        n_lane = len(ebx)
        R = {ad: np.full(n_lane, self.donmus[ad], dtype=U32) for ad in self.donmus}
        R['ebx'] = ebx.astype(U32).copy()
        cf = zf = sf = ofl = None
        N1 = np.full(n_lane, 1, dtype=U32)
        SIFIR = np.zeros(n_lane, dtype=U32)

        def oku(op, t):
            if op.type == X86_OP_REG:
                return self._oku_reg(R, t.reg_name(op.reg))
            if op.type == X86_OP_IMM:
                return np.full(n_lane, op.imm & M32PY, dtype=U32)
            raise RuntimeError('mem operand (lea dışı)')

        def binop_fl(a, b, s, tur):
            zf_v = (s == 0).astype(U32)
            sf_v = (s >> U32(31)).astype(U32)
            if tur == 'add':
                return ((s < a).astype(U32), zf_v, sf_v,
                        (((~(a ^ b)) & (a ^ s)) >> U32(31)).astype(U32))
            return ((a < b).astype(U32), zf_v, sf_v,
                    (((a ^ b) & (a ^ s)) >> U32(31)).astype(U32))

        for (n, t, tur) in self.emul:
            if n in self.dondur_yapisal:
                for (ad, val) in self.dondur_yapisal[n]:
                    self._yaz(R, ad, np.full(n_lane, val, dtype=U32))
                continue
            mn, ops = t.mnemonic, t.operands
            if tur == 'FETCH':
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
                    bit = boyut * 8
                    v = np.where(v >= U32(1 << (bit - 1)), v - U32(1 << bit),
                                 v).astype(U32)
                self._yaz(R, self.fetch['hedef'], v)
                continue
            if n in self.sabit_kosul:
                kosul = self.sabit_kosul[n]
                if mn.startswith('cmov'):
                    if kosul:
                        self._yaz(R, t.reg_name(ops[0].reg), oku(ops[1], t))
                else:
                    self._yaz(R, t.reg_name(ops[0].reg),
                              np.full(n_lane, 1 if kosul else 0, dtype=U32))
                continue
            if mn == 'mov':
                self._yaz(R, t.reg_name(ops[0].reg), oku(ops[1], t))
            elif mn in ('movzx', 'movsx'):
                d = oku(ops[1], t)
                if mn == 'movsx':
                    b = ops[1].size * 8
                    d = np.where(d >= U32(1 << (b - 1)), d - U32(1 << b),
                                 d).astype(U32)
                self._yaz(R, t.reg_name(ops[0].reg), d)
            elif mn == 'lea':
                mm = ops[1].mem
                toplam = np.zeros(n_lane, dtype=U32)
                if mm.base != 0:
                    toplam = toplam + self._oku_reg(R, t.reg_name(mm.base))
                if mm.index != 0:
                    toplam = toplam + \
                        self._oku_reg(R, t.reg_name(mm.index)) * U32(mm.scale)
                self._yaz(R, t.reg_name(ops[0].reg),
                          toplam + np.full(n_lane, mm.disp & M32PY, dtype=U32))
            elif mn in ('xor', 'or', 'and', 'add', 'sub', 'adc', 'sbb'):
                a1 = oku(ops[0], t)
                b1 = oku(ops[1], t)
                if mn == 'xor':
                    s = a1 ^ b1
                elif mn == 'or':
                    s = a1 | b1
                elif mn == 'and':
                    s = a1 & b1
                elif mn == 'add':
                    s = a1 + b1
                elif mn == 'sub':
                    s = a1 - b1
                elif mn == 'adc':
                    if cf is None:
                        raise RuntimeError(f'#{n} adc CF yok')
                    s = a1 + b1 + cf
                else:
                    if cf is None:
                        raise RuntimeError(f'#{n} sbb CF yok')
                    s = a1 - b1 - cf
                self._yaz(R, t.reg_name(ops[0].reg), s)
                if mn in ('add', 'adc'):
                    cf, zf, sf, ofl = binop_fl(a1, b1, s, 'add')
                elif mn in ('sub', 'sbb'):
                    cf, zf, sf, ofl = binop_fl(a1, b1, s, 'sub')
                else:
                    cf, zf, sf, ofl = SIFIR, (s == 0).astype(U32), \
                        (s >> U32(31)).astype(U32), SIFIR
            elif mn == 'not':
                self._yaz(R, t.reg_name(ops[0].reg), ~oku(ops[0], t))
            elif mn == 'neg':
                a1 = oku(ops[0], t)
                s = U32(0) - a1
                self._yaz(R, t.reg_name(ops[0].reg), s)
                cf, zf, sf, ofl = binop_fl(SIFIR, a1, s, 'sub')
            elif mn in ('inc', 'dec'):
                a1 = oku(ops[0], t)
                s = a1 + N1 if mn == 'inc' else a1 - N1
                self._yaz(R, t.reg_name(ops[0].reg), s)
            elif mn in ('rol', 'ror', 'shl', 'sal', 'shr', 'sar', 'rcl', 'rcr'):
                hedef_ad = t.reg_name(ops[0].reg)
                a1 = oku(ops[0], t)
                k = np.full(n_lane, ops[1].imm, dtype=U32) \
                    if ops[1].type == X86_OP_IMM else oku(ops[1], t)
                genis = self._genislik(hedef_ad)
                msk = np.full(n_lane, (1 << genis) - 1, dtype=U32)
                am = a1 & msk
                kk0 = k & U32(31)
                if mn in ('rol', 'ror'):
                    kk = k % U32(genis)
                    kks = np.where(kk == 0, U32(1), kk)
                    if mn == 'rol':
                        s = np.where(kk == 0, am,
                                     ((am << kks) | (am >> (U32(genis) - kks))) & msk)
                        cfn = np.where(kk == 0, SIFIR,
                                       (am >> (U32(genis) - kks)) & U32(1))
                    else:
                        s = np.where(kk == 0, am,
                                     ((am >> kks) | (am << (U32(genis) - kks))) & msk)
                        cfn = np.where(kk == 0, SIFIR,
                                       np.where(kk == U32(1), am & U32(1),
                                                (am >> (kks - U32(1))) & U32(1)))
                elif mn in ('shl', 'sal'):
                    s = (am << kk0) & msk
                    cfn = np.where((kk0 > 0) & (kk0 <= U32(genis)),
                                   (am >> (U32(genis) - kk0)) & U32(1), SIFIR)
                elif mn == 'shr':
                    s = np.where(kk0 < U32(genis), am >> kk0, SIFIR)
                    cfn = np.where((kk0 > 0) & (kk0 <= U32(genis)),
                                   (am >> (kk0 - U32(1))) & U32(1), SIFIR)
                elif mn == 'sar':
                    isar = np.where(am >= U32(1 << (genis - 1)),
                                    am.astype(np.int64) - (1 << genis),
                                    am.astype(np.int64))
                    s = np.where(kk0 < U32(genis),
                                 (isar >> kk0.astype(np.int64)) & int(msk[0]),
                                 np.where(isar < 0,
                                          np.full(n_lane, (1 << genis) - 1,
                                                  dtype=np.int64),
                                          np.zeros(n_lane, dtype=np.int64)))
                    s = s.astype(U32)
                    cfn = SIFIR
                else:  # rcl / rcr
                    if cf is None:
                        raise RuntimeError(f'#{n} rcl/rcr CF yok')
                    kk = k % U32(genis + 1)
                    kks = np.where(kk == 0, U32(1), kk)
                    if mn == 'rcl':
                        g = (am << kks) | (cf << (kks - U32(1))) | \
                            (am >> (U32(genis + 1) - kks))
                    else:
                        g = (am >> kks) | (cf << (kks - U32(1))) | \
                            (am << (U32(genis + 1) - kks))
                    s = np.where(kk == 0, am, g & msk)
                    cfn = SIFIR
                self._yaz(R, hedef_ad, s)
                cf = cfn
                zf = (s == 0).astype(U32)
                sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32)
                ofl = SIFIR
            elif mn in ('bts', 'btr', 'btc', 'bt'):
                hedef_ad = t.reg_name(ops[0].reg)
                a1 = oku(ops[0], t)
                b1 = oku(ops[1], t)
                genis = self._genislik(hedef_ad)
                bt_ = b1 % U32(genis)
                eski = (a1 >> bt_) & U32(1)
                if mn == 'bts':
                    s = a1 | (U32(1) << bt_)
                elif mn == 'btr':
                    s = a1 & ~(U32(1) << bt_)
                elif mn == 'btc':
                    s = a1 ^ (U32(1) << bt_)
                else:
                    s = a1
                if mn != 'bt':
                    self._yaz(R, hedef_ad, s)
                cf = eski
                zf = (s == 0).astype(U32)
                sf = ((s >> U32(31)) & U32(1)).astype(U32) if genis == 32 else \
                    (sf if sf is not None else SIFIR)
                ofl = SIFIR
            elif mn == 'bswap':
                hedef_ad = t.reg_name(ops[0].reg)
                if self._genislik(hedef_ad) == 32:
                    a1 = oku(ops[0], t)
                    s = ((a1 & U32(0xff)) << U32(24)) | \
                        ((a1 & U32(0xff00)) << U32(8)) | \
                        ((a1 >> U32(8)) & U32(0xff00)) | \
                        ((a1 >> U32(24)) & U32(0xff))
                    self._yaz(R, hedef_ad, s)
            elif mn in ('shld', 'shrd'):
                hedef_ad = t.reg_name(ops[0].reg)
                a1 = oku(ops[0], t)
                b1 = oku(ops[1], t)
                genis = self._genislik(hedef_ad)
                msk = np.full(n_lane, (1 << genis) - 1, dtype=U32)
                if ops[2].type == X86_OP_IMM:
                    k = np.full(n_lane, ops[2].imm & 31, dtype=U32)
                else:
                    k = oku(ops[2], t) & U32(31)
                kks = np.where(k == 0, U32(1), k)
                if mn == 'shld':
                    s = np.where(k == 0, a1 & msk,
                                 (((a1 & msk) << kks) |
                                  ((b1 & msk) >> (U32(genis) - kks))) & msk)
                else:
                    s = np.where(k == 0, a1 & msk,
                                 (((a1 & msk) >> kks) |
                                  ((b1 & msk) << (U32(genis) - kks))) & msk)
                if n in self.kosullu_dondur:
                    don = self._dondur_deger(n, hedef_ad, n_lane)
                    if don is not None:
                        s = np.where(k > U32(genis), don, s).astype(U32)
                self._yaz(R, hedef_ad, s)
                cf = SIFIR
                zf = (s == 0).astype(U32)
                sf = ((s & msk[0]) >> U32(genis - 1)).astype(U32)
                ofl = SIFIR
            elif mn in ('bsf', 'bsr'):
                hedef_ad = t.reg_name(ops[0].reg)
                a1 = oku(ops[1], t)
                sifir = a1 == 0
                if mn == 'bsf':
                    p1 = np.where(sifir, U32(1), a1)
                    p2 = (p1 & (-p1).astype(U32))
                    hesap = np.zeros(n_lane, dtype=U32)
                    for bit in range(32):
                        hesap = np.where(p2 == U32(1 << bit),
                                         np.full(n_lane, bit, dtype=U32), hesap)
                else:
                    hesap = np.zeros(n_lane, dtype=U32)
                    for bit in range(31, -1, -1):
                        hesap = np.where((a1 >> U32(bit)) & U32(1) != 0,
                                         np.full(n_lane, bit, dtype=U32), hesap)
                if n in self.kosullu_dondur:
                    don = self._dondur_deger(n, hedef_ad, n_lane)
                    if don is not None:
                        hesap = np.where(sifir, don, hesap).astype(U32)
                self._yaz(R, hedef_ad, hesap)
            elif mn == 'xadd':
                a1 = oku(ops[0], t)
                b1 = oku(ops[1], t)
                self._yaz(R, t.reg_name(ops[1].reg), a1 + b1)
                self._yaz(R, t.reg_name(ops[0].reg), a1)
                cf, zf, sf, ofl = binop_fl(a1, b1, a1 + b1, 'add')
            elif mn == 'xchg':
                a1 = oku(ops[0], t)
                b1 = oku(ops[1], t)
                self._yaz(R, t.reg_name(ops[0].reg), b1)
                self._yaz(R, t.reg_name(ops[1].reg), a1)
            elif mn.startswith('cmov'):
                kosul = self._kosul_v(mn[4:], cf, zf, sf, ofl)
                d = oku(ops[1], t)
                mevcut = self._oku_reg(R, t.reg_name(ops[0].reg))
                self._yaz(R, t.reg_name(ops[0].reg),
                          np.where(kosul, d, mevcut).astype(U32))
            elif mn.startswith('set'):
                kosul = self._kosul_v(mn[3:], cf, zf, sf, ofl)
                self._yaz(R, t.reg_name(ops[0].reg), kosul.astype(U32))
            else:
                raise RuntimeError(f'vektör: {mn} {t.op_str} #{n}')
        yeni = R['ebx']
        return (yeni ^ ebx.astype(U32)).astype(U32), yeni


print('VAdim derleniyor...', flush=True)
vadimlar = [VAdim(a) for a in borular]
print(f'  819 adım · {time.time()-t0:.0f} sn')

# ---- derleyici↔skalar çapraz doğrulama ----
rng = np.random.default_rng(41721)
hata = 0
hata_adim = []
for j in range(N):
    a = borular[j]
    if not a.fetch:
        continue
    ea, bz = a.fetch['ea'], a.fetch['boyut']
    off = va2off(ea)
    b4 = rng.integers(0, 256, size=(12, 4), dtype=np.uint8)
    ev = rng.integers(0, 2**32, size=12, dtype=np.uint64).astype(np.uint32)
    d_v, _ = vadimlar[j].calistir(b4, ev)
    for lane in range(12):
        yama = {ea + i: int(b4[lane, i]) for i in range(bz)}
        d_s, _, _, _, _ = a.replay(int(ev[lane]), yama=yama)
        if int(d_v[lane]) != d_s:
            hata += 1
            if len(hata_adim) < 10:
                hata_adim.append(j)
print(f'derleyici↔skalar: {hata} uyumsuzluk (0 olmalı) · {time.time()-t0:.0f} sn')
if hata:
    print('  hatalı adımlar:', hata_adim)
    sys.exit(1)

# ---- adaylar + patch tabloları ----
adaylar = []            # (p, v, i0) — i0'a göre sıralı
for p in UZAY:
    i0 = min(kapsam[p])
    for v in range(256):
        if v != ORIG_BYTE[p]:
            adaylar.append((p, v, i0))
adaylar.sort(key=lambda x: (x[2], x[0], x[1]))
M = len(adaylar)
print(f'aday: {M} (1-bayt)')

# pipe → (aday indeksleri sıralı, bayt-ofsetleri, değerler)
PIPE_PATCH = [[] for _ in range(N)]
for idx, (p, v, i0) in enumerate(adaylar):
    for i in kapsam[p]:
        if i < i0:
            continue
        PIPE_PATCH[i].append((idx, p - borular[i].fetch['ea'], v))
PIPE_PATCH = [np.array(x, dtype=np.int64).reshape(-1, 3) if x else None
              for x in PIPE_PATCH]

FETCH_B4 = []
FETCH_BZ = []
for a in borular:
    ea, bz = a.fetch['ea'], a.fetch['boyut']
    off = va2off(ea)
    FETCH_B4.append(np.frombuffer(IMG[off:off+bz], dtype=np.uint8))
    FETCH_BZ.append(bz)

# enjeksiyon grupları: i0 → aday aralığı [lo, hi)
i0_sirali = []
for idx, (p, v, i0) in enumerate(adaylar):
    if not i0_sirali or i0_sirali[-1][0] != i0:
        i0_sirali.append([i0, idx, idx + 1])
    else:
        i0_sirali[-1][2] = idx + 1
INJEKSIYON = {i0: (lo, hi) for i0, lo, hi in i0_sirali}


def tek_yuruyus(yama, budakli=False):
    ebx_l = np.array([m.RESET_EBX], dtype=U32)
    ebp_l = np.array([EBP_GIRIS[0]], dtype=U32)
    for i in range(N):
        bz4 = np.zeros((1, 4), dtype=np.uint8)
        bz4[0, :FETCH_BZ[i]] = FETCH_B4[i]
        for pos, val in yama.items():
            d = pos - borular[i].fetch['ea']
            if 0 <= d < FETCH_BZ[i]:
                bz4[0, d] = val
        d, yeni = vadimlar[i].calistir(bz4, ebx_l)
        ebx_l = yeni
        if (i + 2) in INIS:
            ebp_l = (ebp_l + d).astype(U32)
            if budakli and not bool((ebp_l >= U32(IMG_LO)).all() and
                                    (ebp_l < U32(IMG_HI)).all()):
                return None, i
    return int(ebx_l[0]), N


k0, _ = tek_yuruyus({})
print(f'\nyamasız vektör yürüyüşü: k=0x{k0:08x} '
      f'({"✓" if k0 == K_GOZLENEN else "✗ HATA"})')
assert k0 == K_GOZLENEN
k_s1, _ = tek_yuruyus({0x1070ec23: 0x5A})
k_s2, _ = tek_yuruyus({0x1070ec00: 0x5A})
print(f's1 POZİTİF KONTROL: k=0x{k_s1:08x} (0x031244e6 beklenir) '
      f'{"✓" if k_s1 == 0x031244e6 else "✗ HATA"}')
print(f's2 POZİTİF KONTROL: k=0x{k_s2:08x} (0xd2de0f0d beklenir) '
      f'{"✓" if k_s2 == 0xd2de0f0d else "✗ HATA"}')
assert k_s1 == 0x031244e6 and k_s2 == 0xd2de0f0d


def tarama(budakli):
    ebx_a = np.empty(0, dtype=U32)
    ebp_a = np.empty(0, dtype=U32)
    id_a = np.empty(0, dtype=np.int64)
    olduren = 0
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
            yer = np.searchsorted(id_a, pp[:, 0])
            yer = np.clip(yer, 0, len(id_a) - 1)
            gecerli = id_a[yer] == pp[:, 0]
            yy = yer[gecerli]
            bz4[yy, pp[gecerli, 1]] = pp[gecerli, 2].astype(np.uint8)
        d, yeni = vadimlar[i].calistir(bz4, ebx_a)
        ebx_a = yeni
        if (i + 2) in INIS:
            ebp_a = (ebp_a + d).astype(U32)
            if budakli:
                msk = (ebp_a >= U32(IMG_LO)) & (ebp_a < U32(IMG_HI))
                olduren += int((~msk).sum())
                if not msk.any():
                    ebx_a = ebx_a[:0]; ebp_a = ebp_a[:0]; id_a = id_a[:0]
                    continue
                if not msk.all():
                    ebx_a, ebp_a, id_a = ebx_a[msk], ebp_a[msk], id_a[msk]
    return ebx_a, id_a, olduren


print('\nTARAMA-A (budasız — saf Δk sınıf kapanışı)...', flush=True)
tA = time.time()
kA, idA, _ = tarama(False)
hitA = [adaylar[int(x)] for x in idA[np.nonzero(kA == U32(K_TASARIM))[0]]]
print(f'  {time.time()-tA:.0f} sn · bitiş {len(kA)} · HIT {len(hitA)}')
for h in hitA[:20]:
    print(f'    ★ 0x{h[0]:x}: 0x{ORIG_BYTE[h[0]]:02x}→0x{h[1]:02x} '
          f'(ilk-etki adım {h[2]+1})')

print('TARAMA-B (iniş-budalı — yürüyüş-yasal alt küme)...', flush=True)
tB = time.time()
kB, idB, old = tarama(True)
hitB = [adaylar[int(x)] for x in idB[np.nonzero(kB == U32(K_TASARIM))[0]]]
print(f'  {time.time()-tB:.0f} sn · inişte ölen {old} · bitiş {len(kB)} · '
      f'HIT {len(hitB)}')
for h in hitB[:20]:
    print(f'    ★ 0x{h[0]:x}: 0x{ORIG_BYTE[h[0]]:02x}→0x{h[1]:02x} '
          f'(ilk-etki adım {h[2]+1})')


def skalar_tam(yama):
    ebx = m.RESET_EBX
    for a in borular:
        _, yeni, _, _, _ = a.replay(ebx, yama=yama)
        ebx = yeni
    return ebx


dogA = []
for (p, v, i0) in hitA:
    dogA.append(skalar_tam({p: v}) == K_TASARIM)
print(f'\nhit skalar doğrulama (A): {sum(dogA)}/{len(dogA)}')
dogB = []
for (p, v, i0) in hitB:
    dogB.append(skalar_tam({p: v}) == K_TASARIM)
print(f'hit skalar doğrulama (B): {sum(dogB)}/{len(dogB)}')

json.dump({
    'uzay_bayt': len(UZAY), 'aday': M,
    'k_tasarim': hex(K_TASARIM), 'dk_hedef': hex(DK_HEDEF),
    'tarama_A_budasiz': {
        'hit': [{'p': hex(p), 'orig': ORIG_BYTE[p], 'yeni': v,
                 'ilk_etki_adim': i0 + 1} for (p, v, i0) in hitA],
        'skalar_dogrulandi': f'{sum(dogA)}/{len(dogA)}'},
    'tarama_B_inis_budali': {
        'hit': [{'p': hex(p), 'orig': ORIG_BYTE[p], 'yeni': v,
                 'ilk_etki_adim': i0 + 1} for (p, v, i0) in hitB],
        'inis_olen': old, 'bitis': len(kB),
        'skalar_dogrulandi': f'{sum(dogB)}/{len(dogB)}'},
    'kontroller': {'yamasiz_k': hex(k0), 's1_k': hex(k_s1), 's2_k': hex(k_s2)},
    'inis_adim_sayisi': len(INIS),
    'sure_sn': round(time.time() - t0, 1),
}, open(f'{W}/v417_2a_sing_tekbayt.json', 'w'), indent=1, ensure_ascii=False)
print('→ v417_2a_sing_tekbayt.json')
