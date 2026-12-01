#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-18: packed vs UNPACKED mobware .retard1 diff — crack izi arayışı.

UNPACKED.dll = statik LZMA açılmış görüntü (forum yöntemi). .retard1 (VM blob)
iki dosyada da ham duruyor mu? Farklar = crack yamaları (veya packer artifact).
"""
import struct
import pefile

D1 = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
D2 = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'

for yol in (D1, D2):
    pe = pefile.PE(yol)
    print(f"=== {yol.split('/')[-1]} ===")
    for s in pe.sections:
        print(f"  {s.Name.decode().rstrip(chr(0)):10s} VA=0x{s.VirtualAddress:08x} VS=0x{s.Misc_VirtualSize:08x} RS=0x{s.SizeOfRawData:08x} RO=0x{s.PointerToRawData:08x}")

pe1 = pefile.PE(D1); pe2 = pefile.PE(D2)
d1 = open(D1, 'rb').read(); d2 = open(D2, 'rb').read()

def sec(pe, name):
    for s in pe.sections:
        if s.Name.decode().rstrip(chr(0)) == name:
            return s
    return None

# .retard1 karşılaştır
s1 = sec(pe1, '.retard1'); s2 = sec(pe2, '.retard1')
if s1 and s2:
    b1 = d1[s1.PointerToRawData:s1.PointerToRawData + s1.SizeOfRawData]
    b2 = d2[s2.PointerToRawData:s2.PointerToRawData + s2.SizeOfRawData]
    print(f"\n.retard1: packed={len(b1):,} UNPACKED={len(b2):,}")
    n = min(len(b1), len(b2))
    fark = [i for i in range(n) if b1[i] != b2[i]]
    print(f"farklı bayt: {len(fark):,} / {n:,}")
    if 0 < len(fark) <= 50:
        for i in fark:
            rva = s1.VirtualAddress + i
            print(f"  off=0x{i:08x} RVA=0x{rva:08x} VA=0x{0x10000000 + rva:08x}: "
                  f"packed=0x{b1[i]:02x} unpacked=0x{b2[i]:02x}")
    elif len(fark) > 50:
        # fark kümeleri (bitişik bloklar)
        bloklar = []
        bas = fark[0]; son = fark[0]
        for i in fark[1:]:
            if i == son + 1:
                son = i
            else:
                bloklar.append((bas, son)); bas = i; son = i
        bloklar.append((bas, son))
        print(f"fark blok sayısı: {len(bloklar)} — ilk 20:")
        for a, b in bloklar[:20]:
            rva = s1.VirtualAddress + a
            print(f"  off=0x{a:08x}-0x{b:08x} (VA 0x{0x10000000 + rva:08x}) uzunluk={b - a + 1}")

# .retard0 da karşılaştır (LZMA açılmış mı?)
r1 = sec(pe1, '.retard0'); r2 = sec(pe2, '.retard0')
if r1 and r2:
    b1 = d1[r1.PointerToRawData:r1.PointerToRawData + min(r1.SizeOfRawData, 0x10000)]
    b2 = d2[r2.PointerToRawData:r2.PointerToRawData + min(r2.SizeOfRawData, 0x10000)]
    n = min(len(b1), len(b2))
    fark = sum(1 for i in range(n) if b1[i] != b2[i])
    print(f"\n.retard0 ilk 64K: farklı bayt {fark:,}/{n:,}")
