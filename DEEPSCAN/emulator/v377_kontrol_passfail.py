#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2f: mtam6_eips_log üzerinde TÜM kontrollerin PASS/FAIL analizi.

vAdd siteleri (add edx,<reg>): geçiş ⟺ EDX + <reg> == 0 (ZF=1)
 Hipotez: X, EAX'ta (v375_sentez: EDX=E[i], EAX=X_i)
X-fetch siteleri: EBP=kaynak, EBX=anahtar — F1(V,k) doğrulaması.
İkinci hash: 0x105fddf4 (setup: EAX=len, ECX=ptr), 0x1060b356 (final: EDX=raw).
Verdict: 0x1077055c (ECX, 0x5c454bb9 ile cmp).
"""
import json

V = '/home/z/my-project/work/v375'
M = 0xFFFFFFFF
recs = json.load(open(f'{V}/mtam6_eips_log.json'))

VADD = {0x1055129c: 'vAdd-a', 0x10b8f6bb: 'vAdd-b', 0x1076243e: 'vAdd-c',
        0x1056fc23: 'vAdd-d', 0x1056fc38: 'vAdd-d2'}
FETCH = {0x10be1192: 'X1', 0x105b8810: 'X2', 0x107352e4: 'X3',
         0x10741c42: 'X4', 0x10b66d03: 'X5'}

print("=== vAdd SİTELERİ: EDX + EAX == 0? (EAX hipotezi) ===")
for eip, ad in sorted(VADD.items()):
    for r in recs:
        if r[1] != eip:
            continue
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        toplam = (EAX + EDX) & M
        # alternatif: EBX veya ECX ile de dene
        t_ebx = (EBX + EDX) & M
        t_ecx = (ECX + EDX) & M
        pass_eax = 'PASS' if toplam == 0 else 'fail'
        print(f"  {ad} #{insn:>11,}: EDX={EDX:08x} EAX={EAX:08x} → {pass_eax}"
              f"  (EBX-hip: {'P' if t_ebx==0 else '-'}, ECX-hip: {'P' if t_ecx==0 else '-'})"
              f"  EBX={EBX:08x} ECX={ECX:08x}")

print("\n=== X-FETCH: EBP kaynak + EBX anahtar ===")
for eip, ad in sorted(FETCH.items()):
    for r in recs:
        if r[1] != eip:
            continue
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        kaynak = 'İMAJ' if 0x10000000 <= EBP < 0x11000000 else ('YIĞIN' if 0x2f0000 <= EBP < 0x300000 else '?')
        print(f"  {ad} #{insn:>11,}: EBP=0x{EBP:08x}({kaynak}) EBX(k)=0x{EBX:08x} "
              f"EAX={EAX:08x} ECX={ECX:08x} EDX={EDX:08x} ESI=0x{ESI:08x} EDI=0x{EDI:08x}")

print("\n=== İKİNCİ HASH + VERDICT ===")
for r in recs:
    insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    if eip == 0x105fddf4:
        print(f"  setup  #{insn:,}: EAX(len)={EAX} ({EAX:#x})  ECX(ptr)=0x{ECX:08x}  EBP=0x{EBP:08x}")
    elif eip == 0x10bca98a:
        print(f"  len-ld #{insn:,}: EAX={EAX:#x} ECX={ECX:08x}")
    elif eip == 0x1060b356:
        print(f"  FİNAL  #{insn:,}: EDX(raw)=0x{EDX:08x}  final=~raw=0x{EDX^M:08x}  EBX=0x{EBX:08x} ESI=0x{ESI:08x}")
    elif eip == 0x1077055c:
        print(f"  VERDICT #{insn:,}: ECX(cmp)=0x{ECX:08x}  sabit=0x5c454bb9  EŞİT={ECX==0x5c454bb9}  EBX=0x{EBX:08x}")
    elif eip == 0x1076bc3e or eip == 0x106df3c6:
        print(f"  TSC 0x{eip:08x} #{insn:,}: EDX:hi=0x{EDX:08x} EAX:lo=0x{EAX:08x}")
