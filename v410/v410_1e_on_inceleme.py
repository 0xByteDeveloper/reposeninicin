#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1e-ön — S0/S5/S14 pencerelerinde HANGİ talimatlar çalışıyor?
V409-1f olay-grameri (xor/add/mov kalıpları) bu segmentlerde adım üretmedi.
İz (v409k1_izp_iz.json) tetik pencerelerini zaten içeriyor — talimat
dağılımına bakıp grameri genişletmek için ön-inceleme."""
import json
import struct
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((va, vsz, ro, rsz))

def va2off(va):
    rva = va - BASE
    for sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
_cache = {}
def talimat(eip):
    if eip in _cache:
        return _cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str)
        except StopIteration:
            r = None
    _cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v390/v409k1_izp_iz.json'))
kayitlar = [(int(r[0]), int(r[1], 16)) for r in iz]
print(f"iz kaydı: {len(kayitlar)} · insn {kayitlar[0][0]:,}-{kayitlar[-1][0]:,}")

# S0/S5/S14 + S3-eksik/S8-eksik pencereleri
pencereler = [
    ('S0', 400012, 406018),
    ('S5', 431862, 437543),
    ('S14', 533684, 537859),
    ('S3-tam', 416914, 420990),   # 29/64 adım var — kalan nerede?
    ('S8-tam', 448552, 451392),   # 22/40
    ('S2b-sonrası-S3-öncesi', 416841, 416913),
]
for ad, lo, hi in pencereler:
    ks = [k for k in kayitlar if lo <= k[0] <= hi]
    print(f"\n=== {ad} [#{lo:,}-#{hi:,}]: {len(ks)} iz-kaydı ===")
    if not ks:
        print('  (iz yok — tetik penceresi dışı)')
        continue
    mnem = Counter()
    for insn, eip in ks:
        t = talimat(eip)
        if t:
            mnem[f"{t[0]} {t[1]}"] += 1
    print('  en sık 18 talimat:')
    for m, n in mnem.most_common(18):
        print(f"    {n:5d}× {m}")
