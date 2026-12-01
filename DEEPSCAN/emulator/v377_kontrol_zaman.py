#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2g: v377a kontrol kümesi analizi — eips_log + VADDLOG + keylog korelasyonu.

Kancalı siteler: X-fetch (X1-X5), vAdd (a-d), hash (setup/final/prolog/epilog),
verdict cmp, TSC, ping-pong. Çıktı: kontrol zincirinin tam zaman çizelgesi.
"""
import json
from collections import Counter

V = '/home/z/my-project/work/v377'
M = 0xFFFFFFFF
recs = json.load(open(f'{V}/v377a_eips_log.json'))
print(f"eips_log: {len(recs)} kayıt")

ADLAR = {
    0x10be1192: 'X1-fetch', 0x105b8810: 'X2-fetch', 0x107352e4: 'X3-fetch',
    0x10741c42: 'X4-fetch', 0x10b66d03: 'X5-fetch',
    0x1055129c: 'vAdd-a', 0x10b8f6bb: 'vAdd-b', 0x1076243e: 'vAdd-c', 0x1056fc23: 'vAdd-d',
    0x1077af2f: 'pingpong-1', 0x10bb70ac: 'pingpong-2', 0x10706702: 'rdtsc-yakın',
    0x105fddf4: 'hash2-setup', 0x1060b356: 'hash2-final', 0x1077055c: 'verdict-cmp',
    0x1076bc3e: 'tsc-depo1', 0x106df3c6: 'tsc-depo2', 0x10bca98a: 'hash2-lenload',
    0x10b51143: 'hash1-prolog', 0x106141e0: 'hash1-epilog',
}

# zaman sırasına göre tüm kayıtlar
recs.sort(key=lambda r: r[0])
print("\n=== ZAMAN ÇİZELGESİ (ilk 60) ===")
for r in recs[:60]:
    insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    ad = ADLAR.get(eip, hex(eip))
    print(f"  #{insn:>11,} {ad:13s} EAX={EAX:08x} EBX={EBX:08x} ECX={ECX:08x} "
          f"EDX={EDX:08x} ESI={ESI:08x} EDI={EDI:08x} EBP={EBP:08x}")

c = Counter(ADLAR.get(r[1], hex(r[1])) for r in recs)
print("\n=== SİTE SAYILARI ===")
for ad, n in c.most_common():
    print(f"  {ad}: {n}")

# vAdd sitelerinde EDX + EAX == 0 (geçiş) kontrolü
print("\n=== vAdd GEÇİŞ ANALİZİ ===")
VADD = [0x1055129c, 0x10b8f6bb, 0x1076243e, 0x1056fc23]
for r in recs:
    if r[1] in VADD:
        insn, eip, EAX, EBX, ECX, EDX, *_ = r
        t = (EAX + EDX) & M
        print(f"  {ADLAR[eip]} #{insn:,}: EDX={EDX:08x} EAX={EAX:08x} toplam={t:08x} "
              f"{'PASS(ZF=1)' if t == 0 else 'fail'}  EBX={EBX:08x} ECX={ECX:08x}")
