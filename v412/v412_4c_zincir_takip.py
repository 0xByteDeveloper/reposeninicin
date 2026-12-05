#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-4c: E1 ŞİFRE ZİNCİRİ TAKİBİ — jmp-bağlantılı karmaşık yönlendirme içinde
ECX'i değiştiren talimatlar toplanır (şifre algoritması çıkarımı).
Zincir: 0x106db49a (mov ecx,[edi]) → xor ebx → rol 2 → 0x106e0dea → ...
Dur: 0x106db47f'e (yazıcı) dönünce veya 400 adımda.
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
img = open(UNP, 'rb').read()
BASE = 0x10000000
pe = struct.unpack_from('<I', img, 0x3c)[0]
nsec = struct.unpack_from('<H', img, pe + 6)[0]
opt = struct.unpack_from('<H', img, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', img, o + 8)
    BOL.append((va, max(vsz, rsz), rp, rsz))

def oku(va, n):
    rva = va - BASE
    for sva, sz, rp, rsz in BOL:
        if sva <= rva < sva + sz:
            d = rva - sva
            return img[rp + d:rp + d + n]
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

def adim(va):
    """va'daki talimat(lar)ı çöz: (mnemonic, op_str, sonraki_va, hedef_jmp)."""
    code = oku(va, 16)
    if code is None:
        return None
    ins = next(md.disasm(code, va), None)
    if ins is None:
        return None
    return ins

# zincir takibi: 0x106db49a'dan başla; ECX/EBX/EDI değiştiren talimatları topla
basla = 0x106db49a
va = basla
ECX_OPS, EBX_OPS, EDI_OPS, Diger = [], [], [], []
say = 0
gorulen = set()
yol = []
while say < 500:
    ins = adim(va)
    if ins is None:
        print(f'!! okunamadı 0x{va:08x}'); break
    yol.append((va, ins.mnemonic, ins.op_str))
    m, ops = ins.mnemonic, ins.op_str
    hedef = None
    if m == 'jmp':
        try:
            hedef = int(ops, 16)
        except ValueError:
            hedef = None
    # sınıflandır
    if m in ('mov', 'lea') and ops.startswith('ecx') or m.startswith('rol') or m.startswith('ror') \
       or m in ('not', 'neg', 'inc', 'dec', 'bswap', 'xadd') and 'ecx' in ops \
       or (m == 'xor' and ops.startswith('ecx')) or (m == 'add' and ops.startswith('ecx')) \
       or (m == 'sub' and ops.startswith('ecx')) or (m == 'bsf' and 'ecx' in ops) or (m == 'bsr' and 'ecx' in ops):
        ECX_OPS.append((va, m, ops))
    elif (m == 'xor' and ops.startswith('ebx')) or (m == 'mov' and ops.startswith('ebx')) \
         or (m == 'add' and ops.startswith('ebx')) or (m == 'xchg' and 'ebx' in ops):
        EBX_OPS.append((va, m, ops))
    elif (m in ('mov', 'lea') and ops.startswith('edi')) or (m in ('add', 'sub') and ops.startswith('edi')):
        EDI_OPS.append((va, m, ops))
    elif m == 'jmp':
        pass
    elif m in ('ret', 'call'):
        print(f'!! {m} @0x{va:08x}'); break
    # sonraki adres
    if m == 'jmp' and hedef:
        va = hedef
    else:
        va = ins.address + ins.size
    say += 1
    if va == 0x106db47f or va == 0x106db49a:
        print(f'** döngü kapandı @0x{va:08x} ({say} adım)')
        break
    if va in (0x106db47f,):
        break

print(f'\n{say} adım yürüdü. ECX işlemleri: {len(ECX_OPS)}, EBX: {len(EBX_OPS)}, EDI: {len(EDI_OPS)}')
print('\n== ECX ZİNCİRİ ==')
for va, m, o in ECX_OPS:
    print(f'  0x{va:08x}: {m} {o}')
print('\n== EBX DEĞİŞİMLERİ ==')
for va, m, o in EBX_OPS[:20]:
    print(f'  0x{va:08x}: {m} {o}')
print('\n== EDI DEĞİŞİMLERİ ==')
for va, m, o in EDI_OPS[:20]:
    print(f'  0x{va:08x}: {m} {o}')
print('\n== İLK 60 ADIM ==')
for va, m, o in yol[:60]:
    print(f'  0x{va:08x}: {m} {o}')
