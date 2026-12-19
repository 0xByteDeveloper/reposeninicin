#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/A2: X/Y dwordlarının rolü — bit-düzeyi yapı analizi.
14 bilinen bant (b120-b132) + çizelge X/Y. Testler:
  1) X/Y vs A/B/EAX_kolu/ECX_kolu/RVA/TABAN doğrudan + tek-dönüşüm;
  2) yüksek-bit paylaşımı yapısı (A,B aynı üst-24; X,Y öyle mi?);
  3) X,Y → B OR-bileşen hipotezi: pipe(X)|pipe(Y) ailesi;
  4) X,Y'nin A ile ilişkisi (boru imleci EDX üretimi).
Çıktı: v435_2a2_xy_yapi.json
"""
import json
import struct
import time
from collections import Counter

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
CIZ = {b: struct.unpack('<III', oku(TABLO_B120 + 12 * (b - 120), 12))
       for b in range(23, 200)}

d2a = json.load(open(f'{W}/v435_2a_bpay_formul.json'))
bantlar = d2a['bantlar']
print('bant · A · B · X · Y · yapı:')
for r in bantlar:
    k = r['blok']
    A, B = int(r['A'], 16), int(r['B'], 16)
    _, X, Y = CIZ[k]
    print(f"  b{k}: A={A:#010x} B={B:#010x} X={X:#010x} Y={Y:#010x} "
          f"· A^B={A^B:#010x} · X^Y={X^Y:#010x} · X|Y={X|Y:#010x}")

# ---- 1) yüksek-bit yapısı ----
print('\n1) üst-bit paylaşımı:')
for r in bantlar:
    k = r['blok']
    A, B = int(r['A'], 16), int(r['B'], 16)
    _, X, Y = CIZ[k]
    print(f"  b{k}: A>>8={A>>8:#08x} B>>8={B>>8:#08x} eşit={A>>8==B>>8} · "
          f"X>>8={X>>8:#08x} Y>>8={Y>>8:#08x} · A>>8^X>>8={((A>>8)^(X>>8)):#08x}")

# ---- 2) X/Y → B or-bileşen taraması (boru dönüşümlü) ----
def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def ror(v, n):
    return rol(v, 32 - (n & 31))


DON = []
for ad, f in (('id', lambda v: v), ('not', lambda v: ~v & M32),
              ('inc', lambda v: (v + 1) & M32), ('dec', lambda v: (v - 1) & M32)):
    DON.append((ad, f))
for r in range(1, 9):
    DON.append((f'rol{r}', lambda v, r=r: rol(v, r)))
    DON.append((f'ror{r}', lambda v, r=r: ror(v, r)))
    DON.append((f'not_rol{r}', lambda v, r=r: ~rol(v, r) & M32))

skor = Counter()
for r in bantlar:
    k = r['blok']
    A, B = int(r['A'], 16), int(r['B'], 16)
    _, X, Y = CIZ[k]
    for ad1, f1 in DON:
        for ad2, f2 in DON:
            if f1(X) | f2(Y) == B:
                skor[f'{ad1}(X)|{ad2}(Y)'] += 1
            if f1(X) & f2(Y) == B:
                skor[f'{ad1}(X)&{ad2}(Y)'] += 1
            if f1(X) ^ f2(Y) == B:
                skor[f'{ad1}(X)^{ad2}(Y)'] += 1
            if f1(X) + f2(Y) & M32 == B:
                skor[f'{ad1}(X)+{ad2}(Y)'] += 1
print('\n2) çift-dönüşüm tarama (X,Y→B):')
for ad, n in skor.most_common(10):
    print(f'  {ad:24s} {n}/{len(bantlar)}')
if not skor:
    print('  YOK')

# ---- 3) X/Y'nin A/B ile fark yapısı ----
print('\n3) fark yapıları:')
for r in bantlar[:6]:
    k = r['blok']
    A, B = int(r['A'], 16), int(r['B'], 16)
    _, X, Y = CIZ[k]
    print(f"  b{k}: A^X={A^X:#010x} · A^Y={A^Y:#010x} · B^X={B^X:#010x} · "
          f"B^Y={B^Y:#010x} · (A^B)^(X^Y)={(A^B)^(X^Y):#010x}")

# ---- 4) RVA = X^Y'nin üst baytları? ----
uyum_rva_xy = sum(1 for r in bantlar
                  if int(r['rva'], 16) == (CIZ[r['blok']][1] ^ CIZ[r['blok']][2]) & 0xFFFFFF)
uyum_taban = sum(1 for r in bantlar
                 if int(r['rva'], 16) == 0x10000000 | (CIZ[r['blok']][1] ^ CIZ[r['blok']][2]))
print(f'\n4) RVA == X^Y (24-bit): {uyum_rva_xy}/{len(bantlar)}')

json.dump({
    'bant_xy': [{'blok': r['blok'], 'A': r['A'], 'B': r['B'],
                 'X': hex(CIZ[r['blok']][1]), 'Y': hex(CIZ[r['blok']][2]),
                 'rva': r['rva']} for r in bantlar],
    'cift_donustum_skor': dict(skor.most_common(15)),
    'rva_xy_uyum': f'{uyum_rva_xy}/{len(bantlar)}',
}, open(f'{W}/v435_2a2_xy_yapi.json', 'w'), indent=1)
print(f'→ v435_2a2_xy_yapi.json ({time.time()-t0:.0f} sn)')
