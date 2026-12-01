#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-G: Sağlam FF15 sweep (veri-baytı atlatarak) + thunk tablosu kapsamı.

MOB: 0x1010b334 (282 çağrı — Y61) doğrulanacak; SING: 0x10086320 (64) genişletilecek.
Thunk tablosu = .rdata'daki sıfır-doldurulmuş slot dizisi — boyut = slot sayısı.
"""
import struct
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)

def ff15_sweep(yol, bolum='.text'):
    pe = pefile.PE(yol); data = open(yol, 'rb').read()
    for s in pe.sections:
        if s.Name.decode(errors='replace').rstrip('\x00') == bolum:
            rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData
            break
    kod = data[roff:roff + rsz]
    va = 0x10000000 + rva
    hedefler = Counter()
    i = 0
    n = len(kod)
    while i < n - 6:
        try:
            insn = next(md.disasm(kod[i:i + 16], va + i))
        except StopIteration:
            i += 1
            continue
        if insn.mnemonic in ('call', 'jmp') and '[' in insn.op_str and 'ptr [' in insn.op_str:
            mm = insn.op_str.split('[')
            if len(mm) == 2 and mm[1].rstrip(']').startswith('0x'):
                try:
                    hedef = int(mm[1].rstrip(']'), 16)
                    hedefler[(insn.mnemonic, hedef)] += 1
                except ValueError:
                    pass
        i += insn.size if insn.size else 1
    return hedefler

def tablo_kapsami(yol, slot_va, etiket):
    """slot_va çevresindeki sıfır-dword bloğu = thunk tablosu boyutu."""
    pe = pefile.PE(yol); data = open(yol, 'rb').read()
    def rva2off(rva):
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                o = s.PointerToRawData + (rva - s.VirtualAddress)
                if o < s.PointerToRawData + s.SizeOfRawData:
                    return o
        return None
    off = rva2off(slot_va - 0x10000000)
    # geriye ve ileriye sıfır dwords
    lo = off
    while lo >= 4 and struct.unpack_from('<I', data, lo - 4)[0] == 0:
        lo -= 4
    hi = off
    while hi + 4 < len(data) and struct.unpack_from('<I', data, hi)[0] == 0:
        hi += 4
    print(f"{etiket}: slot 0x{slot_va:08x} çevresindeki sıfır-blok: "
          f"0x{0x10000000 + (lo and 0) or 0:08x}", end='')
    print(f" [0x{slot_va - (off - lo):08x} .. 0x{slot_va + (hi - off):08x}] "
          f"= {(hi - lo) // 4} dword")

MOB_UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
SING_UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'

for etiket, yol in (('MOB', MOB_UNP), ('SING', SING_UNP)):
    h = ff15_sweep(yol)
    print(f"\n===== {etiket} FF15/JMP[] hedefleri (top 20; {sum(h.values())} toplam) =====")
    for (mn, hd), c in h.most_common(20):
        print(f"  {mn:5s} [0x{hd:08x}]: {c}")
    # IAT bölgesi hedefleri ayır
    iat_h = [(k, c) for k, c in h.items() if 0x105cd000 <= k[1] < 0x105ce000 or 0x10505000 <= k[1] < 0x10506000]
    print(f"  IAT-bölgesi hedef sayısı: {len(iat_h)}")

print()
tablo_kapsami(MOB_UNP, 0x1010b334, 'MOB 0x1010b334')
tablo_kapsami(MOB_UNP, 0x1010b16c, 'MOB 0x1010b16c')
tablo_kapsami(SING_UNP, 0x10086320, 'SING 0x10086320')
