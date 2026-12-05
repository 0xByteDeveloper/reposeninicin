#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-4e: BÖLGE GEÇİŞ FETCH MAKİNESİ — k2 izi (#3.018M-#3.022M).
İz: bölge-10 CRC yazımı (#3,018,904) → bölge-11 kurulumu.
Param tablosu [0x10741180, 0x10741310) okuyan talimatlar + akış yapısı.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import *
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
REGMAP = {X86_REG_EAX: 2, X86_REG_EBX: 3, X86_REG_ECX: 4, X86_REG_EDX: 5,
          X86_REG_ESI: 6, X86_REG_EDI: 7, X86_REG_EBP: 8, X86_REG_ESP: 9}

iz = []
with open(f'{W}/v413k2_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            iz.append([int(p[0])] + [int(x, 16) for x in p[1:10]])
print(f'iz: {len(iz)}  #{iz[0][0]:,}-#{iz[-1][0]:,}')

# TÜM bellek erişimlerini çöz — hedef adresi bölge-11 tabanına (0x10bba174)
# VE param tablosuna [0x10741180, 0x10741310) düşenler
TABAN11 = 0x10bba174
P_LO, P_HI = 0x10741000, 0x10742000
bulunan = []
for i in range(len(iz) - 1):
    kayit = iz[i]
    eip = kayit[1]
    off = va2off(eip)
    if off is None:
        continue
    try:
        tal = next(md.disasm(D[off:off+16], eip))
    except StopIteration:
        continue
    for op_idx, op in enumerate(tal.operands):
        if op.type != X86_OP_MEM:
            continue
        mem = op.mem
        adr = 0
        if mem.base != 0:
            kol = REGMAP.get(mem.base)
            if kol is None:
                break
            adr += kayit[kol]
        if mem.index != 0:
            kol = REGMAP.get(mem.index)
            if kol is None:
                break
            adr += kayit[kol] * mem.scale
        adr += mem.disp
        if P_LO <= adr < P_HI:
            bulunan.append((kayit[0], eip, adr, tal.mnemonic, tal.op_str, 'P'))
        elif TABAN11 - 16 <= adr < TABAN11 + 32:
            bulunan.append((kayit[0], eip, adr, tal.mnemonic, tal.op_str, 'B11'))
        break

print(f'param-tablosu/bölge-11 erişimi: {len(bulunan)}')
for b in bulunan[:30]:
    et = 'PARAM' if b[5] == 'P' else 'BÖLGE-11'
    print(f'  #{b[0]:,} 0x{b[1]:08x}: {b[3]} {b[4]} → 0x{b[2]:08x} [{et}]')

# bölge-11 tabanı değeri yazımları: 0x10bba174'ü yazan/taşıyan anlar
t11 = 0x10bba174
tasi = [k for k in iz if t11 in (k[2], k[3], k[4], k[5], k[6], k[7], k[8], k[9])]
print(f'\nbölge-11 tabanı taşıyan talimat: {len(tasi)}')
for k in tasi[:12]:
    print(f'  #{k[0]:,} EIP 0x{k[1]:08x} EAX=0x{k[2]:08x} EBX=0x{k[3]:08x} ECX=0x{k[4]:08x} '
          f'EDX=0x{k[5]:08x} ESI=0x{k[6]:08x} EDI=0x{k[7]:08x}')
