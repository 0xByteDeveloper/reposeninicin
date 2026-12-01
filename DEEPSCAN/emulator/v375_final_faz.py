#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-6: FINAL FAZ analizi — karar tüketicisi avı (run_olay_ring.txt, #128.02M-128.14M).
Hedefler:
  1. rep movsb / string çözme döngüsü (corrupted yolunun inşası)
  2. Bu inşaya giden İLK dal (karar dalı) — izde geriye doğru ilk büyük çatal
  3. Karar dalından önceki karşılaştırma (verdict cmp/test)
"""
import re
from collections import Counter

IZ = '/home/z/my-project/work/v375/run_olay_ring.txt'
lines = open(IZ).read().splitlines()
# format: #insn 0xEIP: mnemonic op_str
kayit = []
for ln in lines[2:]:
    m = re.match(r'#(\d+) 0x([0-9a-f]+): (.*)', ln)
    if m:
        kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
print(f"iz: {len(kayit)} talimat  #{kayit[0][0]:,} → #{kayit[-1][0]:,}")

# 1) özel talimatlar: rep movsb, memcpy benzeri, xor döngüleri, call'lar
ozel = []
for i, (n, e, t) in enumerate(kayit):
    if ('rep ' in t or t.startswith('stos') or t.startswith('lodsb') or
            t.startswith('call') or t.startswith('int ') or 'rdtsc' in t):
        ozel.append((i, n, e, t))
print(f"\n=== ÖZEL TALİMATLAR ({len(ozel)}) ===")
for i, n, e, t in ozel[:60]:
    print(f"  [{i}] #{n:,} 0x{e:08x}: {t}")

# 2) en çok tekrar eden EIP'ler (döngü gövdeleri)
c = Counter(e for _, e, _ in kayit)
print(f"\n=== EN SICAK 15 EIP (döngü gövdeleri) ===")
for e, n in c.most_common(15):
    ilk = min(i for i, (_, ee, _) in enumerate(kayit) if ee == e)
    print(f"  0x{e:08x}: {n}× — ilk görülme [{ilk}] #{kayit[ilk][0]:,}: {kayit[ilk][2]}")

# 3) MessageBoxW çağrısı öncesi (iz sonuna 200 talimat kalası)
print(f"\n=== SON 60 TALİMAT (mesaj çağrısına giden) ===")
for i, n, e, t in kayit[-60:]:
    print(f"  [{i}] #{n:,} 0x{e:08x}: {t}")
