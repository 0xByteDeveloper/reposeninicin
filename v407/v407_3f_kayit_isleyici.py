#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3f: 0x106ea6aa (dword,bayt) yürüyüşünün okuyucu zincirleri.
EIP çiftleri: 0x1075309d (dword okuyucu) + 0x1059f95b (bayt okuyucu) —
işledikleri talimat zincirini çözümle: kayıt neye dönüşüyor?
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
pe = pefile.PE('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll')
BASE = pe.OPTIONAL_HEADER.ImageBase
SEC = [(BASE + s.VirtualAddress, s.Misc_VirtualSize,
        s.Name.decode(errors='replace').rstrip('\x00'),
        s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
VERI = pe.__data__


def oku(va, n):
    for (b, vs, ad, ptr, rsz) in SEC:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return VERI[o:o + n]
    return None


def zincir(bas, adim=3, etiket=''):
    va = bas
    print(f"--- {etiket} 0x{va:08x} ---")
    for _ in range(adim):
        d = oku(va, 40)
        if d is None:
            print('  EŞLENMEDİ'); return
        sonraki = None
        for ins in md.disasm(d, va):
            print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
            if ins.mnemonic == 'jmp' and ins.op_str.startswith('0x'):
                sonraki = int(ins.op_str, 16)
                break
            if ins.mnemonic in ('ret', 'retf') or (ins.mnemonic.startswith('j')
                                                   and ins.mnemonic != 'jmp'):
                break
        if sonraki is None:
            return
        va = sonraki


# dword okuyucu (ilk): 0x1075309d — mov eax?/edx?, [adres]
zincir(0x1075309d, 3, 'DWORD okuyucu (kayıt 1)')
print()
# bayt okuyucu (ilk): 0x1059f95b
zincir(0x1059f95b, 3, 'BAYT okuyucu (kayıt 1)')
print()
# ikinci çift
zincir(0x1059f9be, 2, 'DWORD okuyucu 2 (0x1059f9be)')
print()
zincir(0x107044f6, 2, 'BAYT okuyucu 2 (0x107044f6)')
