#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a: B-PAYI KAPALI FORMU — çizelge X/Y → OR-bileşenleri (türetim).
Y398: bu betik v435u1 izini OKUMAZ — yalnızca statik çizelge + eski
bantların (v433_2c üçlü yasa, 14 bant) A/B değerleriyle formül arar.
Hipotez uzayı (boru dönüşüm aileleri):
  doğrudan:  X|Y, X^Y, X&Y, X+Y, X−Y, ~X, ~Y, X, Y
  bit-tek:   rol/ror 1..8, not, inc, dec, neg (X veya Y üzerine)
  bileşik:   f(X_k, Y_k), f(X_{k−1}, Y_{k−1}), f(X_k, X_{k−1}), ...
  zincir:    B_k vs A_{k−1}|B_{k−1} (OR-payı önceki döngüden taşıyor)
  çapraz:    X_k vs önceki RVA/TABAN/ECX_kolu/EAX_kolu
Çıktı: v435_2a_bpay_formul.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


TABLO_B120 = 0x1074848f
CIZELGE = {}
for blok in range(23, 200):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    CIZELGE[blok] = (a, x, y)

# ---- bilinen bantlar: A'dan blok eşlemesi ----
pre = json.load(open(f'{W}/v435_pre_cizelge_veri.json'))
bantlar = []
A2BLOK = {v[0]: k for k, v in CIZELGE.items()}
for r in pre['bilinen_ab_bantlari']:
    A, B = int(r['A'], 16), int(r['B'], 16)
    blok = A2BLOK.get(A)
    bantlar.append({'yuruyus': r['yuruyus'], 'blok': blok,
                    'A': A, 'B': B,
                    'eax_kolu': int(r['eax_kolu'], 16),
                    'ecx_kolu': int(r['ecx_kolu'], 16) if r['ecx_kolu'] else None,
                    'rva': int(r['rva'], 16) if r['rva'] else None})
print(f'{len(bantlar)} bant — blok eşlemesi:')
for b in bantlar:
    print(f"  @{b['yuruyus']:,} → b{b['blok']} · A={b['A']:#010x} · B={b['B']:#010x}"
          f" · RVA={b['rva']:#010x}" if b['rva'] else
          f"  @{b['yuruyus']:,} → b{b['blok']} · A={b['A']:#010x} · B={b['B']:#010x}")

eslesen = [b for b in bantlar if b['blok'] is not None]
print(f'\nçizelgeyle eşleşen: {len(eslesen)}/{len(bantlar)} bant')


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def ror(v, n):
    return rol(v, 32 - (n & 31))


# ---- hipotez tarayıcı ----
def adaylar(k):
    """b_k B'si için aday değerler: (etiket, değer) listesi."""
    A_k, X_k, Y_k = CIZELGE[k]
    once = CIZELGE.get(k - 1, (0, 0, 0))
    A_p, X_p, Y_p = once
    out = []
    for ad, v in (('X', X_k), ('Y', Y_k), ('Xp', X_p), ('Yp', Y_p),
                  ('Ap', A_p), ('A', A_k)):
        out.append((ad, v))
        out.append((f'~{ad}', ~v & M32))
        out.append((f'{ad}+1', (v + 1) & M32))
        out.append((f'{ad}-1', (v - 1) & M32))
        out.append((f'neg({ad})', (-v) & M32))
        for r in (1, 2, 3, 4, 5, 6, 7, 8, 16, 31):
            out.append((f'rol{r}({ad})', rol(v, r)))
            out.append((f'ror{r}({ad})', ror(v, r)))
    # bileşikler (aynı girdi)
    out += [('X|Y', X_k | Y_k), ('X^Y', X_k ^ Y_k), ('X&Y', X_k & Y_k),
            ('X+Y', (X_k + Y_k) & M32), ('X−Y', (X_k - Y_k) & M32),
            ('Y−X', (Y_k - X_k) & M32), ('~(X|Y)', ~(X_k | Y_k) & M32),
            ('~(X&Y)', ~(X_k & Y_k) & M32), ('~(X^Y)', ~(X_k ^ Y_k) & M32)]
    # önceki girdi bileşikleri
    out += [('Xp|Yp', X_p | Y_p), ('Xp^Yp', X_p ^ Y_p), ('Xp&Yp', X_p & Y_p),
            ('Xp+Yp', (X_p + Y_p) & M32), ('~(Xp|Yp)', ~(X_p | Y_p) & M32)]
    # çapraz girdiler
    out += [('X^Xp', X_k ^ X_p), ('Y^Yp', Y_k ^ Y_p), ('X|Xp', X_k | X_p),
            ('Y|Yp', Y_k | Y_p), ('X&Xp', X_k & X_p), ('Y&Yp', Y_k & Y_p),
            ('X^Yp', X_k ^ Y_p), ('Y^Xp', Y_k ^ X_p), ('X|Yp', X_k | Y_p),
            ('Y|Xp', Y_k | X_p), ('X&Yp', X_k & Y_p), ('Y&Xp', Y_k & X_p),
            ('X+Yp', (X_k + Y_p) & M32), ('Y+Xp', (Y_k + X_p) & M32),
            ('X−Yp', (X_k - Y_p) & M32), ('Y−Xp', (Y_k - X_p) & M32)]
    return out


from collections import Counter
skor = Counter()
toplam = 0
for b in eslesen:
    k = b['blok']
    B = b['B']
    toplam += 1
    for ad, v in adaylar(k):
        if v == B:
            skor[ad] += 1
print(f'\nhipotez taraması ({toplam} bant):')
for ad, n in skor.most_common(15):
    print(f'  {ad:14s} {n}/{toplam}')
if not skor:
    print('  DOĞRUDAN FORMUL YOK — boru dönüşümü gerekli (aşama 2)')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bantlar': [{'blok': b['blok'], 'yuruyus': b['yuruyus'],
                 'A': hex(b['A']), 'B': hex(b['B']),
                 'rva': hex(b['rva']) if b['rva'] else None,
                 'X': hex(CIZELGE[b['blok']][1]) if b['blok'] else None,
                 'Y': hex(CIZELGE[b['blok']][2]) if b['blok'] else None}
                for b in eslesen],
    'dogrudan_skor': dict(skor.most_common(20)),
}, open(f'{W}/v435_2a_bpay_formul.json', 'w'), indent=1)
print(f'→ v435_2a_bpay_formul.json ({time.time()-t0:.0f} sn)')
