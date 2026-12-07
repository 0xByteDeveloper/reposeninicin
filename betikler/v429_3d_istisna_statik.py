#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2e: İSTİSNA SİTELERİNİN STATİK BORU ÇÖZÜMLEMESİ.
0x10b6282f-3d ve 0x10b79f6e-82 bloklarının talimatları UNPACKED imajdan
capstone ile çözülür → varyant cebiri kesinleşir.
Ek: %81'lik A1 varyantının sitesi (0x10768aaa-0x1060afea bloğu) da
yan yana dökülür.
"""
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


md = Cs(CS_ARCH_X86, CS_MODE_32)
BLOKLAR = [
    ('istisna-A boru (0x10b6282f→3d)', 0x10b6282f, 0x10b6283e),
    ('istisna-B boru (0x10b79f6e→82)', 0x10b79f6e, 0x10b79f83),
    ('A1-kanitli boru (0x10768aaa→b0afea)', 0x10768aaa, 0x10768ad3),
    ('A1 sonrası (0x1060afea add bölgesi)', 0x1060afe0, 0x1060aff0),
    ('istisna-A add bölgesi', 0x10b62838, 0x10b62844),
    ('istisna-B add bölgesi', 0x10b79f7c, 0x10b79f88),
]
for ad, lo, hi in BLOKLAR:
    print(f'=== {ad}:')
    kod = oku(lo, hi - lo)
    for insn in md.disasm(kod, lo):
        print(f'  0x{insn.address:08x}: {insn.mnemonic} {insn.op_str}')
    print()
