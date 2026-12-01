#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2c: Gerçek (dejenere olmayan) segment hash'lerinin yığın okumaları.
Amaç: 197 hash'in VM tarafından OKUNDUĞU anlar → sıra + EBX karışma.
"""
import json
from collections import defaultdict
import bisect

V = '/home/z/my-project/work/v375'
M = 0xFFFFFFFF

kt = json.load(open(f'{V}/kontrol_tablosu.json'))
segs = kt['segments']
kl = json.load(open(f'{V}/mkey12_keylog.json'))
okuma = json.load(open(f'{V}/mkey12_olay_okuma.json'))

# dejenere olmayan değer → segment (raw ve final ayrı)
val2raw = {}
val2fin = {}
for i, s in enumerate(segs):
    r, f = int(s['raw'], 16), int(s['final'], 16)
    if r not in (0, 0xFFFFFFFF) and r not in val2raw:
        val2raw[r] = i
    if f not in (0, 0xFFFFFFFF) and f not in val2fin:
        val2fin[f] = i

raw_hits, fin_hits = [], []
for rec in okuma:
    v = int(rec[2], 16)
    if v in val2raw:
        raw_hits.append((int(rec[0]), int(rec[1], 16), v, int(rec[3], 16), val2raw[v]))
    elif v in val2fin:
        fin_hits.append((int(rec[0]), int(rec[1], 16), v, int(rec[3], 16), val2fin[v]))

print(f"dejenere-olmayan raw okuma: {len(raw_hits)}  (benzersiz segment: {len({h[4] for h in raw_hits})})")
print(f"dejenere-olmayan final okuma: {len(fin_hits)}  (benzersiz segment: {len({h[4] for h in fin_hits})})")

# benzersiz segment başına İLK okuma anı — sıralı liste üret
def ilk_sira(hits):
    gorus = {}
    for h in hits:
        if h[4] not in gorus:
            gorus[h[4]] = h
    return sorted(gorus.values())

for ad, hits in [('RAW', raw_hits), ('FINAL', fin_hits)]:
    sira = ilk_sira(hits)
    if not sira:
        continue
    print(f"\n=== {ad}: segment başına İLK okuma (zaman sırasına göre ilk 30) ===")
    for h in sira[:30]:
        print(f"  #{h[0]:>11,} [0x{h[1]:08x}] = 0x{h[2]:08x} @0x{h[3]:08x} → seg{h[4]}")
    insns = [h[0] for h in sira]
    print(f"  ... toplam {len(sira)} segment, aralık #{insns[0]:,}..#{insns[-1]:,}")
    # segment index sırası monoton mu?
    idxs = [h[4] for h in sira]
    mono = sum(1 for a, b in zip(idxs, idxs[1:]) if b == a + 1)
    print(f"  ardışık-artin sayısı: {mono}/{len(idxs)-1}")
    json.dump([[h[0], hex(h[1]), hex(h[2]), hex(h[3]), h[4]] for h in sira],
              open('/home/z/my-project/work/v376/v377_hash_okuma_sira.json', 'w'))

# EBX zinciriyle korelasyon: her İLK raw okumasından sonraki 3 EBX güncellemesi
kl_ins = [e[0] for e in kl]
sira = ilk_sira(raw_hits)
print(f"\n=== KORELASYON: İLK raw okuma → sonraki EBX güncellemeleri (ilk 10 segment) ===")
for h in sira[:10]:
    pos = bisect.bisect_left(kl_ins, h[0])
    sonraki = kl[pos:pos+3]
    onceki = kl[pos-1][2] if pos > 0 else None
    satir = f"  seg{h[4]:3d} okuma#{h[0]:,}: "
    for j, e in enumerate(sonraki):
        prev = kl[pos-1+j][2] if pos > 0 else 0
        satir += f"[#{e[0]:,} 0x{e[1]:08x} EBX 0x{prev:08x}→0x{e[2]:08x} X=0x{(e[2]^prev)&M:08x}] "
    print(satir)
