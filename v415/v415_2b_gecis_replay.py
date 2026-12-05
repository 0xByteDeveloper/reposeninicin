#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-2b: GEÇİŞ YÜRÜYÜŞÜ TAM REPLAY (kayıt-kayıt devirt + iz-doğrulama).
Kaynak: v415t1_tamiz.txt (mikro koşu, 1M talimat tam iz) + son_okuma halkası.
Yöntem: pencere içi her talimatı mini-CPU ile emüle et (bellek okumaları
halkadan (insn,EA) ile servis); her yazmaç yazımını izle doğrula.
Yapı çıkarımı: 135 okuma → kayıt boruları → delta → anahtar(EBX)+VIP(ESI).
Çıktı: v415_2b_kayit_katalogu.json + v415_2b_replay_sonuc.json
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
from collections import Counter

W = '/home/z/my-project/work/v393'
IMG = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
BASE = 0x10000000
pe = struct.unpack_from('<I', IMG, 0x3c)[0]
nsec = struct.unpack_from('<H', IMG, pe + 6)[0]
opt = struct.unpack_from('<H', IMG, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', IMG, o + 8)
    BOL.append((va, vsz, rsz, rp))
IMG_LO, IMG_HI = BASE, BASE + 0xc03000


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
        ONB[eip] = next(md.disasm(IMG[off:off + 16], eip), None) if off else None
    return ONB[eip]


REG32 = ['eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi']
REG32_SET = set(REG32)
LANE = {
    'al': ('eax', 0, 8), 'ah': ('eax', 8, 8), 'ax': ('eax', 0, 16),
    'cl': ('ecx', 0, 8), 'ch': ('ecx', 8, 8), 'cx': ('ecx', 0, 16),
    'dl': ('edx', 0, 8), 'dh': ('edx', 8, 8), 'dx': ('edx', 0, 16),
    'bl': ('ebx', 0, 8), 'bh': ('ebx', 8, 8), 'bx': ('ebx', 0, 16),
    'sp': ('esp', 0, 16), 'bp': ('ebp', 0, 16),
    'si': ('esi', 0, 16), 'di': ('edi', 0, 16),
}
TAMIZ = {'eax': 1, 'ebx': 2, 'ecx': 3, 'edx': 4, 'esi': 5,
         'edi': 6, 'esp': 7, 'ebp': 8}   # p[1:10] = eip,eax,ebx,ecx,edx,esi,edi,ESP,EBP
M32 = 0xFFFFFFFF
T_LO, T_HI = 0x10741180, 0x10741310


def iz_yukle(lo, hi):
    iz = {}
    with open(f'{W}/v415t1_tamiz.txt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n > hi:
                break
            iz[n] = [int(x, 16) for x in p[1:10]]
    return iz


# okuma halkası: (insn, addr) → değer (koşu-sonu dökümü — 1M koşu tamamını kapsar)
halka = {}
for r in json.load(open(f'{W}/v415t1_son_okuma.json')):
    halka[(r[0], int(r[1], 16))] = int(r[2], 16)
print(f'okuma halkası: {len(halka):,}')


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x


class MiniCPU:
    """İz-doğrulamalı tek-pencere replayci."""

    def __init__(self, iz, lo, hi):
        self.iz = iz
        self.lo, self.hi = lo, hi
        self.R = {ad: iz[lo][TAMIZ[ad]] for ad in REG32}
        self.hata = []
        self.iz_gecisi = 0

    def regdeger(self, ad):
        if ad in REG32_SET:
            return self.R[ad]
        tam, sh, bit = LANE[ad]
        return (self.R[tam] >> sh) & ((1 << bit) - 1)

    def yaz(self, ad, deger):
        if ad in REG32_SET:
            self.R[ad] = deger & M32
        else:
            tam, sh, bit = LANE[ad]
            maske = ((1 << bit) - 1) << sh
            self.R[tam] = (self.R[tam] & ~maske & M32) | ((deger << sh) & maske)

    def ea(self, t, m):
        ea = 0
        if m.base != 0:
            ea += self.regdeger(t.reg_name(m.base))
        if m.index != 0:
            ea += self.regdeger(t.reg_name(m.index)) * m.scale
        return (ea + m.disp) & M32

    def oku_operand(self, t, opnd, n):
        if opnd.type == X86_OP_REG:
            return self.regdeger(t.reg_name(opnd.reg))
        if opnd.type == X86_OP_IMM:
            return opnd.imm & M32
        ea = self.ea(t, opnd.mem)
        boyut = opnd.size or 4
        if IMG_LO <= ea < IMG_HI:
            off = va2off(ea)
            return int.from_bytes(IMG[off:off + boyut], 'little')
        anahtar = (n, ea)
        if anahtar in halka:
            return halka[anahtar] & ((1 << (boyut * 8)) - 1)
        raise RuntimeError(f'#{n} okuma 0x{ea:08x} halkada yok')

    def calistir(self):
        """Pencereyi oynat; her talimat sonrası yazmaçları izle doğrula."""
        for n in range(self.lo, self.hi + 1):
            if n not in self.iz:
                continue
            onceki = dict(self.R)
            t = talimat(self.iz[n][0])
            if t is None:
                self.hata.append(f'#{n} @0x{self.iz[n][0]:08x} çözülemedi')
                continue
            mn, ops = t.mnemonic, t.operands
            try:
                self.uygula(n, t, mn, ops)
            except RuntimeError as e:
                # iz-geçişi: yazılanları izden al
                self.iz_gecisi += 1
                sonraki = self.iz.get(n + 1)
                if sonraki:
                    for ad in REG32:
                        self.R[ad] = sonraki[TAMIZ[ad]]
            sonraki = self.iz.get(n + 1)
            if sonraki:
                for ad in REG32:
                    if onceki[ad] != self.R[ad] and self.R[ad] != sonraki[TAMIZ[ad]]:
                        self.hata.append(
                            f'#{n} @0x{self.iz[n][0]:08x} {mn} {t.op_str}: '
                            f'{ad} model=0x{self.R[ad]:08x} iz=0x{sonraki[TAMIZ[ad]]:08x}')
        return self.hata

    def uygula(self, n, t, mn, ops):
        if mn in ('jmp', 'call', 'ret', 'nop', 'clc', 'stc', 'cmc', 'cmp',
                  'test', 'bt', 'push', 'pop', 'leave', 'int3', 'wait',
                  'lfence', 'prefetch', 'ud2'):
            return
        # bellek-hedefli talimatlar: yazmaç yazmaz → atla (okumalar halkadan)
        if ops and ops[0].type == X86_OP_MEM:
            return
        if mn == 'mov':
            d = self.oku_operand(t, ops[1], n)
            self.yaz(t.reg_name(ops[0].reg), d)
        elif mn in ('movzx', 'movsx'):
            d = self.oku_operand(t, ops[1], n)
            if mn == 'movsx':
                bit = (ops[1].size or 1) * 8 if ops[1].type != X86_OP_REG else \
                    (32 if t.reg_name(ops[1].reg) in REG32_SET else LANE[t.reg_name(ops[1].reg)][2])
                d = d - (1 << bit) if d >> (bit - 1) else d
            self.yaz(t.reg_name(ops[0].reg), d & M32)
        elif mn == 'lea':
            self.yaz(t.reg_name(ops[0].reg), self.ea(t, ops[1].mem))
        elif mn in ('xor', 'or', 'and', 'add', 'sub', 'adc', 'sbb'):
            a = self.oku_operand(t, ops[0], n)
            b = self.oku_operand(t, ops[1], n)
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
            else:
                raise RuntimeError(f'#{n} adc/sbb bayraksız')
            self.yaz(t.reg_name(ops[0].reg), s)
        elif mn == 'not':
            self.yaz(t.reg_name(ops[0].reg),
                     ~self.oku_operand(t, ops[0], n) & M32)
        elif mn == 'neg':
            self.yaz(t.reg_name(ops[0].reg),
                     (-self.oku_operand(t, ops[0], n)) & M32)
        elif mn in ('inc', 'dec'):
            a = self.oku_operand(t, ops[0], n)
            self.yaz(t.reg_name(ops[0].reg),
                     (a + (1 if mn == 'inc' else -1)) & M32)
        elif mn in ('rol', 'ror', 'shl', 'sal', 'shr', 'sar'):
            a = self.oku_operand(t, ops[0], n)
            ad = t.reg_name(ops[0].reg)
            genis = 32 if ad in REG32_SET else LANE[ad][2]
            msk = (1 << genis) - 1
            k = ops[1].imm & 31 if ops[1].type == X86_OP_IMM else \
                self.regdeger(t.reg_name(ops[1].reg)) & 31
            if mn == 'rol':
                k %= genis
                s = ((a << k) | (a >> (genis - k))) & msk if k else a
            elif mn == 'ror':
                k %= genis
                s = ((a >> k) | (a << (genis - k))) & msk if k else a
            elif mn in ('shl', 'sal'):
                s = (a << k) & msk
            elif mn == 'shr':
                s = (a >> k) if k < genis else 0
            else:
                isar = a - (1 << genis) if a >> (genis - 1) else a
                s = (isar >> k) & msk if k < genis else (msk if isar < 0 else 0)
            self.yaz(ad, s)
        elif mn == 'bswap':
            ad = t.reg_name(ops[0].reg)
            if ad in REG32_SET:
                a = self.regdeger(ad)
                self.yaz(ad, ((a & 0xff) << 24) | ((a & 0xff00) << 8) |
                         ((a >> 8) & 0xff00) | ((a >> 24) & 0xff))
            # r16/r8: unicorn no-op
        elif mn in ('bts', 'btr', 'btc'):
            a = self.oku_operand(t, ops[0], n)
            b = self.oku_operand(t, ops[1], n)
            ad = t.reg_name(ops[0].reg)
            genis = 32 if ad in REG32_SET else LANE[ad][2]
            bt_ = b % genis
            if mn == 'bts':
                s = a | (1 << bt_)
            elif mn == 'btr':
                s = a & ~(1 << bt_)
            else:
                s = a ^ (1 << bt_)
            self.yaz(ad, s)
        elif mn in ('shld', 'shrd'):
            a = self.oku_operand(t, ops[0], n)
            b = self.oku_operand(t, ops[1], n)
            ad = t.reg_name(ops[0].reg)
            genis = 32 if ad in REG32_SET else LANE[ad][2]
            msk = (1 << genis) - 1
            k = ops[2].imm & 31 if ops[2].type == X86_OP_IMM else \
                self.regdeger(t.reg_name(ops[2].reg)) & 31
            if k > genis:
                raise RuntimeError(f'#{n} shld/shrd tanımsız')
            if mn == 'shld':
                s = ((a << k) | (b >> (genis - k))) & msk if k else a
            else:
                s = ((a >> k) | (b << (genis - k))) & msk if k else a
            self.yaz(ad, s)
        elif mn in ('bsf', 'bsr'):
            a = self.oku_operand(t, ops[1], n)
            if a == 0:
                raise RuntimeError(f'#{n} bsf 0')
            s = (a & -a).bit_length() - 1 if mn == 'bsf' else a.bit_length() - 1
            self.yaz(t.reg_name(ops[0].reg), s)
        elif mn == 'xadd':
            a = self.oku_operand(t, ops[0], n)
            b = self.oku_operand(t, ops[1], n)
            self.yaz(t.reg_name(ops[1].reg), (a + b) & M32)
            self.yaz(t.reg_name(ops[0].reg), a)
        elif mn == 'xchg':
            a = self.oku_operand(t, ops[0], n)
            b = self.oku_operand(t, ops[1], n)
            self.yaz(t.reg_name(ops[0].reg), b)
            self.yaz(t.reg_name(ops[1].reg), a)
        elif mn == 'imul':
            if len(ops) == 2:
                a = self.oku_operand(t, ops[1], n)
                h = t.reg_name(ops[0].reg)
                self.yaz(h, (self.regdeger(h) * a) & M32)
            else:
                a = self.oku_operand(t, ops[0], n)
                b = self.oku_operand(t, ops[1], n)
                self.yaz('eax', (a * b) & M32)
        else:
            raise RuntimeError(f'#{n} modelsiz {mn} {t.op_str}')


def yuruyus_analiz(lo, hi, ad):
    """Bir yürüyüşü replay et + kayıt kataloğu çıkar."""
    iz = iz_yukle(lo, hi)
    cpu = MiniCPU(iz, lo, hi)
    hatalar = cpu.calistir()
    print(f'\n[{ad}] pencere #{lo:,}→#{hi:,}: {len(iz):,} talimat')
    print(f'  yazmaç doğrulama hatası: {len(hatalar)} · iz-geçişi: {cpu.iz_gecisi}')
    for h in hatalar[:5]:
        print('   ', h)
    print(f'  SON: EBX=0x{cpu.R["ebx"]:08x} ESI=0x{cpu.R["esi"]:08x} '
          f'EDI=0x{cpu.R["edi"]:08x} EBP=0x{cpu.R["ebp"]:08x}')
    return iz, cpu, hatalar


# ---- yürüyüş-1 (geçiş) ----
iz1, cpu1, h1 = yuruyus_analiz(67079, 70855, 'geçiş-yürüyüş-1')

# ---- kayıt kataloğu: fetch'ler + borular ----
kayitlar = []
aktif = None
for n in sorted(iz1):
    t = talimat(iz1[n][0])
    if not t or not t.mnemonic.startswith('mov'):
        continue
    if not t.op_str.split(',')[-1].strip().startswith(('dword ptr [', 'byte ptr [', '[')):
        continue
    # EA
    ea = None
    for opnd in t.operands:
        if opnd.type == X86_OP_MEM:
            m = opnd.mem
            if m.base:
                ea = cpu1.regdeger.__self__ if False else None
            break
    # EA'yi izden: fetch anında taban yazmacın değeri
    ea = None
    for opnd in t.operands:
        if opnd.type == X86_OP_MEM:
            m = opnd.mem
            if m.base:
                baz = cpu1.R  # son değer — pencere sonu! doğru degil
            break
    # NOT: EA'yi iz üzerinden hesapla (pencere-içi değerler)
    izn = iz1[n]
    ea = None
    for opnd in t.operands:
        if opnd.type == X86_OP_MEM:
            m = opnd.mem
            if m.base != 0:
                ad = t.reg_name(m.base)
                tam = ad if ad in REG32_SET else LANE[ad][0]
                ea = izn[TAMIZ[tam]] + m.disp
            if m.index != 0:
                ad = t.reg_name(m.index)
                tam = ad if ad in REG32_SET else LANE[ad][0]
                ea = (ea or 0) + izn[TAMIZ[tam]] * m.scale
            ea &= M32
            break
    if ea is None or not (T_LO <= ea < T_HI):
        continue
    deger = halka.get((n, ea))
    if deger is None:
        deger = int.from_bytes(IMG[va2off(ea):va2off(ea) + (opnd.size or 4)], 'little')
    kayitlar.append(dict(insn=n, ea=ea, boyut=opnd.size or 4, deger=deger,
                         hedef=t.op_str.split(',')[0].strip(),
                         eip=iz1[n][0], iz=izn))
print(f'\ntablo fetch sayısı: {len(kayitlar)}')

# ---- kayıt bazlı boru + delta + anahtar/VIP evrimi ----
katalog = []
ebx = kayitlar[0]['iz'][TAMIZ['ebx']]
esi = kayitlar[0]['iz'][TAMIZ['esi']]
for i, k in enumerate(kayitlar):
    sonraki = kayitlar[i + 1]['insn'] if i + 1 < len(kayitlar) else 70856
    boru = []
    for n in range(k['insn'], sonraki):
        if n not in iz1:
            continue
        t = talimat(iz1[n][0])
        if t:
            boru.append(f'{t.mnemonic} {t.op_str}')
    # bu kayıt aralığındaki EBX/ESI değişimi
    bx0 = iz1[k['insn']][TAMIZ['ebx']]
    bx1 = iz1[min(sonraki - 1, 70855)][TAMIZ['ebx']]
    si0 = iz1[k['insn']][TAMIZ['esi']]
    si1 = iz1[min(sonraki - 1, 70855)][TAMIZ['esi']]
    katalog.append(dict(
        sira=i, insn=k['insn'], ea=hex(k['ea']), boyut=k['boyut'],
        deger=hex(k['deger']), hedef=k['hedef'],
        d_ebx=hex(bx1 ^ bx0), d_esi=hex((si1 - si0) & M32),
        ebx_son=hex(bx1), esi_son=hex(si1),
        boru=boru[:24]))
print(f'katalog kaydı: {len(katalog)}')
# VIP dispatch sayısı
dispatch = sum(1 for kk in katalog if int(kk['d_esi'], 16) != 0)
print(f'ESI değişimi olan kayıt: {dispatch}')

json.dump(katalog, open(f'{W}/v415_2b_kayit_katalogu.json', 'w'), indent=1)
json.dump({
    'yuruyus1': {'pencere': [67079, 70855], 'talimat': len(iz1),
                 'hata': len(h1), 'iz_gecisi': cpu1.iz_gecisi,
                 'ebx_son': hex(cpu1.R['ebx']), 'esi_son': hex(cpu1.R['esi'])},
    'fetch': len(kayitlar), 'dispatch': dispatch,
}, open(f'{W}/v415_2b_replay_sonuc.json', 'w'), indent=1)
print('→ v415_2b_kayit_katalogu.json · v415_2b_replay_sonuc.json')
