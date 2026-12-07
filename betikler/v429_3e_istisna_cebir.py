#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2f: İSTİSNA VARYANTI ÇÖZÜMÜ — somut değerlerle cebir bataryası.
İstisna-A (#139765836): fetched=0xb1424e98 → 0x4ebdb168 (neg) → 0xd8b4275e
  → 0xd8b4275d (dec) → 0xffaa50bf (final). EBX_pre=0x104e7803.
İstisna-B (#139765979): fetched=0xb805b1e3 → 0x47fa4e1d (neg) → 0x270ea3fd
  → 0x270ea3fc (dec) → 0x0010d41e (final). EBX_pre=0x1015b0db.
Bilinmeyen iki dönüşüm:
  T_A: 0x4ebdb168 → 0xd8b4275e   (neg sonrası, dec öncesi)
  T_B: 0x47fa4e1d → 0x270ea3fd
  U_A: 0xd8b4275d → 0xffaa50bf   (dec sonrası → final)
  U_B: 0x270ea3fc → 0x0010d41e
Batarya: rotasyonlar, kaydırmalar, çarpımlar (K, EBX, 2,3,5,7...),
xor'lar, bswap, imul bileşkeleri.
"""
M32 = 0xFFFFFFFF
K = 0x4fea55aa

def rol(v, n): n &= 31; return ((v << n) | (v >> (32-n))) & M32
def ror(v, n): return rol(v, 32-n)

TA_girdi, TA_cikti = 0x4ebdb168, 0xd8b4275e
TB_girdi, TB_cikti = 0x47fa4e1d, 0x270ea3fd
UA_girdi, UA_cikti = 0xd8b4275d, 0xffaa50bf
UB_girdi, UB_cikti = 0x270ea3fc, 0x0010d41e
EBX_A, EBX_B = 0x104e7803, 0x1015b0db

def bswap(v):
    return ((v & 0xFF) << 24) | ((v & 0xFF00) << 8) | \
           ((v >> 8) & 0xFF00) | (v >> 24)

print('--- T dönüşümü (neg→?→dec):')
for ad, gi, ci in (('T_A', TA_girdi, TA_cikti), ('T_B', TB_girdi, TB_cikti)):
    print(f'{ad}: {gi:08x} → {ci:08x}')
    bulundular = []
    # rotasyon + kaydırma bileşkeleri
    for r in range(32):
        for s in range(32):
            if rol(gi, r) >> s == ci: bulundular.append(f'rol{r}>>{s}')
            if ror(gi, r) >> s == ci: bulundular.append(f'ror{r}>>{s}')
            if (rol(gi, r) ^ (ci << s) & M32) == 0: pass
    # 16-bit swap ailesi
    if bswap(gi) == ci: bulundular.append('bswap')
    if ((gi >> 16) | (gi << 16)) & M32 == ci: bulundular.append('ror16/rol16')
    if ((gi >> 16) | (gi << 16)) & M32 >> 1 == ci: bulundular.append('rol16>>1')
    for ad2 in ('shr1', 'shl1'):
        pass
    if gi >> 1 == ci: bulundular.append('shr1')
    if (gi << 1) & M32 == ci: bulundular.append('shl1')
    # ror16+shr1 tarzı: yarı-değiş + kaydırma
    v = ((gi >> 16) | (gi << 16)) & M32
    if v >> 1 == ci: bulundular.append('ror16+shr1')
    if (v >> 1) | ((gi & 1) << 31) == ci: bulundular.append('ror16+ror1')
    if rol(gi, 17) == ci: bulundular.append('rol17(=ror15)')
    if rol(gi, 31) == ci: bulundular.append('rol31(=ror1)')
    if rol(gi, 15) == ci: bulundular.append('rol15')
    if ror(gi, 17) == ci: bulundular.append('ror17')
    print('  eşleşme:', bulundular if bulundular else 'YOK — çarpım/xor bataryası:')

    # çarpım bataryası
    carpanlar = [2, 3, 5, 7, 11, 13, 0x10, 0x27, 0xFF, K, 0xFFFF,
                 EBX_A, EBX_B, gi, ci]
    for c in carpanlar:
        if (gi * c) & M32 == ci:
            print(f'  ÇARPIM: {gi:08x} × {c:#x} = {ci:08x} ✓')
        if (ci * c) & M32 == gi:
            print(f'  ÇARPIM-ters: {ci:08x} × {c:#x} = {gi:08x} ✓')

print()
print('--- U dönüşümü (dec→final):')
for ad, gi, ci, ebx in (('U_A', UA_girdi, UA_cikti, EBX_A),
                          ('U_B', UB_girdi, UB_cikti, EBX_B)):
    print(f'{ad}: {gi:08x} → {ci:08x} (EBX={ebx:08x})')
    for r in range(32):
        if rol(gi, r) == ci: print(f'  rol{r} ✓')
        if ror(gi, r) == ci: print(f'  ror{r} ✓')
    if bswap(gi) == ci: print('  bswap ✓')
    if gi ^ ebx == ci: print('  xor ebx ✓')
    if gi ^ K == ci: print('  xor K ✓')
    if (gi + K) & M32 == ci: print('  add K ✓')
    if (gi - K) & M32 == ci: print('  sub K ✓')
    if (gi * K) & M32 == ci: print('  imul K ✓')
    if (gi * ebx) & M32 == ci: print('  imul ebx ✓')
    # 16-bit çarpım (ax×?) düşük/orta
    for c in (K, ebx, 0x4fea, 0x55aa):
        if (gi * c) & 0xFFFFFFFF == ci: print(f'  imul {c:#x} ✓')
    # yüksek yarılar
    if (gi >> 16) * (ebx & 0xFFFF) & M32 == ci: print('  hi×lo ✓')
    if ((gi & 0xFFFF) * (ebx >> 16)) & M32 == ci: print('  lo×hi ✓')
    if ((gi >> 16) * (ebx >> 16)) & M32 == ci: print('  hi×hi ✓')
    if ((gi & 0xFFFF) * (ebx & 0xFFFF)) & M32 == ci: print('  lo×lo ✓')
    # K ile 16-bit çarpımlar
    if ((gi & 0xFFFF) * (K & 0xFFFF)) & M32 == ci: print('  loK×lo ✓')
    if ((gi >> 16) * (K >> 16)) & M32 == ci: print('  hiK×hi ✓')

# ek: doğrudan fetched→final bileşke testi (tek adımda):
print()
print('--- doğrudan fetched→final bileşkeleri:')
for ad, f, ci, ebx in (
        ('A', 0xb1424e98, 0xffaa50bf, EBX_A),
        ('B', 0xb805b1e3, 0x0010d41e, EBX_B)):
    print(f'{ad}: fetched={f:08x} → final={ci:08x}')
    for ad2, fn in (
            ('−f+K', lambda: (-f + K) & M32),
            ('f×K', lambda: (f * K) & M32),
            ('(−f)×K', lambda: ((-f & M32) * K) & M32),
            ('f×ebx', lambda: (f * ebx) & M32),
            ('(−f)×ebx', lambda: ((-f & M32) * ebx) & M32),
            ('f×K−f', lambda: (f * K - f) & M32),
            ('bswap(−f)', lambda: bswap(-f & M32)),
            ('−bswap(f)', lambda: (-bswap(f)) & M32),
            ('rol17(−f)', lambda: rol(-f & M32, 17)),
            ('ror17(−f)', lambda: ror(-f & M32, 17)),
            ('rol15(−f)', lambda: rol(-f & M32, 15)),
            ('ror15(−f)', lambda: ror(-f & M32, 15)),
            ('−f×K+1', lambda: ((-f & M32) * K + 1) & M32),
            ('f×0x4fea55ab', lambda: (f * 0x4fea55ab) & M32),
            ('(f−1)×K', lambda: ((f - 1) * K) & M32),
            ('(f+1)×K', lambda: ((f + 1) * K) & M32),
            ('−(f×K)', lambda: (-(f * K)) & M32),
            ('f*K>>16', lambda: ((f * K) >> 16) & M32),
            ('f*K&0xffff', lambda: ((f * K) & 0xFFFF)),
            ):
        try:
            v = fn()
            if v == ci:
                print(f'  ✓✓✓ {ad2}: {v:08x}')
        except Exception:
            pass
