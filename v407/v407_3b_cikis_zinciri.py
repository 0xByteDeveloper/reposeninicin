#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3b: CRC döngüsünün ÇIKIŞ zinciri + dış sürücü — bölge listesi yapısı.
Bilinen: çıkış 0x106141df: pop esi; not ecx; ...; mov [ebp],ecx; mov edx,[edi];
add edi,4; ... → DIŞ döngü çok-bölgeli mi? EDI tanımlayıcı tablosu ne?
Ayrıca girişin kardeş dalları (0x10b51167/0x10b511aa/0x10b511b7).
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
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


def chunk_yaz(va, etiket='', derinlik=1):
    """bir chunk'ı yaz: jmp/jcc'e kadar; jmp hedefini de takip et (derinlik)."""
    for d in range(derinlik):
        d8 = oku(va, 48)
        if d8 is None:
            print(f"  0x{va:08x}: EŞLENMEDİ")
            return None
        print(f"--- 0x{va:08x} {etiket} ---")
        sonraki = None
        for ins in md.disasm(d8, va):
            print(f"  0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
            if ins.mnemonic == 'jmp' and ins.op_str.startswith('0x'):
                sonraki = int(ins.op_str, 16)
                break
            if ins.mnemonic in ('ret', 'retf') or ins.mnemonic.startswith('j'):
                # koşullu dal — hedefi not et, akış durur
                if ins.op_str.startswith('0x'):
                    print(f"        ↳ koşullu: 0x{ins.op_str}")
                break
        if sonraki is None:
            return None
        va = sonraki
        etiket = '(devam)'
    return va


print("=========== ÇIKIŞ ZİNCİRİ (0x106141df'ten itibaren) ===========")
chunk_yaz(0x106141df, 'CRC çıkışı — sonuç [ebp], sonraki tanımlayıcı [edi]', 4)

print("\n=========== GİRİŞ KARDEŞ DALLARI ===========")
for hedef, ad in ((0x10b51167, 'jb hedefi'), (0x10b511aa, 'jg hedefi'),
                  (0x10b511b7, 'ja hedefi')):
    chunk_yaz(hedef, ad, 2)
    print()

print("=========== GİRİŞE KİM GELİYOR? (0x10b51120-0x10b51150'ye atlayanlar) ===========")
import struct
HEDEF_LO, HEDEF_HI = 0x10b51120, 0x10b51150
for (b, vs, ad, ptr, rsz) in SEC:
    if ad not in ('.retard0', '.retard1', '.text'):
        continue
    for i in range(ptr, ptr + rsz - 5):
        op = VERI[i]
        if op in (0xe9, 0xe8):
            rel = struct.unpack_from('<i', VERI, i + 1)[0]
            va_src = None
            for (b2, vs2, ad2, ptr2, rsz2) in SEC:
                if ptr2 <= i < ptr2 + rsz2:
                    va_src = b2 + (i - ptr2)
                    break
            if va_src and HEDEF_LO <= va_src + 5 + rel <= HEDEF_HI:
                print(f"  0x{va_src:08x} ({ad}) {'jmp' if op == 0xe9 else 'call'} "
                      f"→ 0x{va_src + 5 + rel:08x}")
