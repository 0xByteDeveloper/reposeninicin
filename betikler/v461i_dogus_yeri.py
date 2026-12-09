#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461i: değer doğuş yeri — yazıçtan geriye son ECX/EAX tanımlayıcı.
k1 (ECX=0x2/0x6 @0x106d002d) ve k11 (EAX=0x83.. @0x1070720a, ECX=X)
için: trace'de geriye doğru tara, ECX/EAX yazan son talimatı bul.
"""
import bisect
import gzip
import json
import struct

W = '/home/z/my-project/work/v393'
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

# 1) iz satırlarını bölgeden sözlüğe al (bellek: ~4M satır bölge dışı atla)
k1_insn_hedef = {0: 123243048, 1: 123276536, 2: 123310024}
k11_insn_hedef = {0: 123258732, 1: 123292220, 2: 123325708}
sinir_alt = min(k1_insn_hedef.values()) - 3000
sinir_ust = max(k11_insn_hedef.values()) + 3000
satir = {}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if sinir_alt <= n <= sinir_ust:
                satir[n] = p
                if n > sinir_ust:
                    break
print(f'iz satırı yüklendi: {len(satir)}')

# 2) capstone + PE
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_REG_ECX, X86_REG_EAX
IMG = open(f'{W}/../binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', IMG, 0x3c)[0]
nsec = struct.unpack_from('<H', IMG, pe + 6)[0]
opt = struct.unpack_from('<H', IMG, pe + 20)[0]
BASE = struct.unpack_from('<I', IMG, pe + 24 + 28)[0]
secs = []
so = pe + 24 + opt
for i in range(nsec):
    o = so + 40 * i
    secs.append((struct.unpack_from('<I', IMG, o + 12)[0],
                 struct.unpack_from('<I', IMG, o + 16)[0],
                 struct.unpack_from('<I', IMG, o + 20)[0]))
md = Cs(CS_ARCH_X86, CS_MODE_32)
onbellek = {}


def coz(eip):
    if eip in onbellek:
        return onbellek[eip]
    rva = eip - BASE
    off = None
    for va, rs, ra in secs:
        if va <= rva < va + rs:
            off = ra + (rva - va)
            break
    sonuc = None
    if off is not None:
        try:
            i = next(md.disasm(IMG[off:off + 16], eip, count=1))
            sonuc = (i.mnemonic, i.op_str, i.size)
        except StopIteration:
            sonuc = None
    onbellek[eip] = sonuc
    return sonuc


def ecx_yazar(eip):
    i = coz(eip)
    if not i:
        return False
    m, op, _ = i
    if m.startswith('j') or m.startswith('call') or m == 'ret':
        return False
    return 'ecx' in op.split(',')[0] or op.startswith('ecx') or \
        (m in ('pop', 'inc', 'dec', 'neg', 'not') and op == 'ecx')


def eax_yazar(eip):
    i = coz(eip)
    if not i:
        return False
    m, op, _ = i
    if m.startswith('j') or m.startswith('call') or m == 'ret':
        return False
    return 'eax' in op.split(',')[0] or op.startswith('eax') or \
        (m in ('pop', 'inc', 'dec', 'neg', 'not') and op == 'eax')


# 3) k1 için: yazıç insn'inden geriye son ECX-yazar
for t in (0, 1, 2):
    n0 = k1_insn_hedef[t]
    print(f'\n--- k1 t={t} (yazıç insn {n0}, ECX=0x{k1_deger if (k1_deger:=None) is None else ""}) ---')
    for geri in range(1, 2500):
        n = n0 - geri
        s = satir.get(n)
        if not s:
            continue
        eip = int(s[1], 16)
        if ecx_yazar(eip):
            i = coz(eip)
            print(f'  SON ECX-yazar: insn {n} · {hex(eip)}: {i[0]} {i[1]}')
            print(f'    satır kolonları: {" ".join(s[:10])}')
            # bir önceki ve sonraki satır
            for dn in (-1, 1):
                s2 = satir.get(n + dn)
                if s2:
                    print(f'    {dn:+d}: {" ".join(s2[:10])}')
            break

# 4) k11 için: son EAX-yazar ve son ECX-yazar
for t in (0, 1, 2):
    n0 = k11_insn_hedef[t]
    print(f'\n--- k11 t={t} (yazıç insn {n0}) ---')
    for hedef_reg, test, ad in ((X86_REG_EAX, eax_yazar, 'EAX'),
                                (X86_REG_ECX, ecx_yazar, 'ECX')):
        for geri in range(1, 2500):
            n = n0 - geri
            s = satir.get(n)
            if not s:
                continue
            eip = int(s[1], 16)
            if test(eip):
                i = coz(eip)
                print(f'  SON {ad}-yazar: insn {n} · {hex(eip)}: '
                      f'{i[0]} {i[1]}')
                print(f'    satır: {" ".join(s[:10])}')
                break
