#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-11: Ring'deki TÜM xor ebx (anahtar güncelleme) sitelerinin sınıflandırması.

Amaç: anahtar zincirindeki güncellemeleri dönüşüm ailesine göre grupla;
aykırı (guard/zehir adayı) siteleri bul.
"""
import re, sys
from collections import Counter

RING = '/home/z/my-project/work/v375/mtam6_olay_ring.txt'
satirlar = open(RING).read().splitlines()
print(f"satır: {len(satirlar)}")

# talimat ayrıştır: #insn 0xEIP: text
pat = re.compile(r'^#(\d+) (0x[0-9a-f]+): (.*)$')
ins = []
for s in satirlar:
    m = pat.match(s)
    if m:
        ins.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
print(f"talimat: {len(ins)}")

# xor ebx siteleri + önceki 12 talimatın bağlamı
xor_idx = [i for i, t in enumerate(ins) if t[2].startswith('xor ebx')]
print(f"xor ebx siteleri: {len(xor_idx)}")

# dönüşüm imzası çıkar: önceki 12 talimat içindeki xor-imm / add-imm / rol/ror-imm / lea-imm sabitleri
sig_kabul = Counter()
ornekler = {}
for xi in xor_idx:
    ctx = ins[max(0, xi-14):xi+1]
    sabitler = []
    tip = 'diger'
    for (_, _, t) in ctx:
        m = re.match(r'xor edx, (0x[0-9a-f]+)$', t)
        if m: sabitler.append(('xor', m.group(1)))
        m = re.match(r'add edx, (0x[0-9a-f]+)$', t)
        if m: sabitler.append(('add', m.group(1)))
        m = re.match(r'sub edx, (0x[0-9a-f]+)$', t)
        if m: sabitler.append(('sub', m.group(1)))
        m = re.match(r'lea edx, \[edx ([+-]) (0x[0-9a-f]+)\]$', t)
        if m: sabitler.append(('lea' + m.group(1), m.group(2)))
        m = re.match(r'(rol|ror) edx, (0x[0-9a-f]+|\d+)$', t)
        if m: sabitler.append((m.group(1), m.group(2)))
        if 'rdtsc' in t: tip = 'RDTSC-BAGLANTILI'
    if tip != 'RDTSC-BAGLANTILI':
        tip = 'decode:' + ','.join(f'{k}{v}' for k, v in sabitler[-4:])
    sig_kabul[tip] += 1
    if tip not in ornekler: ornekler[tip] = ins[xi][0]

print("\n=== İMZA DAĞILIMI ===")
for sig, n in sig_kabul.most_common(20):
    print(f"  {n:5d}x  ilk@#{ornekler[sig]:,}  {sig[:120]}")

# rdtsc bağlantılı olanları yazdır
print("\n=== RDTSC BĞLANTILI xor ebx SİTELERİ ===")
for xi in xor_idx:
    ctx = ins[max(0, xi-14):xi+1]
    if any('rdtsc' in t[2] for t in ctx):
        print(f"  --- @{ins[xi][0]:,} 0x{ins[xi][1]:08x} ---")
        for t in ctx[-12:]:
            print(f"    #{t[0]:,} 0x{t[1]:08x}: {t[2]}")
