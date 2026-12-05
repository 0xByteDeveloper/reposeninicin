#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-0c: iz3 zincirini takip et — anahtar-mutasyon kanunu + handler seçimi.
Bulgu: 0x105813c2: shr ecx,8; xor ecx,esi; inc eax; xor ecx,0x23824eda (=TABLO[0]!); dec edx; jmp 0x106141d9
Sorular: (1) 0x23824eda = tablo 0x1075d7e0'nun ilk dword'u — YAPI KANUNU mu (her tüketicide
tablo[0])? (2) zincir sonraki chunk'larda ne yapıyor — handler seçimi nerede?
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
pe = pefile.PE(YOL)
BASE = pe.OPTIONAL_HEADER.ImageBase
SEC = [(BASE + s.VirtualAddress, s.Misc_VirtualSize,
        s.Name.decode(errors='replace').rstrip('\x00'),
        s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]


def oku(va, n):
    for (b, vs, ad, ptr, rsz) in SEC:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return pe.__data__[o:o + n]
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
JUNK = {'clc', 'stc', 'cmc', 'cld', 'std', 'nop', 'pushf', 'popf', 'wait'}


def zincir(bas, adim, etiket):
    """jmp zincirini adım adım yürü; her chunk'ı yaz."""
    va = bas
    gorulen = set()
    print(f"=== {etiket}: 0x{bas:08x}'den {adim} chunk ===")
    for _ in range(adim):
        if va in gorulen or va == 0:
            print(f"  (0x{va:08x} döngü/son)")
            break
        gorulen.add(va)
        d = oku(va, 40)
        if d is None:
            print(f"  0x{va:08x}: EŞLENMEDİ")
            break
        sonraki = None
        satirlar = []
        for ins in md.disasm(d, va):
            satirlar.append(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
            if ins.mnemonic == 'jmp' and ins.op_str.startswith('0x'):
                sonraki = int(ins.op_str, 16)
                break
            if ins.mnemonic in ('ret', 'retf', 'jmp', 'call'):
                break
        print('\n'.join(satirlar))
        if sonraki is None:
            print("  (düz zincir kesildi — dallanma/son)")
            break
        va = sonraki


zincir(0x105813c2, 6, 'iz3 tüketicisi (ESI=tablo değeri, ECX=anahtar)')
print()
zincir(0x10721d6d, 3, 'iz3 fetch chunk (referans)')
