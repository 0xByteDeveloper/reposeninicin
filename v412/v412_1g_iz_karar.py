#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1g: KARAR PENCERESİ YAZMAÇ İZİ ANALİZİ (v412k1_tamiz.txt).
Biçim: insn EIP EAX EBX ECX EDX ESI EDI EBP ESP (hepsi hex, başlıksız).
Amaç: M2-geçti (#128,121,357) → MessageBoxW (#128,141,565) arasındaki
KARAR dal(lar)ı: döngü-koruması (0x1076d2d6 ja) DIŞINDAKİ koşullu zıplamalar
+ bunların yazmaç bağlamı.
"""
import re
from collections import Counter

T = '/home/z/my-project/work/v393/v412k1_tamiz.txt'
iz = []
for ln in open(T):
    p = ln.split()
    if len(p) >= 10:
        iz.append((int(p[0]), int(p[1], 16), [int(x, 16) for x in p[2:10]]))
print(f'iz: {len(iz):,} talimat [{iz[0][0]:,} .. {iz[-1][0]:,}]')
print('alanlar: insn EIP EAX EBX ECX EDX ESI EDI EBP ESP')

# EIP bazlı talimat metni: ring'den al (aynı pencere)
ring = {}
for ln in open('/home/z/my-project/work/v393/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring[int(m.group(1))] = (int(m.group(2), 16), m.group(3))

# koşullu zıplamaların EIP'lerini bul (ring metinlerinden)
jcc_eip = Counter()
for n, (e, t) in ring.items():
    if re.match(r'^j(a|be|b|ae|e|ne|g|ge|l|le|s|ns|c|nc|o|no|z|nz)\b', t):
        jcc_eip[e] += 1
print('\nkoşullu-zıplama EIP dağılımı (pencere):', dict(jcc_eip.most_common(12)))

# izdeki her jcc EIP'ini yazmaçlarıyla listele (döngü-koruması hariç)
print('\n== KARAR ADAYLARI (0x1076d2d6 dışı koşullu zıplamalar, yazmaçlarla) ==')
for n, e, r in iz:
    if e in jcc_eip and e != 0x1076d2d6:
        ea, eb, ec, ed, es, ed2, ebp, esp = r
        print(f'#{n:,} 0x{e:08x}: {ring[n][1][:44]:44s} EAX={ea:08x} EBX={eb:08x} ECX={ec:08x} EDX={ed:08x} EBP={ebp:08x}')

# M2 toplamı yazımı anındaki yazmaçlar (doğrulama)
print('\n== M2 TOPLAM YAZIMI (#128,121,352-360) ==')
for n, e, r in iz:
    if 128_121_350 <= n <= 128_121_362:
        ea, eb, ec, ed, es, ed2, ebp, esp = r
        print(f'#{n:,} 0x{e:08x}: {ring.get(n, ("?","?"))[1][:44]:44s} EAX={ea:08x} EBX={eb:08x} ECX={ec:08x} EDX={ed:08x} ESI={es:08x} EDI={ed2:08x} EBP={ebp:08x}')

# MessageBoxW çağrısı öncesi son 30 talimatın yazmaçları
print('\n== MessageBoxW ÇAĞRISI (#128,141,555-565) ==')
for n, e, r in iz:
    if 128_141_550 <= n <= 128_141_565:
        ea, eb, ec, ed, es, ed2, ebp, esp = r
        print(f'#{n:,} 0x{e:08x}: {ring.get(n, ("?","?"))[1][:40]:40s} EAX={ea:08x} EBX={eb:08x} EBP={ebp:08x} ESP={esp:08x}')
