#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-4b: AKIŞ OKUYUCUSU + HAZIRLIK KODU STATİK DISASM.
Hedefler:
  (a) 0x1070008f çevresi — tanımlayıcı akışı okuyucu/çözücü (şifre algoritması)
  (b) 0x106db47f — erken-yazım-1 EIP (beklenen CRC yazımı?)
  (c) 0x1074b1a1 — erken-yazım-2
  (d) 0x105d6303 — erken-yazım-3
  (e) 0x106141e9 — M1 sonuç yazımı (mov [ebp],ecx?)
Y263: UNPACKED dökümler RAW düzende → bölüm eşlemesi ŞART.
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
img = open(UNP, 'rb').read()
BASE = 0x10000000
e_lfanew = struct.unpack('<I', img[0x3c:0x40])[0]
nsec = struct.unpack('<H', img[e_lfanew+6:e_lfanew+8])[0]
opt_sz = struct.unpack('<H', img[e_lfanew+20:e_lfanew+22])[0]
secs = []
so = e_lfanew + 24 + opt_sz
for i in range(nsec):
    o = so + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', img[o+8:o+24])
    secs.append((va, max(vsz, rsz), ro, rsz))

def va2off(va):
    rva = va - BASE
    for va_s, sz, ro, rsz in secs:
        if va_s <= rva < va_s + sz:
            return ro + (rva - va_s)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

def dis(va, back=0, fwd=160, etiket=''):
    print(f'\n===== {etiket} 0x{va:08x} (geri {back}, ileri {fwd}) =====')
    # geriye disasm için: başlangıçtalimatını bulmak zor — ileriye odaklan
    off = va2off(va)
    if off is None:
        print('  eşleşme yok'); return
    code = img[off:off+fwd]
    for insn in md.disasm(code, va):
        print(f'  0x{insn.address:08x}: {insn.mnemonic} {insn.op_str}')

for va, et in ((0x1070008f, 'AKIŞ OKUYUCU'), (0x106db47f, 'ERKEN-YAZIM-1 ([0x2f7b58])'),
               (0x1074b1a1, 'ERKEN-YAZIM-2 ([0x2f7a80])'), (0x105d6303, 'ERKEN-YAZIM-3'),
               (0x106141e9, 'M1 SONUÇ YAZIMI')):
    dis(va, fwd=140, etiket=et)
