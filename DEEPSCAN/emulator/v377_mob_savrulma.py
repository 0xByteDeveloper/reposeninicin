#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-4: MOB ana-init (pivot 0x10009cb0, mpiv2) savrulma noktası analizi.

Ring: son 120k EIP. Hedef: .text/.retard → .rdata geçişinin ilk anı,
son MEŞRU talimat (dolaylı atlamayı yapan), ve hangi yazmaç/değer yüzünden.
"""
import json

RING = '/home/z/my-project/work/v376/mpiv2_olay_ring.txt'
BASE = 0x10000000

# 1) bölge sınıflandırıcı (UNPACKED bölüm tablosuna göre)
# .text 0x1000-0x10aa21 | .rdata 0x10b000-0x132642 | .data 0x133000-0x153734
# .retard0 0x154000-0x54fe0d | .retard1 0x550000-0xc00320 | .reloc/.rsrc sonrası
def bolge(va):
    rva = va - BASE
    if 0x1000 <= rva < 0x10aa21: return '.text'
    if 0x10b000 <= rva < 0x132642: return '.rdata'
    if 0x133000 <= rva < 0x153734: return '.data'
    if 0x154000 <= rva < 0x54fe0d: return '.retard0'
    if 0x550000 <= rva < 0xc00320: return '.retard1'
    if 0x2f0000 <= rva < 0x300000: return 'STACK'
    if rva >= 0xc01000: return '.reloc/.rsrc'
    if va >= 0x7ffe0000: return 'NT/LDR'
    return f'?(0x{va:08x})'

eipler = []
import re
pat = re.compile(r'^#(\d+) 0x([0-9a-f]+):')
with open(RING) as f:
    for line in f:
        m = pat.match(line)
        if m:
            eipler.append((int(m.group(1)), int(m.group(2), 16)))

print(f"ring: {len(eipler)} EIP, #{eipler[0][0]:,}..#{eipler[-1][0]:,}")

# 2) bölge dağılımı
from collections import Counter
c = Counter(bolge(e) for _, e in eipler)
print("bölge dağılımı:", dict(c.most_common()))

# 3) .rdata'ya İLK geçiş (savrulma anı)
ilk_rdata = None
for i, (n, e) in enumerate(eipler):
    if bolge(e) == '.rdata':
        ilk_rdata = i
        break
if ilk_rdata is not None:
    print(f"\n=== İLK .rdata EIP: index {ilk_rdata} #{eipler[ilk_rdata][0]:,} @0x{eipler[ilk_rdata][1]:08x} ===")
    print("öncesindeki 20 talimat (son meşru bağlam):")
    for n, e in eipler[max(0, ilk_rdata-20):ilk_rdata+3]:
        print(f"  #{n:,} 0x{e:08x} [{bolge(e)}]")
else:
    print(".rdata'ya geçiş ring'de yok — savrulma daha erken olmuş")

# 4) ring başında hangi bölgedeydik — ana-init'in izlediği yol
print("\n=== RING BAŞI (pivot sonrası ilk 30) ===")
for n, e in eipler[:30]:
    print(f"  #{n:,} 0x{e:08x} [{bolge(e)}]")

# 5) .rdata sonrası geri dönüş var mı? (text'e dönüp dönmediği)
gecisler = []
onceki = None
for n, e in eipler:
    b = bolge(e)
    if onceki and b != onceki:
        gecisler.append((n, onceki, b, e))
    onceki = b
print(f"\nbölge geçişi sayısı: {len(gecisler)}; ilk 15:")
for n, a, b, e in gecisler[:15]:
    print(f"  #{n:,}: {a} → {b} (@0x{e:08x})")
print("son 5:")
for n, a, b, e in gecisler[-5:]:
    print(f"  #{n:,}: {a} → {b} (@0x{e:08x})")

# 6) savrulma anındaki TEKİL EIP'ler (son meşru talimat = atlama emri)
if ilk_rdata:
    print("\n=== SAVRULMA ÖNCESİ SON 60 TALIMATIN BENZERSİZ EIP'leri ===")
    uniq = []
    seen = set()
    for n, e in eipler[max(0, ilk_rdata-200):ilk_rdata]:
        if e not in seen:
            seen.add(e); uniq.append((n, e))
    for n, e in uniq[-25:]:
        print(f"  #{n:,} 0x{e:08x} [{bolge(e)}]")
