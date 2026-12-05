#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1b: sınıflanamayan sitelerin bağlam dökümü — chunk biçim çeşitliliği.
MOB'da 8b 34 b5 alt-kümesi (V406'nın 101'i) + diğer kodlamaların örnekleri.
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


YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
base, sec, veri = pe_yukle(YOL)


def döküm(va, geri=56, ileri=24, etiket=''):
    o = va2off(va - geri, sec)
    if o is None:
        print(f"  0x{va:08x}: EŞLENMEDİ")
        return
    print(f"--- 0x{va:08x} {etiket} ---")
    for ins in md.disasm(veri[o:o + geri + ileri], va - geri):
        isaret = ' <<<<' if ins.address == va else ''
        print(f"  0x{ins.address:08x}: {ins.mnemonic:10s} {ins.op_str}{isaret}")
        if ins.address >= va + ileri - 6:
            break


# bilinen iz1 ve iz2 siteleri
for ad, hedef in (('iz1 (EDX)', '0x10780a9c'), ('iz2 (ECX)', '0x10b46d28')):
    for s in H['MOB']['siteler']:
        if s['tablo'] == hedef:
            döküm(int(s['va'], 16), etiket=f"{ad} kullanımı")
            print()
            break

# sınıflanamamış örnekler (çeşitlilik için ilk 6)
orn = [s for s in H['MOB']['siteler'] if s['tip'] == 'diger'
       and s['tablo_uniq'] == 256][:6]
for s in orn:
    döküm(int(s['va'], 16), etiket=f"sınıfsız örn (tbl={s['tablo']})")
    print()
