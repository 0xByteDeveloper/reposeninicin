#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-0b: iz3 dispatch'inden sonraki zincir — ESI (tablo değeri) ne oluyor?
0x10721d6d: movzx esi,[eax]; xor esi,ecx; and esi,0xff; mov esi,[esi*4+0x1075d7e0]
            jmp 0x105813c2   ← sabit hedef: tablo değeri burada TÜKETİLİYOR
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

for YOL, AD in (
        ('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'MOB'),
        ('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'SING')):
    pe = pefile.PE(YOL)
    BASE = pe.OPTIONAL_HEADER.ImageBase
    SEC = [(BASE + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData,
            bool(s.Characteristics & 0x60000000)) for s in pe.sections]

    def oku(va, n):
        for (b, vs, ad, ptr, rsz, ex) in SEC:
            if b <= va < b + max(vs, rsz):
                o = ptr + (va - b)
                if o < ptr + rsz:
                    return pe.__data__[o:o + n]
        return None

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print(f"\n########## {AD} ##########")

    def goster(va, once=16, sonra=48, etiket=''):
        print(f"--- 0x{va:08x} {etiket} ---")
        d = oku(va - once, once + sonra)
        if d is None:
            print('  EŞLENMEDİ')
            return
        for ins in md.disasm(d, va - once):
            isaret = ' <<<<' if ins.address == va else ''
            print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}{isaret}")
            if ins.address >= va + sonra - 8:
                break

    # iz3 tüketim zinciri
    goster(0x105813c2, etiket='(iz3 lookup sonrası jmp hedefi — ESI tüketicisi)')
