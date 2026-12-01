#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — tam iz analizi: Singularity SEH handler 0x101d51a0 ne yaptı?
tam_iz_dispatch.txt: '#insn 0xaddr EAX=.. EBX=.. ECX=.. EDX=.. ESI=.. EDI=.. EBP=.. ESP=..'
"""
import re, sys
from collections import Counter

IZ = '/home/z/my-project/work/v372/tam_iz_dispatch.txt'
satirlar = []
rx = re.compile(r'#(\d+) 0x([0-9a-f]+) EAX=([0-9a-f]+) EBX=([0-9a-f]+) ECX=([0-9a-f]+) '
                r'EDX=([0-9a-f]+) ESI=([0-9a-f]+) EDI=([0-9a-f]+) EBP=([0-9a-f]+) ESP=([0-9a-f]+)')
for line in open(IZ):
    m = rx.match(line.strip())
    if m:
        n, a = int(m.group(1)), int(m.group(2), 16)
        regs = [int(m.group(i), 16) for i in range(3, 11)]  # eax,ebx,ecx,edx,esi,edi,ebp,esp
        satirlar.append((n, a, regs))

print(f"toplam iz: {len(satirlar)} talimat, aralık #{satirlar[0][0]:,}..#{satirlar[-1][0]:,}")

# 1) EIP bölge dağılımı
bolgeler = Counter()
for n, a, r in satirlar:
    if 0x101d51a0 <= a < 0x10200000:
        bolgeler['SEH-handler(.UzA0 başı)'] += 1
    elif 0x101cd000 <= a < 0x101d51a0:
        bolgeler['ikinci-handler-bölgesi(0x101cd..)'] += 1
    elif 0x10000000 <= a < 0x10000200:
        bolgeler['DOS-stub-bölgesi'] += 1
    elif 0x2f0000 <= a < 0x300000:
        bolgeler['düşük-bellek(0x2f****)'] += 1
    elif 0x10000000 <= a < 0x10c100000:
        bolgeler['imaj-diğer'] += 1
    else:
        bolgeler[f'diğer({a>>24:02x})'] += 1
for k, v in bolgeler.most_common():
    print(f"  {k}: {v}")

# 2) EIP geçişleri (bölge değişimleri)
print("\n=== EIP AKIŞI (bölge geçişleri + işleyici dönüşleri) ===")
onceki = None
for i, (n, a, r) in enumerate(satirlar):
    etiket = None
    if 0x101d51a0 <= a < 0x101d6000:
        etiket = 'HANDLER1(0x101d51a0)'
    elif 0x101cd000 <= a < 0x101d0000:
        etiket = 'HANDLER2(0x101cd..)'
    elif 0x10000000 <= a < 0x10000200:
        etiket = 'DOS-STUB'
    elif a < 0x100000:
        etiket = 'DÜŞÜK'
    if etiket != onceki:
        print(f"  #{n:,} 0x{a:08x} {etiket or 'diğer'}  EAX={r[0]:08x} ECX={r[2]:08x} "
              f"EDX={r[3]:08x} ESP={r[7]:08x}")
        onceki = etiket

# 3) HANDLER1'in ilk 60 talimatı (arg'ları nasıl okudu?)
print("\n=== HANDLER1 (0x101d51a0) İLK 60 TALİMAT ===")
say = 0
for n, a, r in satirlar:
    if 0x101d51a0 <= a < 0x101d6000 and say < 60:
        print(f"  #{n:,} 0x{a:08x} EAX={r[0]:08x} EBX={r[1]:08x} ECX={r[2]:08x} "
              f"EDX={r[3]:08x} ESI={r[4]:08x} EDI={r[5]:08x} EBP={r[6]:08x} ESP={r[7]:08x}")
        say += 1

# 4) HANDLER1'den çıkış anı (EIP başka yere) + dönüş değeri
print("\n=== HANDLER1 ÇIKIŞLARI ===")
in_h = False
for i, (n, a, r) in enumerate(satirlar):
    now = 0x101d51a0 <= a < 0x101d6000
    if in_h and not now:
        print(f"  #{n:,} ÇIKIŞ → 0x{a:08x} EAX={r[0]:08x} (önceki talimat 0x{satirlar[i-1][1]:08x})")
    if now and not in_h and i > 0:
        print(f"  #{n:,} GİRİŞ ← 0x{a:08x} EAX={r[0]:08x}")
    in_h = now
