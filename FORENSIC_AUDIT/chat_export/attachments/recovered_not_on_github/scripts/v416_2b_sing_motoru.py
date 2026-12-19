#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-2b: SING YÜRÜYÜŞ BORU MOTORU — v415_1a motorunun SING transferi.

Kaynak iz: v414s3_tamiz.txt (SING tam iz) · adımlar: v416_2a (820 adım,
reset #141,198,249 EBX←0x1070e1ff → hüküm k=0x8128c1fc @#141,307,683).
Motor (v415-1a v2): keylog insn = YAZICI · bts/btr/btc/rcl/rcr/shld/shrd/
bsf/xadd modeli · PF-koşulları izden · modellenemeyen GPR-yazarları
İZ-GEÇİŞİ · stale-sensitive taşınım.

Çıktı: v416_2b_sing_boru_programlari.json + v416_2b_sing_dogrulama.json
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import (X86_OP_REG, X86_OP_IMM, X86_OP_MEM)
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
IMG = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', IMG, 0x3c)[0]
nsec = struct.unpack_from('<H', IMG, pe + 6)[0]
opt = struct.unpack_from('<H', IMG, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', IMG, o + 8)
    BOL.append((va, vsz, rsz, rp))
IMG_LO, IMG_HI = BASE, 0x10bf8200


def va2off(va):
    img = va - BASE
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
ONB = {}


def talimat(eip):
    if eip not in ONB:
        off = va2off(eip)
        if off is None:
            ONB[eip] = None
        else:
            try:
                ONB[eip] = next(md.disasm(IMG[off:off + 16], eip))
            except StopIteration:
                ONB[eip] = None
    return ONB[eip]


REG32 = ['eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi']
REG32_SET = set(REG32)
LANE = {
    'al': ('eax', 0, 8), 'ah': ('eax', 8, 8), 'ax': ('eax', 0, 16),
    'cl': ('ecx', 0, 8), 'ch': ('ecx', 8, 8), 'cx': ('ecx', 0, 16),
    'dl': ('edx', 0, 8), 'dh': ('edx', 8, 8), 'dx': ('edx', 0, 16),
    'bl': ('ebx', 0, 8), 'bh': ('ebx', 8, 8), 'bx': ('ebx', 0, 16),
    'spl': ('esp', 0, 8), 'sp': ('esp', 0, 16),
    'bpl': ('ebp', 0, 8), 'bp': ('ebp', 0, 16),
    'sil': ('esi', 0, 8), 'si': ('esi', 0, 16),
    'dil': ('edi', 0, 8), 'di': ('edi', 0, 16),
}
TAMIZ = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5,
         'edi': 6, 'esp': 7, 'ebp': 8}
M32 = 0xFFFFFFFF
M16 = 0xFFFF
M8 = 0xFF


def iz_reg(n, ad):
    return iz[n][TAMIZ[ad]]


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x


def bswap32(x):
    return ((x & 0xff) << 24) | ((x & 0xff00) << 8) | \
           ((x >> 8) & 0xff00) | ((x >> 24) & 0xff)


def bayrak_binop(a, b, s, tur):
    zf = 1 if s == 0 else 0
    sf = (s >> 31) & 1
    if tur == 'add':
        cf = 1 if s < a else 0
        of = 1 if ((~(a ^ b)) & (a ^ s) & 0x80000000) else 0
    else:
        cf = 1 if a < b else 0
        of = 1 if ((a ^ b) & (a ^ s) & 0x80000000) else 0
    return (cf, zf, sf, of)


def bayrak_logic(s):
    return (0, 1 if s == 0 else 0, (s >> 31) & 1, 0)


CC = {
    'o': lambda c, z, s, o: bool(o), 'no': lambda c, z, s, o: not o,
    'b': lambda c, z, s, o: bool(c), 'nae': lambda c, z, s, o: bool(c),
    'ae': lambda c, z, s, o: not c, 'nb': lambda c, z, s, o: not c,
    'c': lambda c, z, s, o: bool(c), 'nc': lambda c, z, s, o: not c,
    'e': lambda c, z, s, o: bool(z), 'z': lambda c, z, s, o: bool(z),
    'ne': lambda c, z, s, o: not z, 'nz': lambda c, z, s, o: not z,
    'be': lambda c, z, s, o: bool(c or z), 'na': lambda c, z, s, o: bool(c or z),
    'a': lambda c, z, s, o: not (c or z), 'nbe': lambda c, z, s, o: not (c or z),
    's': lambda c, z, s, o: bool(s), 'ns': lambda c, z, s, o: not s,
    'l': lambda c, z, s, o: s != o, 'nge': lambda c, z, s, o: s != o,
    'ge': lambda c, z, s, o: s == o, 'nl': lambda c, z, s, o: s == o,
    'le': lambda c, z, s, o: bool(z or (s != o)), 'ng': lambda c, z, s, o: bool(z or (s != o)),
    'g': lambda c, z, s, o: (not z) and (s == o), 'nle': lambda c, z, s, o: (not z) and (s == o),
}
PF_KOŞUL = {'p', 'pe', 'np', 'po'}

# ---------- iz ----------
LO, HI = 141198200, 141307695
iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < LO:
                continue
            if n >= HI:
                break
            iz[n] = [int(x, 16) for x in p[1:10]]

adimlar = json.load(open(f'{W}/v416_2a_sing_yuruyus.json'))
kl = json.load(open(f'{W}/v414s3_keylog.json'))
i0 = next(i for i, r in enumerate(kl)
          if r[0] == 141198249 and r[2] == 0x1070e1ff)
i1 = next(i for i, r in enumerate(kl) if r[2] == 0x8128c1fc)
walk_kl = kl[i0:i1 + 1]

oku_halka = {}
for r in json.load(open(f'{W}/v414s3_olay_okuma.json')):
    oku_halka.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))


