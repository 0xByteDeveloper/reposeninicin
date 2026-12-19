#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V454-2: MİKRO-EMÜLATÖR — [0,+5901) bölgesinin bağımsız yeniden-oynatımı.

V453 teoremleri: bölge EIP-dizisi 126 tur özdeş · yazmaçlar sabit (t
dışında) · t-hücresi [0x2f705c]. Bu emülatör bölgeyi BAĞIMSIZ çalıştırır:

  GİRDİLER: imgdump (kod+imaj verisi) · tur-başı yığın görüntüsü (yazma
  olayı yeniden-oynatımı — iz KULLANILMAZ) · tur-başı yazmaçlar (sabit).

  DOĞRULAMA: tur-0 iz-oracle'ına adım adım (EIP + 8 yazmaç) karşılaştırma.

  ÜRETİM: her tur t için char[t] = AX @ 'or ax,dx' (offset ~+5899) —
  126/126 hedefi; mesajın tam yeniden-üretimi (izden yalnız karşılaştırma
  için mesaj değerleri okunur).

Kullanım: python3 v454_2_emulator.py [dogrula|turlar]
"""
import gzip
import json
import sys
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_IMM, X86_OP_REG, X86_OP_MEM

W = '/home/z/my-project/work/v393'
TUR, ADIM, N, SON = 123231316, 33488, 126, 5901
BASE, DUMP_LO = 0x10000000, 0x154000

PARITE = [bin(i).count('1') % 2 == 0 for i in range(256)]

# --- yazmaç takma adları: (temel, bit-kaydırma, maske) ---
ALIAS = {}
for temel in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp'):
    ALIAS[temel] = (temel, 0, 0xffffffff)          # tam ad
    kisa = temel[1:]
    ALIAS[kisa] = (temel, 0, 0xffff)               # 16-bit
for temel in ('eax', 'ebx', 'ecx', 'edx'):         # yalnız a-d
    ALIAS[temel[1] + 'l'] = (temel, 0, 0xff)       # al, bl, cl, dl
    ALIAS[temel[1] + 'h'] = (temel, 8, 0xff)       # ah, bh, ch, dh


class CPU:
    def __init__(self, yazmaclar, bellek, kod):
        self.r = dict(yazmaclar)
        self.f = {'cf': 0, 'pf': 0, 'af': 0, 'zf': 0, 'sf': 0, 'of': 0}
        self.mem = dict(bellek)
        self.kod = kod
        self.eip = 0
        self.md = Cs(CS_ARCH_X86, CS_MODE_32)
        self.md.detail = True
        self.iz_bayraklari = True

    # ----- yazmaçlar -----
    def rd(self, ad):
        temel, kay, msk = ALIAS[ad]
        return (self.r[temel] >> kay) & msk

    def wr(self, ad, v):
        temel, kay, msk = ALIAS[ad]
        eski = self.r[temel]
        self.r[temel] = (eski & ~(msk << kay)) | ((v & msk) << kay)

    # ----- bellek -----
    def img_oku(self, a, s):
        off = a - BASE - DUMP_LO
        if 0 <= off <= len(self.kod) - s:
            return int.from_bytes(self.kod[off:off + s], 'little')
        return None

    def rd_mem(self, a, s):
        if a in self.mem or any((a + k) in self.mem for k in range(s)):
            return sum(self.mem.get(a + k, 0) << (8 * k) for k in range(s))
        v = self.img_oku(a, s)
        if v is not None:
            return v
        return 0

    def wr_mem(self, a, v, s):
        for k in range(s):
            self.mem[a + k] = (v >> (8 * k)) & 0xff

    # ----- bayraklar -----
    def mantik(self, r, msk):
        self.f['cf'] = 0
        self.f['of'] = 0
        self.f['af'] = 0          # unicorn: mantıksal işlemler AF'ı temizler
        self._zsp(r, msk)

    def _zsp(self, r, msk):
        self.f['zf'] = (r & msk) == 0
        sb = (msk + 1) >> 1
        self.f['sf'] = bool(r & sb)
        self.f['pf'] = PARITE[r & 0xff]

    def toplama(self, a, b, tasma=0, msk=0xffffffff):
        r = (a + b + tasma) & msk
        sb = (msk + 1) >> 1
        self.f['cf'] = (a + b + tasma) > msk
        self.f['of'] = bool((~(a ^ b)) & (a ^ r) & sb)
        self.f['af'] = bool(((a ^ b ^ r) >> 4) & 1)
        self._zsp(r, msk)
        return r

    def cikarma(self, a, b, tasma=0, msk=0xffffffff):
        r = (a - b - tasma) & msk
        sb = (msk + 1) >> 1
        self.f['cf'] = a < (b + tasma)
        self.f['of'] = bool((a ^ b) & (a ^ r) & sb)
        self.f['af'] = bool(((a ^ b ^ r) >> 4) & 1)
        self._zsp(r, msk)
        return r

    # ----- işlenenler -----
    def op_adres(self, op):
        m = op.mem
        a = m.disp
        if m.base:
            a += self.r[self.md.reg_name(m.base)]
        if m.index:
            a += self.r[self.md.reg_name(m.index)] * m.scale
        return a & 0xffffffff

    def op_oku(self, op):
        if op.type == X86_OP_IMM:
            return op.imm & ((1 << (8 * op.size)) - 1)
        if op.type == X86_OP_REG:
            return self.rd(self.md.reg_name(op.reg))
        return self.rd_mem(self.op_adres(op), op.size)

    def op_yaz(self, op, v):
        if op.type == X86_OP_REG:
            self.wr(self.md.reg_name(op.reg), v)
        else:
            self.wr_mem(self.op_adres(op), v, op.size)

    def kosul(self, cc):
        f = self.f
        return {
            'a': lambda: not f['cf'] and not f['zf'],
            'ae': lambda: not f['cf'],
            'b': lambda: f['cf'],
            'be': lambda: f['cf'] or f['zf'],
            'e': lambda: f['zf'],
            'ne': lambda: not f['zf'],
            's': lambda: f['sf'],
            'ns': lambda: not f['sf'],
            'p': lambda: f['pf'],
            'np': lambda: not f['pf'],
            'g': lambda: not f['zf'] and f['sf'] == f['of'],
            'ge': lambda: f['sf'] == f['of'],
            'l': lambda: f['sf'] != f['of'],
            'le': lambda: f['zf'] or f['sf'] != f['of'],
            'o': lambda: f['of'],
            'no': lambda: not f['of'],
        }[cc]()

    # ----- kaydırma/çevirme -----
    def _count(self, op2):
        return self.op_oku(op2) & 0x1f

    def kaydir(self, mn, oplar):
        dst, boy = opop = (oplar[0], oplar[0].size * 8)
        msk = (1 << boy) - 1
        c = self._count(oplar[1]) if len(oplar) > 1 else 1
        v = self.op_oku(dst)
        if c == 0:
            return
        if mn in ('shl', 'sal'):
            r = (v << c) & msk
            self.f['cf'] = bool((v >> (boy - c)) & 1) if c <= boy else False
            self.f['of'] = bool(r & (1 << (boy - 1))) != self.f['cf']
            self.f['af'] = 0                    # unicorn: kaydırma AF'ı sıfırlar
            self._zsp(r, msk)
        elif mn == 'shr':
            r = v >> c
            self.f['cf'] = bool((v >> (c - 1)) & 1)
            self.f['of'] = bool(v & (1 << (boy - 1)))
            self.f['af'] = 0
            self._zsp(r, msk)
        elif mn == 'sar':
            sv = v - (1 << boy) if v & (1 << (boy - 1)) else v
            r = (sv >> c) & msk
            self.f['cf'] = bool((sv >> (c - 1)) & 1)
            self.f['of'] = False
            self.f['af'] = 0
            self._zsp(r, msk)
        elif mn == 'rol':
            c %= boy
            if c == 0:
                self.f['cf'] = bool(v & 1)
                return
            r = ((v << c) | (v >> (boy - c))) & msk
            self.f['cf'] = bool(r & 1)
            self.f['of'] = bool(r & (1 << (boy - 1))) != self.f['cf']
        elif mn == 'ror':
            c %= boy
            if c == 0:
                self.f['cf'] = bool(v & (1 << (boy - 1)))
                return
            r = ((v >> c) | (v << (boy - c))) & msk
            self.f['cf'] = bool(r & (1 << (boy - 1)))
            self.f['of'] = bool(r & (1 << (boy - 1))) != \
                bool(r & (1 << (boy - 2)))
        elif mn == 'rcl':
            genis = boy + 1
            vx = v | (self.f['cf'] << boy)
            c %= genis
            if c == 0:
                return
            r = ((vx << c) | (vx >> (genis - c))) & msk
            self.f['cf'] = bool((vx >> (boy - c)) & 1)   # son çıkan bit
            if c == 1:
                self.f['of'] = bool(r & (1 << (boy - 1))) != self.f['cf']
        elif mn == 'rcr':
            genis = boy + 1
            vx = v | (self.f['cf'] << boy)
            c %= genis
            if c == 0:
                return
            r = ((vx >> c) | (vx << (genis - c))) & msk
            self.f['cf'] = bool((vx >> (c - 1)) & 1)
            if c == 1:
                self.f['of'] = bool(r & (1 << (boy - 1))) != \
                    bool(r & (1 << (boy - 2)))
        self.op_yaz(dst, r)

    # ----- tek adım -----
    def adim(self):
        off = self.eip - BASE - DUMP_LO
        insn = next(self.md.disasm(self.kod[off:off + 16], self.eip, count=1))
        mn, ops = insn.mnemonic, insn.operands
        sonraki = self.eip + insn.size
        if mn == 'mov':
            self.op_yaz(ops[0], self.op_oku(ops[1]))
        elif mn == 'movzx':
            self.op_yaz(ops[0], self.op_oku(ops[1]))
        elif mn == 'movsx':
            v = self.op_oku(ops[1])
            sb = 1 << (8 * ops[1].size - 1)
            if v & sb:
                v |= sb * -2
            self.op_yaz(ops[0], v)
        elif mn == 'lea':
            self.op_yaz(ops[0], self.op_adres(ops[1]))
        elif mn == 'xchg':
            a, b = self.op_oku(ops[0]), self.op_oku(ops[1])
            self.op_yaz(ops[0], b)
            self.op_yaz(ops[1], a)
        elif mn == 'xadd':
            a, b = self.op_oku(ops[0]), self.op_oku(ops[1])
            self.op_yaz(ops[1], a)
            self.op_yaz(ops[0], self.toplama(a, b))
        elif mn == 'bswap':
            v = self.op_oku(ops[0])
            self.op_yaz(ops[0], int.from_bytes(v.to_bytes(4, 'little'),
                                               'big'))
        elif mn in ('add', 'sub', 'adc', 'sbb', 'cmp'):
            a, b = self.op_oku(ops[0]), self.op_oku(ops[1])
            msk = (1 << (8 * ops[0].size)) - 1
            if mn == 'add':
                r = self.toplama(a, b, msk=msk)
            elif mn == 'adc':
                r = self.toplama(a, b, self.f['cf'], msk)
            elif mn == 'sub':
                r = self.cikarma(a, b, msk=msk)
            elif mn == 'sbb':
                r = self.cikarma(a, b, self.f['cf'], msk)
            else:
                r = self.cikarma(a, b, msk=msk)
            if mn != 'cmp':
                self.op_yaz(ops[0], r)
        elif mn in ('inc', 'dec'):
            a = self.op_oku(ops[0])
            msk = (1 << (8 * ops[0].size)) - 1
            cf = self.f['cf']
            r = self.toplama(a, 1, msk=msk) if mn == 'inc' else \
                self.cikarma(a, 1, msk=msk)
            self.f['cf'] = cf
            self.op_yaz(ops[0], r)
        elif mn == 'neg':
            a = self.op_oku(ops[0])
            msk = (1 << (8 * ops[0].size)) - 1
            r = self.cikarma(0, a, msk=msk)
            self.op_yaz(ops[0], r)
        elif mn in ('and', 'or', 'xor', 'test'):
            a, b = self.op_oku(ops[0]), self.op_oku(ops[1])
            msk = (1 << (8 * ops[0].size)) - 1
            r = {'and': a & b, 'or': a | b, 'xor': a ^ b,
                 'test': a & b}[mn]
            self.mantik(r, msk)
            if mn != 'test':
                self.op_yaz(ops[0], r)
        elif mn == 'not':
            msk = (1 << (8 * ops[0].size)) - 1
            self.op_yaz(ops[0], (~self.op_oku(ops[0])) & msk)
        elif mn in ('shl', 'sal', 'shr', 'sar', 'rol', 'ror', 'rcl', 'rcr'):
            self.kaydir(mn, ops)
        elif mn in ('bt', 'bts', 'btr', 'btc'):
            if ops[1].type == X86_OP_IMM:
                idx = self.op_oku(ops[1])
                taban = self.op_adres(ops[0]) if ops[0].type == X86_OP_MEM \
                    else None
            else:
                idx = self.op_oku(ops[1])
                taban = None
            if ops[0].type == X86_OP_MEM:
                taban = self.op_adres(ops[0])
                gercek = taban + 4 * (idx // 32) if ops[0].size == 4 else \
                    taban + 2 * (idx // 16)
                bit = idx % (8 * ops[0].size)
                v = self.rd_mem(gercek, ops[0].size)
            else:
                bit = idx % (8 * ops[0].size)
                v = self.op_oku(ops[0])
            self.f['cf'] = bool((v >> bit) & 1)
            if mn != 'bt':
                nv = v ^ (1 << bit) if mn == 'btc' else \
                    (v | (1 << bit) if mn == 'bts' else v & ~(1 << bit))
                if ops[0].type == X86_OP_MEM:
                    self.wr_mem(gercek, nv, ops[0].size)
                else:
                    self.op_yaz(ops[0], nv)
        elif mn in ('shld', 'shrd'):
            dst, src, cnt = ops[0], ops[1], ops[2]
            bits = 8 * dst.size
            msk = (1 << bits) - 1
            c = self.op_oku(cnt) & 0x1f
            if c == 0:
                pass
            else:
                d, s = self.op_oku(dst), self.op_oku(src)
                if mn == 'shld':
                    if c <= bits:
                        r = ((d << c) | (s >> (bits - c))) & msk
                        self.f['cf'] = bool((d >> (bits - c)) & 1)
                    else:
                        # unicorn/qemu c>bits: (src<<(c-bits)) | (dst>>(2b-c))
                        r = ((s << (c - bits)) | (d >> (2 * bits - c))) & msk
                        self.f['cf'] = bool((d >> (2 * bits - c)) & 1)
                    if c == 1:
                        self.f['of'] = bool(r & (1 << (bits - 1))) != \
                            self.f['cf']
                else:
                    if c <= bits:
                        r = ((d >> c) | (s << (bits - c))) & msk
                        self.f['cf'] = bool((d >> (c - 1)) & 1)
                    else:
                        # unicorn/qemu c>bits: (src>>(c-bits)) | (dst<<(2b-c))
                        r = ((s >> (c - bits)) | (d << (2 * bits - c))) & msk
                        self.f['cf'] = bool((d >> (c - 1)) & 1)
                    if c == 1:
                        self.f['of'] = bool(r & (1 << (bits - 1))) != \
                            bool(s & (1 << (bits - 1)))
                self.f['af'] = 0                # unicorn: shld/shrd AF=0
                self._zsp(r, msk)
                self.op_yaz(dst, r)
        elif mn in ('bsf', 'bsr'):
            v = self.op_oku(ops[1])
            # bu izin üreticisi: ZF dışındaki bayraklar temizlenir
            self.f.update({'cf': 0, 'of': 0, 'sf': 0, 'pf': 0, 'af': 0})
            if v == 0:
                self.f['zf'] = True
            else:
                self.f['zf'] = False
                r = (v & -v).bit_length() - 1 if mn == 'bsf' else \
                    v.bit_length() - 1
                self.op_yaz(ops[0], r)
        elif mn == 'push':
            v = self.op_oku(ops[0])
            self.r['esp'] = (self.r['esp'] - 4) & 0xffffffff
            self.wr_mem(self.r['esp'], v, 4)
        elif mn == 'pop':
            v = self.rd_mem(self.r['esp'], 4)
            self.op_yaz(ops[0], v)
            self.r['esp'] = (self.r['esp'] + 4) & 0xffffffff
        elif mn == 'pushfd':
            fl = (self.f['cf'] | 0x2 | (self.f['pf'] << 2) |
                  (self.f['af'] << 4) | (self.f['zf'] << 6) |
                  (self.f['sf'] << 7) | (self.f['of'] << 11))
            self.r['esp'] = (self.r['esp'] - 4) & 0xffffffff
            self.wr_mem(self.r['esp'], fl, 4)
        elif mn == 'popfd':
            fl = self.rd_mem(self.r['esp'], 4)
            self.r['esp'] = (self.r['esp'] + 4) & 0xffffffff
            self.f['cf'] = fl & 1
            self.f['pf'] = (fl >> 2) & 1
            self.f['af'] = (fl >> 4) & 1
            self.f['zf'] = (fl >> 6) & 1
            self.f['sf'] = (fl >> 7) & 1
            self.f['of'] = (fl >> 11) & 1
        elif mn == 'lahf':
            fl = (self.f['cf'] | 0x2 | (self.f['pf'] << 2) |
                  (self.f['af'] << 4) | (self.f['zf'] << 6) |
                  (self.f['sf'] << 7))
            self.r['eax'] = (self.r['eax'] & 0xffff00ff) | (fl << 8)
        elif mn == 'sahf':
            fl = self.r['eax'] & 0xff
            self.f.update({'cf': fl & 1, 'pf': (fl >> 2) & 1,
                           'af': (fl >> 4) & 1, 'zf': (fl >> 6) & 1,
                           'sf': (fl >> 7) & 1})
        elif mn in ('cbw', 'cwde'):
            v = self.r['eax'] & (0xff if mn == 'cbw' else 0xffff)
            sb = 0x80 if mn == 'cbw' else 0x8000
            if v & sb:
                v -= sb * 2
            if mn == 'cbw':
                self.r['eax'] = (self.r['eax'] & ~0xffff) | (v & 0xffff)
            else:
                self.r['eax'] = v & 0xffffffff
        elif mn in ('cwd', 'cdq'):
            boy = 16 if mn == 'cwd' else 32
            sb = 1 << (boy - 1)
            neg = bool(self.r['eax'] & sb)
            if mn == 'cwd':
                self.r['edx'] = (self.r['edx'] & ~0xffff) | \
                    (0xffff if neg else 0)
            else:
                self.r['edx'] = 0xffffffff if neg else 0
        elif mn in ('jmp', 'ja', 'jae', 'jb', 'jbe', 'je', 'jne', 'js',
                    'jns', 'jp', 'jnp', 'jg', 'jge', 'jl', 'jle', 'jo',
                    'jno'):
            if mn == 'jmp':
                if ops[0].type == X86_OP_IMM:
                    sonraki = self.op_oku(ops[0])
                elif ops[0].type == X86_OP_REG:
                    sonraki = self.op_oku(ops[0])
                else:
                    sonraki = self.rd_mem(self.op_adres(ops[0]), 4)
            else:
                cc = {'jae': 'ae', 'jbe': 'be', 'jne': 'ne', 'jns': 'ns',
                      'jnp': 'np', 'jge': 'ge', 'jle': 'le', 'jno': 'no'}
                cc = cc.get(mn[1:], mn[1:])
                if self.kosul(cc):
                    sonraki = insn.operands[0].imm
        elif mn == 'ret':
            sonraki = self.rd_mem(self.r['esp'], 4)
            self.r['esp'] = (self.r['esp'] + 4) & 0xffffffff
        elif mn.startswith('cmov'):
            if self.kosul(mn[4:]):
                self.op_yaz(ops[0], self.op_oku(ops[1]))
        elif mn.startswith('set'):
            self.op_yaz(ops[0], 1 if self.kosul(mn[3:]) else 0)
        elif mn in ('stc', 'clc', 'cmc'):
            self.f['cf'] = 1 if mn == 'stc' else (0 if mn == 'clc'
                                                  else 1 - self.f['cf'])
        elif mn == 'nop':
            pass
        else:
            raise NotImplementedError(f'{mn} @ {hex(self.eip)}')
        self.eip = sonraki & 0xffffffff
        return insn


def yigin_goruntuleri():
    """tur-başı yığın görüntüleri — yazma olayı yeniden-oynatımı."""
    yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
    mem = {}
    goruntuler = {}
    i = 0
    for t in range(N):
        sinir = TUR + t * ADIM
        while i < len(yz) and yz[i][0] <= sinir:
            e = yz[i]
            a, boy, v = int(e[1], 16), e[2], int(e[3], 16)
            for k in range(boy):
                mem[a + k] = (v >> (8 * k)) & 0xff
            i += 1
        goruntuler[t] = dict(mem)
    return goruntuler


def main():
    mod = sys.argv[1] if len(sys.argv) > 1 else 'dogrula'
    t0 = time.time()
    G = json.load(open(f'{W}/v454_1_bolge_girdileri.json'))
    kod = open(f'{W}/v450s1_imgdump_123253345.bin', 'rb').read()
    mesaj = [int(x, 16) for x in json.load(
        open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
        ['0x2f7102']['tum_degerler']]

    yz0 = {'eax': int(G['baslangic_yazmaclar']['eax'], 16),
           'ebx': int(G['baslangic_yazmaclar']['ebx'], 16),
           'ecx': int(G['baslangic_yazmaclar']['ecx'], 16),
           'edx': int(G['baslangic_yazmaclar']['edx'], 16),
           'esi': int(G['baslangic_yazmaclar']['esi'], 16),
           'edi': int(G['baslangic_yazmaclar']['edi'], 16),
           'esp': int(G['baslangic_yazmaclar']['esp'], 16),
           'ebp': int(G['baslangic_yazmaclar']['ebp'], 16)}
    bellek0 = {int(a, 16): v for a, v in G['baslangic_yigin'].items()}

    if mod == 'dogrula':
        with gzip.open(f'{W}/v454_1_oracle_tur0.json.gz', 'rt') as f:
            oracle = json.load(f)
        cpu = CPU(yz0, bellek0, kod)
        cpu.eip = int(oracle[0][1], 16)
        REGS = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
        uyusmaz = None
        for i, sat in enumerate(oracle):
            beklenen_eip = int(sat[1], 16)
            if cpu.eip != beklenen_eip:
                uyusmaz = (i, 'EIP', hex(cpu.eip), hex(beklenen_eip),
                           oracle[i - 1] if i else None)
                break
            for j, reg in enumerate(REGS):
                if cpu.r[reg] != int(sat[2 + j], 16):
                    uyusmaz = (i, reg, hex(cpu.r[reg]), sat[2 + j], sat)
                    break
            if uyusmaz:
                break
            try:
                cpu.adim()
            except Exception as ex:
                uyusmaz = (i, 'ISTISNA', str(ex), '', sat)
                break
        if uyusmaz:
            i, ne, benim, bek, sat = uyusmaz
            print(f'UYUŞMAZLIK @ adım {i} ({ne}): benim={benim} '
                  f'beklenen={bek}')
            print(f'  satır: {sat}')
            print(f'  önceki talimat: {oracle[i-1][1] if i else "?"}')
        else:
            print(f'ORACLE DOĞRULAMASI: {len(oracle)} adımın TAMAMI uyumlu '
                  f'({time.time()-t0:.0f} sn) — emülatör tur-0 izini birebir '
                  'izledi')

    elif mod == 'turlar':
        goruntuler = yigin_goruntuleri()
        print(f'tur-başı görüntüleri hazır ({time.time()-t0:.0f} sn)')
        sonuc = []
        for t in range(N):
            cpu = CPU(yz0, goruntuler[t], kod)
            cpu.eip = 0x1056e150        # tur-0 ilk EIP (sabit)
            char_ax = None
            for adim_sayisi in range(SON):
                onceki_eip = cpu.eip
                insn = cpu.adim()
                if onceki_eip == 0x1074e852:      # or ax,dx — karakter doğuşu
                    char_ax = cpu.r['eax'] & 0xff
                    break
            sonuc.append({'tur': t, 'char': char_ax,
                          'beklenen': mesaj[t],
                          'esit': char_ax == mesaj[t],
                          'adim': adim_sayisi})
        dogru = sum(1 for x in sonuc if x['esit'])
        print(f'\n=== 126 TUR YENİDEN-OYNATIMI ===')
        print(f'doğru: {dogru}/126')
        sapma = [x for x in sonuc if not x['esit']]
        for x in sapma[:10]:
            print(f"  tur {x['tur']}: üretilen {hex(x['char'] or 0)} · "
                  f"beklenen {hex(x['beklenen'])} · adım {x['adim']}")
        uret = ''.join(chr(x['char']) if x['char'] is not None else '\ufffd'
                       for x in sonuc)
        print(f'ÜRETİLEN: {uret!r}')
        json.dump({'dogru': dogru, 'toplam': N, 'sonuclar': sonuc,
                   'uretilen': uret,
                   'mesaj_ozdes': uret == ''.join(chr(c) for c in mesaj)},
                  open(f'{W}/v454_2_emulator_sonuc.json', 'w'), indent=1,
                  ensure_ascii=False)
        print(f'v454_2_emulator_sonuc.json yazıldı ({time.time()-t0:.0f} sn)')


if __name__ == '__main__':
    main()
