#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1f: kapanış analizi — (a) SING'in master'a uymayan 2 tablosu ne?
(b) MOB'un 7 's-kutusu-baska' sitesi ne? (c) bölüm dağılımı + final sayılar.
"""
import json
import struct
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
H = json.load(open('/home/z/my-project/download/v407_tablo_haritasi.json'))
M = json.load(open('/home/z/my-project/download/v407_master_skutusu.json'))
CRC = [int(v, 16) for v in M['mob_master']]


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


def tablo(sec, veri, va):
    o = va2off(int(va, 16), sec)
    return list(struct.unpack_from('<256I', veri, o))


def norm(t):
    s0 = t[0]
    return [v ^ s0 for v in t]


# (a) SING'in uymayan 2 tablosu
print("=== SING: master'a uymayan veri-load tabloları ===")
for s in H['SING']:
    if s['tip'] == 'veri-load' and s['tablo_uniq'] == 256:
        t = tablo(SS, SV, s['tablo'])
        if norm(t) != CRC:
            print(f"  site 0x{s['va'][2:]} tablo {s['tablo']} uniq={s['tablo_uniq']}")
            n = norm(t)
            eslesen = sum(1 for a, b in zip(n, CRC) if a == b)
            print(f"    normalize sonrası CRC32 ile eşleşen: {eslesen}/256")
            print(f"    ilk 8: {[hex(v) for v in t[:8]]}")

# (b) MOB s-kutusu-baska siteleri
print("\n=== MOB: s-kutusu-baska siteleri (fetch var, shr8+xor tüketicisi yok) ===")
for s in [x for x in H['MOB'] if x['tip'] == 's-kutusu-baska'][:7]:
    print(f"  0x{s['va'][2:]} tbl={s['tablo']} anahtar={s['anahtar']} "
          f"S0={s['s0_kanunu']}")
    va = int(s['va'], 16)
    o = va2off(va - 24, MS)
    for ins in md.disasm(MV[o:o + 64], va - 24):
        print(f"    0x{ins.address:08x}: {ins.mnemonic:8s} {ins.op_str}")
        if ins.address > va + 28:
            break

# (c) final sayılar
print("\n=== FİNAL SAYILAR ===")
for ad in ('MOB', 'SING'):
    siteler = H[ad]
    crc_aile = [s for s in siteler if s['tip'] in ('hash-dongusu', 's-kutusu-baska')
                or (s['tip'] == 'veri-load' and s['tablo_uniq'] == 256)]
    print(f"{ad}: ham={len(siteler)} · CRC-ailesi={len(crc_aile)} · "
          f"farklı tablo={len(set(s['tablo'] for s in crc_aile))}")
    print(f"   CRC-ailesi bölümler: {dict(Counter(s['bolum'] for s in crc_aile))}")
    print(f"   anahtar yazmaç: {dict(Counter(s['anahtar'] for s in crc_aile if s['anahtar']))}")
    print(f"   imleç yazmaç: {dict(Counter(s['imlec'] for s in crc_aile if s['imlec']))}")
    print(f"   S[0]-kanunu (görünür): "
          f"{sum(1 for s in crc_aile if s['s0_kanunu'])}/"
          f"{sum(1 for s in crc_aile if s['s0_kanunu'] is not None)}")
    # kodlama dağılımı
    print(f"   kodlama (hedef,indek): "
          f"{dict(Counter((s['hedef'], s['indeks']) for s in crc_aile))}")

# MOB'da uniq<256 tablolar (gerçek veri tabloları)
print("\n=== MOB: uniq<256 (gerçek veri/switch tabloları) ===")
for s in [x for x in H['MOB'] if x['tablo_uniq'] < 256 and x['tip'] == 'veri-load']:
    print(f"  0x{s['va'][2:]} tbl={s['tablo']} uniq={s['tablo_uniq']} bolum={s['bolum']}")
