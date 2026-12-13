#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 14 — SKHYNIXP31M2 çıpa doğrulaması + donanım bölgesi çözümü."""
import struct
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x800000]

def sv_at(va, n):
    r = va - DATA_VA
    if r < 0 or r + n > len(dd):
        return []
    return [dd[r+i] ^ CYCLE[(va+i) % 8] for i in range(n)]

sv = sv_at(0x105b2d08, 12)
print(f"SKHYNIXP31M2 svals: {[hex(x) for x in sv]}")
S, Sr = {}, {}
for ch, s in zip('SKHYNIXP31M2', sv):
    S[ch] = s; Sr[s] = ch
for ch, s in [('%',0x16),('s',0x34),(',',0x32),(' ',0x33),('.',0x10),('0',0x0b),('f',0x37),('p',0x24),('x',0x03)]:
    if ch not in S and s not in Sr:
        S[ch] = s; Sr[s] = ch

def coz(seg):
    return ''.join(Sr[s] if s in Sr else '□' for s in seg)

print("\n=== 0x105b2000-0x105b3000 (SKHYNIXP31M2 civarı) ===")
seg_bas = None
for k in range(0x105b2000, 0x105b3000):
    s = dd[k-DATA_VA] ^ CYCLE[k % 8]
    if s != 0 and seg_bas is None:
        seg_bas = k
    elif s == 0 and seg_bas is not None:
        if k - seg_bas >= 3:
            print(f"  {hex(seg_bas)}: {coz(sv_at(seg_bas, k-seg_bas))!r}")
        seg_bas = None

print("\n=== 0x10699600-0x10699a00 (fcmovnbe civarı) ===")
seg_bas = None
for k in range(0x10699600, 0x10699a00):
    s = dd[k-DATA_VA] ^ CYCLE[k % 8]
    if s != 0 and seg_bas is None:
        seg_bas = k
    elif s == 0 and seg_bas is not None:
        if k - seg_bas >= 3:
            print(f"  {hex(seg_bas)}: {coz(sv_at(seg_bas, k-seg_bas))!r}")
        seg_bas = None
