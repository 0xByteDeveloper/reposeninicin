#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 16 — MENÜ STRİNG ÇIPALARI: .rdata menü stringlerinin desenlerini
tablo havuzlarındaki VA-decode segmentlerde ara (tüm .data, desen-öncelikli)."""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x800000]
N = len(dd)

# segmentler (uzun olanlar: >=8, <=64)
segler = []
cur = None
for r in range(N):
    va = DATA_VA + r
    sv = dd[r] ^ CYCLE[va % 8]
    if sv != 0:
        if cur is None: cur = r
    else:
        if cur is not None:
            if 8 <= r - cur <= 64:
                segler.append((DATA_VA + cur, [dd[k] ^ CYCLE[(DATA_VA+k)%8] for k in range(cur, r)]))
            cur = None
print(f"segment (8-64 char): {len(segler)}")

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

# .rdata'daki ÇOK ayırt edici stringler (>=2 tekrar çifti)
rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = [w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{8,64}', rdata)) if not KOD(w)]
ayirt = []
for w in SOZ:
    d = desen(w)
    tekrar = len(w) - len(set(w))
    if tekrar >= 3 or len(w) >= 14:
        ayirt.append(w)
print(f"ayırt edici crib: {len(ayirt)}")

# tohum (doğrulanmış %s, %.0fpx)
S, Sr = {}, {}
for ch, s in [('%',0x16),('s',0x34),(',',0x32),(' ',0x33),('.',0x10),('0',0x0b),('f',0x37),('p',0x24),('x',0x03)]:
    S[ord(ch)] = s; Sr[s] = ord(ch)

def tutarli(w, seg):
    for c, s in zip(w, seg):
        if ord(c) in S and S[ord(c)] != s: return False
        if s in Sr and Sr[s] != ord(c): return False
    return True

# her crib için: desen eşleşen segmentler (S-tutarlı olanlar rapor)
print("\n=== DESEN + S-TUTARLI EŞLEŞMELER ===")
bulunan = defaultdict(list)
for va, seg in segler:
    ds = desen(seg)
    for w in ayirt:
        if len(w) != len(seg): continue
        if desen(w) != ds: continue
        if tutarli(w, seg):
            bulunan[w].append((va, seg))
for w in sorted(bulunan, key=lambda w: -len(bulunan[w])):
    va, seg = bulunan[w][0]
    yeni = sum(1 for c in w if ord(c) not in S)
    print(f"  {w!r} ×{len(bulunan[w])} @ {hex(va)} yeni={yeni}")

print(f"\nbulunan crib: {len(bulunan)}")
json.dump({w: [[hex(va), seg] for va, seg in v] for w, v in bulunan.items()},
          open('/home/z/my-project/scripts/v488_16_bulunan.json','w'))
