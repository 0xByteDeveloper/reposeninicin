#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1e — S0/S5/S14 lehçelerinin elle okunması: ilk tetik penceresinin
tam dökümü (talimat + yazmaçlar) → adım-gramerinin segment-segment türetilmesi."""
import json
import struct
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
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]

REGS = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')

def dokum(bas_insn, n=52, etiket=''):
    print(f"\n=== {etiket} @#{bas_insn:,} — ilk {n} talimat ===")
    ks = [k for k in kayitlar if bas_insn <= k[0] < bas_insn + 10_000][:n]
    for k in ks:
        insn, eip = k[0], k[1]
        t = talimat(eip)
        ts = f"{t[0]} {t[1]}" if t else '???'
        regs = ' '.join(f"{r}={k[i+2]:08x}" for i, r in enumerate(REGS))
        print(f"  #{insn:,} 0x{eip:08x} {ts:<30} {regs}")

# S0 ilk tetik (#400,012 — dword okuma 0x105732af) + ilk bayt tetiki (#400,037)
dokum(400012, 46, 'S0 tetik-1 (dword okuma)')
dokum(400037, 46, 'S0 tetik-2 (bayt okuma)')
# S5 ilk tetik
dokum(431862, 46, 'S5 tetik-1')
# S14 ilk tetik
dokum(533684, 46, 'S14 tetik-1')
