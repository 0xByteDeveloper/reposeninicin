#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2b: Segment hash'lerinin VM yuvasından (yığın) okunma + EBX'e karışma noktası.
mkey12_olay_okuma.json (yığın okuma geçmişi) × 197 segment raw/final.
"""
import json
from collections import Counter, defaultdict

V = '/home/z/my-project/work/v375'
M = 0xFFFFFFFF

kl = json.load(open(f'{V}/mkey12_keylog.json'))
kt = json.load(open(f'{V}/kontrol_tablosu.json'))
segs = kt['segments']
okuma = json.load(open(f'{V}/mkey12_olay_okuma.json'))
print(f"yığın okuma: {len(okuma)}  (ilk: {okuma[0]}, son: {okuma[-1]})")

# değer → segment indeksleri (raw ve final)
val2seg = defaultdict(list)
for i, s in enumerate(segs):
    val2seg[int(s['raw'], 16)].append(('raw', i))
    val2seg[int(s['final'], 16)].append(('final', i))

hits = []
for rec in okuma:
    # [insn, addr(hex), value(hex), eip(hex)]
    v = int(rec[2], 16)
    if v in val2seg:
        hits.append((int(rec[0]), int(rec[1], 16), v, int(rec[3], 16), val2seg[v]))

print(f"\n=== YIĞIN OKUMALARINDA SEGMENT HASH: {len(hits)} ===")
for h in hits[:40]:
    print(f"  #{h[0]:,} [0x{h[1]:08x}] = 0x{h[2]:08x} @0x{h[3]:08x} → {h[4]}")

# hash okumalarının zaman aralığı
if hits:
    ins = [h[0] for h in hits]
    print(f"\nAralık: #{min(ins):,} .. #{max(ins):,}")
    # segment sırası korunmuş mu?
    sira = [h[4][0][1] for h in hits if h[4][0][0] == 'raw']
    print(f"raw okuma sırası (ilk 40 seg idx): {sira[:40]}")
    monoton = all(sira[i] <= sira[i+1] for i in range(len(sira)-1))
    print(f"monoton mu: {monoton}")

# EBX güncellemeleriyle korelasyon: hash okumasından sonraki ilk EBX update
print(f"\n=== KORELASYON: hash okuması → sonraki EBX güncellemesi ===")
kl_ins = [e[0] for e in kl]
import bisect
for h in hits[:12]:
    pos = bisect.bisect_left(kl_ins, h[0])
    for j in range(pos, min(pos+3, len(kl))):
        e = kl[j]
        print(f"  hash#{h[0]:,}(seg{h[4][0][1]},{h[4][0][0]}) → EBX@#{e[0]:,} 0x{e[1]:08x} "
              f"EBX=0x{e[2]:08x} (önceki 0x{kl[j-1][2]:08x}, X=0x{(e[2]^kl[j-1][2])&M:08x})")
        break
