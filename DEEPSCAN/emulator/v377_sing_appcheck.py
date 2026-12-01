#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-3a: SING uygulama-check hash algoritması — spiv1 kdf_reads analizi.
Format: [insn, addr, value, eip] (int'ler). Bölge: 0x1035f07a-0x1036c590 (.UzA0).
"""
import json
from collections import Counter, defaultdict
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
BASE = 0x10000000
R_LO, R_HI = 0x1035f07a, 0x1036c590

kr = json.load(open('/home/z/my-project/work/v376/spiv1_kdf_reads.json'))
print(f"toplam imaj okuma: {len(kr):,}  insn #{kr[0][0]:,}..#{kr[-1][0]:,}")

bolge = [r for r in kr if R_LO <= r[1] <= R_HI]
print(f"hash bölgesi okuması: {len(bolge):,}")
addrs = [r[1] for r in bolge]
print(f"benzersiz adres: {len(set(addrs)):,}  (aralık {hex(min(addrs))}..{hex(max(addrs))})")
sirali_artan = sum(1 for a, b in zip(addrs, addrs[1:]) if b > a)
print(f"artan adım oranı: {sirali_artan}/{len(addrs)-1}")
ad = Counter(addrs)
print(f"en sık: {[(hex(a), c) for a, c in ad.most_common(5)]}")

eips = Counter(r[3] for r in bolge)
print(f"\nbölgeyi okuyan EIP: {len(eips)}; top-10: {[(hex(a), b) for a, b in eips.most_common(10)]}")

# bölge DIŞI okumalar — sabit tablo / beklenen değer
dis = [r for r in kr if not (R_LO <= r[1] <= R_HI)]
print(f"\nbölge dışı: {len(dis):,}")
da = Counter(r[1] for r in dis)
print(f"bölge dışı adres top-12: {[(hex(a), b) for a, b in da.most_common(12)]}")
de = Counter(r[3] for r in dis)
print(f"bölge dışı EIP top-8: {[(hex(a), b) for a, b in de.most_common(8)]}")

# değer analizi: hash bölgesi baytları zaten imajda — okunan DEĞERLER imajla aynı mı?
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
uyus = 0
for r in bolge[:2000]:
    off = rva2off(r[1] - BASE)
    if off is None: continue
    import struct
    v = struct.unpack_from('<I', data, off)[0]
    if v == r[2]: uyus += 1
print(f"\nokunan değer == UNPACKED imaj dword'u: {uyus}/2000 (bölge statik-deşifre ise ~hepsi)")

# disassembly
md = Cs(CS_ARCH_X86, CS_MODE_32)
print("\n=== OKUYUCU EIP DİSASSEMBLY ===")
for e, c in list(eips.most_common(4)) + list(de.most_common(2)):
    off = rva2off(e - BASE)
    if off is None:
        print(f"0x{e:08x}: imajda yok"); continue
    ins = list(md.disasm(data[off:off+44], e))
    print(f"\n--- 0x{e:08x} ({c} okuma) ---")
    for t in ins[:9]:
        print(f"  0x{t.address:08x}: {t.mnemonic:8s} {t.op_str}")
