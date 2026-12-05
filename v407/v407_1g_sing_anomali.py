#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1g: SING'in CRC-olmayan 256-tekil tablosu 0x1097fc8a (2 site) ne?
Ayrıca MOB .text CRC site (var mı?) ve SING .text CRC sitesi nereye düşüyor?
"""
import json
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
H = json.load(open('/home/z/my-project/download/v407_tablo_haritasi.json'))


def pe_yukle(yol):
    pe = pefile.PE(yol)
    base = pe.OPTIONAL_HEADER.ImageBase
    sec = [(base + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
    return base, sec, pe.__data__


def va2off(va, sec):
    for (b, vs, ad, ptr, rsz) in sec:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


SB, SS, SV = pe_yukle('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll')
MB, MS, MV = pe_yukle('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll')

print("=== SING 0x1097fc8a kullanan siteler ===")
for s in H['SING']:
    if s['tablo'] == '0x1097fc8a':
        va = int(s['va'], 16)
        print(f"site 0x{va:08x} ({s['bolum']}) tip={s['tip']}")
        o = va2off(va - 32, SS)
        for ins in md.disasm(SV[o:o + 72], va - 32):
            isaret = ' <<<<' if ins.address == va else ''
            print(f"  0x{ins.address:08x}: {ins.mnemonic:10s} {ins.op_str}{isaret}")
            if ins.address > va + 30:
                break
        print()

print("=== SING .text içindeki CRC-ailesi sitesi ===")
for s in H['SING']:
    if s['tip'] in ('hash-dongusu', 's-kutusu-baska') and s['bolum'] == '.text':
        va = int(s['va'], 16)
        print(f"site 0x{va:08x} tablo={s['tablo']} anahtar={s['anahtar']}")
        o = va2off(va - 24, SS)
        for ins in md.disasm(SV[o:o + 56], va - 24):
            isaret = ' <<<<' if ins.address == va else ''
            print(f"  0x{ins.address:08x}: {ins.mnemonic:10s} {ins.op_str}{isaret}")
            if ins.address > va + 24:
                break

print("\n=== MOB: .text içinde hash-dongusu var mı? ===")
mob_text = [s for s in H['MOB'] if s['tip'] == 'hash-dongusu' and s['bolum'] == '.text']
print(f"sayı: {len(mob_text)}")
for s in mob_text[:3]:
    va = int(s['va'], 16)
    print(f"site 0x{va:08x} tablo={s['tablo']} anahtar={s['anahtar']}")
    o = va2off(va - 24, MS)
    for ins in md.disasm(MV[o:o + 56], va - 24):
        isaret = ' <<<<' if ins.address == va else ''
        print(f"  0x{ins.address:08x}: {ins.mnemonic:10s} {ins.op_str}{isaret}")
        if ins.address > va + 24:
            break