class Adim:
    def __init__(self, kayit):
        self.insn = kayit['insn']              # YAZICI talimat numarası (keylog)
        self.yazar_eip = iz[self.insn][0]
        t = talimat(self.yazar_eip)
        self.yazar_mn, self.yazar_op = t.mnemonic, t.op_str
        self.fetch_insn = kayit['fetch_insn']
        self.fetch_ea = int(kayit['fetch_ea'], 16) if kayit['fetch_ea'] else None
        self.fetch = None
        if self.fetch_insn is not None and self.fetch_insn in iz \
                and self.fetch_insn <= self.insn:
            ft = talimat(iz[self.fetch_insn][0])
            if ft is not None and ft.mnemonic.startswith('mov'):
                hedef = ft.op_str.split(',')[0].strip()
                boyut = 4
                for opnd in ft.operands:
                    if opnd.type == X86_OP_MEM:
                        boyut = opnd.size
                        break
                self.fetch = {'insn': self.fetch_insn, 'ea': self.fetch_ea,
                              'boyut': boyut, 'hedef': hedef, 'mn': ft.mnemonic}
        bas = self.fetch_insn if self.fetch is not None else self.insn - 40
        self.pencere = [n for n in range(bas, self.insn + 1) if n in iz]
        kn = self.pencere[0]
        self.donmus = {ad: iz[kn][TAMIZ[ad]] for ad in REG32}
        self.emul = []
        for n in self.pencere:
            t = talimat(iz[n][0])
            if t is None:
                raise RuntimeError(f'#{n} çözülemedi')
            if self.fetch is not None and n == self.fetch['insn']:
                self.emul.append((n, t, 'FETCH'))
            elif self._gpr_yaziyor(t):
                self.emul.append((n, t, 'OP'))
        self.gecis = {}     # insn → ('tam', iz_değeri) iz-geçişi (modellenmeyen)
        self.stale_okunan = set()

    def _gpr_yaziyor(self, t):
        if t.mnemonic in ('jmp', 'call', 'ret', 'nop', 'wait', 'clc', 'stc',
                          'cmc', 'cmp', 'test', 'bt', 'push', 'pop', 'leave',
                          'int3', 'hlt', 'rdtsc', 'cpuid', 'lfence',
                          'prefetch', 'ud2'):
            return False
        try:
            for opnd in t.operands:
                if opnd.type == X86_OP_REG:
                    ad = t.reg_name(opnd.reg)
                    if ad in REG32_SET or ad in LANE:
                        return True
        except Exception:
            pass
        return False

    # ---- operandlar ----
    def _regdeger(self, R, ad):
        if ad in REG32_SET:
            return R[ad]
        tam, sh, bit = LANE[ad]
        return (R[tam] >> sh) & ((1 << bit) - 1)

    def _oku_src(self, t, opnd, R, yama, n):
        if opnd.type == X86_OP_REG:
            ad = t.reg_name(opnd.reg)
            return self._regdeger(R, ad), (32 if ad in REG32_SET else LANE[ad][2])
        if opnd.type == X86_OP_IMM:
            return opnd.imm & M32, opnd.size * 8
        m = opnd.mem
        ea = self._ea(t, m, R)
        return self._mem_oku(ea, opnd.size or 4, yama, n), (opnd.size or 4) * 8

    def _ea(self, t, m, R):
        ea = 0
        if m.base != 0:
            ea += self._regdeger(R, t.reg_name(m.base))
        if m.index != 0:
            ea += self._regdeger(R, t.reg_name(m.index)) * m.scale
        return (ea + m.disp) & M32

    def _mem_oku(self, ea, boyut, yama, n):
        if IMG_LO <= ea < IMG_HI:
            off = va2off(ea)
            ham = bytearray(IMG[off:off + boyut])
            if yama:
                for pos, val in yama.items():
                    d = pos - ea
                    if 0 <= d < boyut:
                        ham[d] = val
            return int.from_bytes(bytes(ham), 'little')
        for (a, v) in oku_halka.get(n, []):
            if a == ea:
                return v & ((1 << (boyut * 8)) - 1)
        raise RuntimeError(f'#{n} mem 0x{ea:08x} halkada yok')

    def _yaz(self, R, ad, deger):
        if ad in REG32_SET:
            R[ad] = deger & M32
        else:
            tam, sh, bit = LANE[ad]
            maske = ((1 << bit) - 1) << sh
            R[tam] = (R[tam] & ~maske & M32) | ((deger << sh) & maske)

    def _izden_sonraki(self, n):
        return iz.get(n + 1)

    def _kosul(self, cc, bayrak, n, t, R):
        if cc not in PF_KOŞUL and bayrak is not None:
            return CC[cc](*bayrak)
        once, sonra = iz[n], self._izden_sonraki(n)
        if sonra is None:
            raise RuntimeError(f'#{n} koşul çıkarılamadı')
        if t.mnemonic.startswith('cmov'):
            hedef = t.reg_name(t.operands[0].reg)
            tam = hedef if hedef in REG32_SET else LANE[hedef][0]
            return once[TAMIZ[tam]] != sonra[TAMIZ[tam]]
        if t.mnemonic.startswith('set'):
            hedef = t.reg_name(t.operands[0].reg)
            tam = LANE[hedef][0]
            sh = LANE[hedef][1]
            return bool((sonra[TAMIZ[tam]] >> sh) & 1)
        raise RuntimeError('koşul?')

    def _iz_gecisi(self, n, t, R, onceki):
        """Modellenemeyen talimat: yazdığı yazmaçları izden al."""
        sonra = self._izden_sonraki(n)
        if sonra is None:
            raise RuntimeError(f'#{n} iz-geçişi imkânsız')
        yazilan = []
        for opnd in t.operands:
            if opnd.type == X86_OP_REG:
                ad = t.reg_name(opnd.reg)
                if ad in REG32_SET:
                    yazilan.append((ad, onceki[ad], sonra[TAMIZ[ad]]))
                elif ad in LANE:
                    tam, sh, bit = LANE[ad]
                    eski = (onceki[tam] >> sh) & ((1 << bit) - 1)
                    yeni = (sonra[TAMIZ[tam]] >> sh) & ((1 << bit) - 1)
                    if eski != yeni:
                        yazilan.append((ad, eski, yeni))
        for ad, eski, yeni in yazilan:
            if yeni != eski:
                self._yaz(R, ad, yeni)
                self.gecis[n] = (ad, yeni)

    # ---- replay ----
    def replay(self, ebx_giris, yama=None, iz_dogrula=False, hassas=None):
        """hassas: önceki adımlardan taşan duyarlı yazmaç kümesi (stale)."""
        R = dict(self.donmus)
        R['ebx'] = ebx_giris & M32
        bayrak = None
        hatalar = []
        stale_okuma = []
        for (n, t, tur) in self.emul:
            onceki = {ad: R[ad] for ad in REG32}
            mn, ops = t.mnemonic, t.operands
            try:
                if tur == 'FETCH':
                    ea, boyut = self.fetch['ea'], self.fetch['boyut']
                    deger = self._mem_oku(eea := ea, boyut, yama, n)
                    if mn == 'movzx':
                        self._yaz(R, self.fetch['hedef'], deger)
                    elif mn == 'movsx':
                        bit = boyut * 8
                        v = deger - (1 << bit) if deger >> (bit - 1) else deger
                        self._yaz(R, self.fetch['hedef'], v & M32)
                    else:
                        self._yaz(R, self.fetch['hedef'], deger)
                elif mn == 'mov':
                    d, _ = self._oku_src(t, ops[1], R, yama, n)
                    self._yaz(R, t.reg_name(ops[0].reg), d)
                elif mn in ('movzx', 'movsx'):
                    d, b = self._oku_src(t, ops[1], R, yama, n)
                    if mn == 'movzx':
                        v = d
                    else:
                        v = d - (1 << b) if d >> (b - 1) else d
                    self._yaz(R, t.reg_name(ops[0].reg), v & M32)
                elif mn == 'lea':
                    ea = self._ea(t, ops[1].mem, R)
                    self._yaz(R, t.reg_name(ops[0].reg), ea)
                elif mn in ('xor', 'or', 'and', 'add', 'sub', 'adc', 'sbb'):
                    a, ba = self._oku_src(t, ops[0], R, yama, n)
                    b, bb = self._oku_src(t, ops[1], R, yama, n)
                    cf = bayrak[0] if bayrak is not None else None
                    if mn == 'xor':
                        s = a ^ b
                    elif mn == 'or':
                        s = a | b
                    elif mn == 'and':
                        s = a & b
                    elif mn == 'add':
                        s = (a + b) & M32
                    elif mn == 'sub':
                        s = (a - b) & M32
                    elif mn == 'adc':
                        if cf is None:
                            raise RuntimeError(f'#{n} adc CF yok')
                        s = (a + b + cf) & M32
                    else:
                        if cf is None:
                            raise RuntimeError(f'#{n} sbb CF yok')
                        s = (a - b - cf) & M32
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                    if mn in ('add', 'adc'):
                        bayrak = bayrak_binop(a, b, s, 'add')
                    elif mn in ('sub', 'sbb'):
                        bayrak = bayrak_binop(a, b, s, 'sub')
                    else:
                        bayrak = bayrak_logic(s)
                elif mn == 'not':
                    a, _ = self._oku_src(t, ops[0], R, yama, n)
                    self._yaz(R, t.reg_name(ops[0].reg), (~a) & M32)
                elif mn == 'neg':
                    a, _ = self._oku_src(t, ops[0], R, yama, n)
                    s = (-a) & M32
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                    bayrak = bayrak_binop(0, a, s, 'sub')
                elif mn in ('inc', 'dec'):
                    a, _ = self._oku_src(t, ops[0], R, yama, n)
                    s = (a + (1 if mn == 'inc' else -1)) & M32
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                elif mn in ('rol', 'ror', 'shl', 'sal', 'shr', 'sar',
                            'rcl', 'rcr'):
                    a, ba = self._oku_src(t, ops[0], R, yama, n)
                    # v415: kaydırma/rotasyon CF'i = son dışarı çıkan bit
                    if ops[1].type == X86_OP_IMM:
                        k = ops[1].imm
                    else:
                        k = self._regdeger(R, t.reg_name(ops[1].reg))
                    genis = 32 if ba == 32 else ba
                    msk = (1 << genis) - 1
                    kk = k & 31
                    kk0 = k & 31
                    cf_yeni = None
                    if mn == 'rol':
                        kk %= genis
                        if kk:
                            cf_yeni = (a >> (genis - kk)) & 1
                        s = ((a << kk) | (a >> (genis - kk))) & msk if kk else a
                    elif mn == 'ror':
                        kk %= genis
                        if kk:
                            cf_yeni = a & 1 if kk == 1 else (a >> (kk - 1)) & 1
                        s = ((a >> kk) | (a << (genis - kk))) & msk if kk else a
                    elif mn in ('shl', 'sal'):
                        if kk0:
                            cf_yeni = (a >> (genis - kk0)) & 1 if kk0 <= genis else 0
                        s = (a << kk0) & msk
                    elif mn == 'shr':
                        if kk0:
                            cf_yeni = (a >> (kk0 - 1)) & 1 if kk0 <= genis else 0
                        s = (a >> kk0) if kk0 < genis else 0
                    elif mn == 'sar':
                        isar = a - (1 << genis) if a >> (genis - 1) else a
                        s = (isar >> (k & 31)) & msk if (k & 31) < genis \
                            else (msk if isar < 0 else 0)
                    elif mn == 'rcl':
                        if bayrak is None:
                            raise RuntimeError(f'#{n} rcl CF yok')
                        kk = (k % (genis + 1))
                        g = (a << kk) | (bayrak[0] << (kk - 1) if kk else 0) \
                            | (a >> (genis + 1 - kk) if kk <= genis else 0)
                        s = g & msk
                    else:  # rcr
                        if bayrak is None:
                            raise RuntimeError(f'#{n} rcr CF yok')
                        kk = (k % (genis + 1))
                        g = (a >> kk) | (bayrak[0] << (kk - 1) if kk else 0) \
                            | ((a << (genis + 1 - kk)) if kk <= genis else 0)
                        s = g & msk
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                    if cf_yeni is None and mn in ('rcl', 'rcr'):
                        cf_yeni = 0
                    bayrak = (cf_yeni if cf_yeni is not None else 0,
                              1 if s == 0 else 0, (s >> (genis - 1)) & 1, 0)
                elif mn == 'bswap':
                    a, ba = self._oku_src(t, ops[0], R, yama, n)
                    if ba != 32:
                        pass  # bswap r16/r8: unicorn davranışı = no-op (iz teyitli)
                    else:
                        self._yaz(R, t.reg_name(ops[0].reg),
                                  ((a & 0xff) << 24) | ((a & 0xff00) << 8) |
                                  ((a >> 8) & 0xff00) | ((a >> 24) & 0xff))
                elif mn in ('bts', 'btr', 'btc', 'bt'):
                    a, ba = self._oku_src(t, ops[0], R, yama, n)
                    b, _ = self._oku_src(t, ops[1], R, yama, n)
                    genis = 32 if ba == 32 else ba
                    bt_ = (b % genis)
                    eski_bit = (a >> bt_) & 1
                    if mn == 'bts':
                        s = a | (1 << bt_)
                    elif mn == 'btr':
                        s = a & ~(1 << bt_)
                    elif mn == 'btc':
                        s = a ^ (1 << bt_)
                    else:
                        s = a
                    if ops[0].type == X86_OP_REG and mn != 'bt':
                        self._yaz(R, t.reg_name(ops[0].reg), s)
                    bayrak = (eski_bit, 1 if s == 0 else 0,
                              (s >> 31) & 1 if genis == 32 else bayrak[2] if bayrak else 0, 0)
                elif mn in ('shld', 'shrd'):
                    a, ba = self._oku_src(t, ops[0], R, yama, n)
                    b, _ = self._oku_src(t, ops[1], R, yama, n)
                    if ops[2].type == X86_OP_IMM:
                        k = ops[2].imm & 31
                    else:
                        k = self._regdeger(R, t.reg_name(ops[2].reg)) & 31
                    genis = 32 if ba == 32 else ba
                    msk = (1 << genis) - 1
                    if k > genis:
                        raise RuntimeError(f'#{n} shld/shrd k>genis (tanımsız)')
                    if mn == 'shld':
                        s = ((a << k) | (b >> (genis - k))) & msk if k else a
                    else:
                        s = ((a >> k) | (b << (genis - k))) & msk if k else a
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                    bayrak = (0, 1 if s == 0 else 0, (s >> (genis - 1)) & 1, 0)
                elif mn in ('bsf', 'bsr'):
                    a, _ = self._oku_src(t, ops[1], R, yama, n)
                    if a == 0:
                        raise RuntimeError(f'#{n} bsf src=0 (tanımsız)')
                    s = (a & -a).bit_length() - 1 if mn == 'bsf' \
                        else a.bit_length() - 1
                    self._yaz(R, t.reg_name(ops[0].reg), s)
                elif mn == 'xadd':
                    a, _ = self._oku_src(t, ops[0], R, yama, n)
                    b, _ = self._oku_src(t, ops[1], R, yama, n)
                    self._yaz(R, t.reg_name(ops[1].reg), (a + b) & M32)
                    self._yaz(R, t.reg_name(ops[0].reg), a)
                    bayrak = bayrak_binop(a, b, (a + b) & M32, 'add')
                elif mn == 'imul':
                    if len(ops) == 2:
                        a, _ = self._oku_src(t, ops[1], R, yama, n)
                        h = t.reg_name(ops[0].reg)
                        s = (self._regdeger(R, h) * a) & M32
                        self._yaz(R, h, s)
                    else:
                        a, _ = self._oku_src(t, ops[0], R, yama, n)
                        b, _ = self._oku_src(t, ops[1], R, yama, n)
                        self._yaz(R, 'eax', (a * b) & M32)
                elif mn == 'xchg':
                    a, _ = self._oku_src(t, ops[0], R, yama, n)
                    b, _ = self._oku_src(t, ops[1], R, yama, n)
                    self._yaz(R, t.reg_name(ops[0].reg), b)
                    self._yaz(R, t.reg_name(ops[1].reg), a)
                elif mn.startswith('cmov'):
                    kosul = self._kosul(mn[4:], bayrak, n, t, R)
                    if kosul:
                        d, _ = self._oku_src(t, ops[1], R, yama, n)
                        self._yaz(R, t.reg_name(ops[0].reg), d)
                elif mn.startswith('set'):
                    kosul = self._kosul(mn[3:], bayrak, n, t, R)
                    self._yaz(R, t.reg_name(ops[0].reg), 1 if kosul else 0)
                else:
                    raise RuntimeError(f'modelsiz: {mn} {t.op_str} @0x{t.address:08x}')
            except RuntimeError:
                # iz-geçişi: yazılanları izden al
                self._iz_gecisi(n, t, R, onceki)
            # stale okuma tespiti
            if hassas:
                for opnd in t.operands:
                    if opnd.type == X86_OP_REG:
                        ad = t.reg_name(opnd.reg)
                        tam = ad if ad in REG32_SET else LANE[ad][0]
                        if tam in hassas and tam != 'ebx':
                            stale_okuma.append((n, tam))
            if iz_dogrula:
                sonra = self._izden_sonraki(n)
                if sonra is not None:
                    for ad in REG32:
                        if onceki[ad] != R[ad] and R[ad] != sonra[TAMIZ[ad]]:
                            hatalar.append(
                                f'#{n} @0x{iz[n][0]:08x} {mn} {t.op_str}: '
                                f'{ad} model=0x{R[ad]:08x} iz=0x{sonra[TAMIZ[ad]]:08x}')
        delta = (R['ebx'] ^ (ebx_giris & M32)) & M32
        return delta, R['ebx'], hatalar, stale_okuma, R


