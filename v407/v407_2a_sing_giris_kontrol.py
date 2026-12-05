#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-2a (Görev 2 statik öngörü): SING GMHA/GPA eşdeğer girişlerinin doğrulanması.

V407 önerisindeki adresler: GMHA-eş 0x10b920ba, GPA-eş 0x1058ed5a.
V406 DERSİ (Y232): MOB'da V405'in GMHA girişi 0x10b7fdf3 YANLIŞTI — gerçek
0x10b7fe01 (push ebp + 6-bayt junk sub ebp,imm32 + mov ebp,esp + sub esp,0x104).
Bu ders: SING eşdeğerlerinde de GERÇEK girişi bayt-düzeyinde bul.

Yöntem: her adayın ±64 baytını çözümle; MOB GMHA/GPA prolog imzalarıyla
karşılaştır (push ebp=0x55, mov ebp,esp=8b ec, sub esp,imm, mov edi,eax vs).
SING fn1-eş 0x10b45994 (bilinen-doğru, v406s) referans prolog olarak da kullanılır.
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
pe = pefile.PE(YOL)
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


def döküm(va, geri, ileri, etiket):
    print(f"\n--- {etiket}: 0x{va:08x} (−{geri}/+{ileri}) ---")
    d = oku(va - geri, geri + ileri)
    for ins in md.disasm(d, va - geri):
        isaret = ' <<<< ADAY' if ins.address == va else ''
        print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}{isaret}")
        if ins.address >= va + ileri - 8:
            break


# MOB referans prologları (bilinen-doğru girişler)
MOB_YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
pe_m = pefile.PE(MOB_YOL)
SEC_M = [(pe_m.OPTIONAL_HEADER.ImageBase + s.VirtualAddress, s.Misc_VirtualSize,
          s.PointerToRawData, s.SizeOfRawData) for s in pe_m.sections]


def oku_m(va, n):
    for (b, vs, ptr, rsz) in SEC_M:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return pe_m.__data__[o:o + n]
    return None


print("=== MOB referans: GMHA gerçek giriş 0x10b7fe01 ===")
for ins in md.disasm(oku_m(0x10b7fe01, 40), 0x10b7fe01):
    print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
    if ins.address > 0x10b7fe20:
        break
print("\n=== MOB referans: GPA giriş 0x107180bc ===")
for ins in md.disasm(oku_m(0x107180bc, 40), 0x107180bc):
    print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
    if ins.address > 0x107180db:
        break

# SING adayları
döküm(0x10b920ba, 32, 48, 'SING GMHA-eş ADAY')
döküm(0x1058ed5a, 32, 48, 'SING GPA-eş ADAY')
döküm(0x10b45994, 16, 40, 'SING fn1-eş (bilinen-doğru — referans)')
