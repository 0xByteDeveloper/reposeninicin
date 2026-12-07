#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2g: U DÖNÜŞÜMÜ — iki-işlemli bileşke araması.
Bilinen: fetched → neg → ror17 → dec → [U] → final
  U_A: 0xd8b4275d → 0xffaa50bf
  U_B: 0x270ea3fc → 0x0010d41e
Arama uzayı: tek işlem {neg,not,dec,inc,bswap,ror1..31,rol1..31,
add K,sub K,xor K,xor ebx,mul K,mul ebx} ardından tek işlem —
VEYA doğrudan tek işlem. İki örnek üzerinde EŞ ZAMANLI eşleşme aranır
(her iki pencerede aynı formül).
"""
M32 = 0xFFFFFFFF
K = 0x4fea55aa

def rol(v, n): n &= 31; return ((v << n) | (v >> (32 - n))) & M32
def ror(v, n): return rol(v, 32 - n)
def bswap(v):
    return ((v & 0xFF) << 24) | ((v & 0xFF00) << 8) | \
           ((v >> 8) & 0xFF00) | (v >> 24)

ornekler = [
    (0xd8b4275d, 0xffaa50bf, 0x104e7803),   # A
    (0x270ea3fc, 0x0010d41e, 0x1015b0db),   # B
]

def islemler(gi, ebx):
    """Tek-işlem adayları: (ad, değer) üretir."""
    yield ('neg', (-gi) & M32)
    yield ('not', (~gi) & M32)
    yield ('dec', (gi - 1) & M32)
    yield ('inc', (gi + 1) & M32)
    yield ('bswap', bswap(gi))
    for r in range(1, 32):
        yield (f'ror{r}', ror(gi, r))
    for r in range(1, 32):
        yield (f'rol{r}', rol(gi, r))
    yield ('addK', (gi + K) & M32)
    yield ('subK', (gi - K) & M32)
    yield ('xorK', gi ^ K)
    yield ('xorEBX', gi ^ ebx)
    yield ('addEBX', (gi + ebx) & M32)
    yield ('subEBX', (gi - ebx) & M32)
    yield ('mulK', (gi * K) & M32)
    yield ('mulEBX', (gi * ebx) & M32)
    yield ('mulK_hi', ((gi * K) >> 32) & M32)
    yield ('mulEBX_hi', ((gi * ebx) >> 32) & M32)
    yield ('xchg16', ((gi >> 16) | (gi << 16)) & M32)

# 1) tek işlem
print('--- tek işlem:')
for ad, gi, ci, ebx in (('A', *ornekler[0]), ('B', *ornekler[1])):
    eslesen = [a for a, v in islemler(gi, ebx) if v == ci]
    print(f'  {ad}: {eslesen if eslesen else "-"}')

# 2) iki işlem (aynı formül iki örnekte de tutmalı)
print('--- iki işlemli bileşke (iki örnekte eş zamanlı):')
(giA, ciA, eA), (giB, ciB, eB) = ornekler
bulunan = []
for ad1, v1A in islemler(giA, eA):
    # aynı ad1'in B üzerindeki değeri — islemler jeneratör olduğundan
    # B için ayrıca hesapla:
    v1B = dict(islemler(giB, eB)).get(ad1)
    if v1B is None:
        continue
    for ad2, v2A in islemler(v1A, eA):
        v2B = dict(islemler(v1B, eB)).get(ad2)
        if v2B is None:
            continue
        if v2A == ciA and v2B == ciB:
            bulunan.append(f'{ad1} → {ad2}')
if bulunan:
    for b in bulunan[:40]:
        print('  ✓', b)
else:
    print('  YOK')

# 3) üç işlem: neg → ror17 → X (X iki örnekte ortak ara sonucu vermeli)
print('--- üç işlem: neg→ror17 sonrası dec yerine diğer:')
# pipeline belki: fetched → neg → ror17 → dec → U olduğu kesin değil;
# belki fetched → neg → ror17 → [dec, U] sırası farklı. Doğrudan
# bileşke: neg→ror17 uygula, sonra iki-işlem ara:
def neg_ror17(v):
    return ror((-v) & M32, 17)
a1A, a1B = neg_ror17(0xb1424e98), neg_ror17(0xb805b1e3)
print(f'  neg→ror17(A)={a1A:08x} (dec sonrası beklenen {0xd8b4275d:08x})')
print(f'  neg→ror17(B)={a1B:08x} (dec sonrası beklenen {0x270ea3fc:08x})')