RESET_EBX = 0x1070e1ff
K_BEKLENEN = 0x8128c1fc


def borulari_kur():
    return [Adim(k) for k in adimlar[1:]]


def ana():
    borular = borulari_kur()
    print(f'boru: {len(borular)} adım')

    ebx = RESET_EBX
    deltalar = []
    hatalar_toplam = 0
    temiz_adim = 0
    adim_hatali = []
    stale_adim = 0
    hassas_kume = set()   # adımlar arası taşan duyarlı yazmaçlar
    kritik_stale = []
    for k, a in enumerate(borular):
        delta, yeni, hatalar, stale, R_son = a.replay(
            ebx, iz_dogrula=True, hassas=hassas_kume)
        deltalar.append(delta)
        ebx = yeni
        if hatalar:
            adim_hatali.append((k, hatalar[:2]))
            hatalar_toplam += len(hatalar)
        else:
            temiz_adim += 1
        if stale:
            stale_adim += 1
        # duyarlılık: bu pencerede yazılan yazmaçlar → sonraki adıma taşınabilir
        yazilanlar = set()
        for (n, t, tur) in a.emul:
            for opnd in t.operands:
                if opnd.type == X86_OP_REG:
                    ad = t.reg_name(opnd.reg)
                    tam = ad if ad in REG32_SET else LANE[ad][0]
                    yazilanlar.add(tam)
        hassas_kume |= (yazilanlar - {'ebx', 'esp', 'ebp'})

    print(f'\nİZ-DOĞRULAMA: {temiz_adim}/{len(borular)} adım SIFIR hatayla')
    print(f'toplam yazmaç uyumsuzluğu: {hatalar_toplam}')
    for k, hs in adim_hatali[:6]:
        print(f'  adım {k}: {hs}')

    kl_deltalar = []
    onceki = RESET_EBX
    for r in walk_kl[1:]:
        kl_deltalar.append((r[2] ^ onceki) & M32)
        onceki = r[2]
    es = sum(1 for m, k2 in zip(deltalar, kl_deltalar) if m == k2)
    print(f'\nDELTA keylog: {es}/{len(deltalar)}')
    k_final = RESET_EBX
    for d in deltalar:
        k_final ^= d
    print(f'k_hesap = 0x{k_final:08x} (beklenen 0x{K_BEKLENEN:08x}) '
          f'{"BİREBİR" if k_final == K_BEKLENEN else "UYUŞMAZLIK"}')

    # iz-geçişi ve stale envanteri
    gecis_say = sum(len(a.gecis) for a in borular)
    print(f'\niz-geçişi (modellenmeyen) talimat: {gecis_say}')
    gecis_mn = Counter()
    for a in borular:
        for (n, t, tur) in a.emul:
            if n in a.gecis:
                gecis_mn[t.mnemonic] += 1
    print('iz-geçişi ailesi:', dict(gecis_mn))
    print(f'stale-duyarlı okuma yapan adım: {stale_adim}')

    # delta hesap: iz-geçişi olan adımların delta tutarlılığı (keylog'a göre)
    gecisli_adim = [k for k, a in enumerate(borular) if a.gecis]
    print(f'iz-geçişli adım sayısı: {len(gecisli_adim)}')
    gecisli_delta_es = sum(1 for k in gecisli_adim if deltalar[k] == kl_deltalar[k])
    print(f'iz-geçişli adımlarda delta keylog eşleşmesi: {gecisli_delta_es}/{len(gecisli_adim)}')

    # ---- kaydet ----
    cikti = []
    for k, a in enumerate(borular):
        cikti.append({
            'idx': k, 'insn': a.insn,
            'fetch': ({'insn': a.fetch['insn'], 'ea': hex(a.fetch['ea']),
                       'boyut': a.fetch['boyut'], 'hedef': a.fetch['hedef'],
                       'mn': a.fetch['mn']} if a.fetch else None),
            'yazar': {'insn': a.insn, 'eip': hex(a.yazar_eip),
                      'mn': a.yazar_mn, 'op': a.yazar_op},
            'donmus': {ad: hex(v) for ad, v in a.donmus.items()},
            'emul': [{'insn': n, 'eip': hex(t.address), 'mn': t.mnemonic,
                      'op': t.op_str, 'tur': tur,
                      'gecis': (a.gecis[n] if n in a.gecis else None)}
                     for (n, t, tur) in a.emul],
            'delta': hex(deltalar[k]),
        })
    json.dump(cikti, open(f'{W}/v416_2b_sing_boru_programlari.json', 'w'), indent=1)

    dogrulama = {
        'adim': len(borular),
        'temiz_adim': temiz_adim,
        'toplam_uyumsuzluk': hatalar_toplam,
        'delta_keylog_eslesme': es,
        'k_hesap': hex(k_final),
        'k_beklenen': hex(K_BEKLENEN),
        'birebir': k_final == K_BEKLENEN and es == len(borular),
        'iz_gecisi_talimat': gecis_say,
        'iz_gecisi_aile': dict(gecis_mn),
        'stale_adim': stale_adim,
    }
    json.dump(dogrulama, open(f'{W}/v416_2b_sing_dogrulama.json', 'w'), indent=1)
    print(f'\n→ v416_2b_sing_boru_programlari.json · v416_2b_sing_dogrulama.json')


if __name__ == '__main__':
    ana()
