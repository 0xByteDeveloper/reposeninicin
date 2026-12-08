#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2b/B: ÇİZELGENİN GERÇEK SINIRLARI — geri/ileri yapı taraması.
b23 sınırı analiz-artığı çıktı (b1-b22 yuvaları da 12-bayt üç-dword yapıda).
Bu betik yapıyı iki yönde tarar: 12-bayt kayıtların sürekliliği (entropi +
sıfır-olmayan + hizalama 3-mod-4) — gerçek başlangıç/bitiş nerede?
Çıktı: v435_2b2_cizelge_gercek_sinir.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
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
RET1_LO, RET1_HI = 0x10550000, 0x10550000 + 0x6b0320


def kayit_gecerli(ad):
    """12-bayt kayıt: üç dword, hepsi 'yapısal' (sıfır değil, düşük-entropi değil)."""
    a, x, y = struct.unpack('<III', oku(ad, 12))
    if a == 0 or x == 0 or y == 0:
        return False
    # yüksek-bayt dağılımı: üç dword'un yüksek baytları farklı olmalı
    # (sıfır-dolu/tekrarlı bölgeler elenir)
    if (a >> 24) == 0 or (x >> 24) == 0 or (y >> 24) == 0:
        return False
    return len({a >> 24, x >> 24, y >> 24}) >= 2


# ---- geri tarama: b120'den geriye ----
geri = []
ad = TABLO_B120
blok = 120
while ad - 12 >= RET1_LO and len(geri) < 400:
    ad -= 12
    blok -= 1
    gecerli = kayit_gecerli(ad)
    geri.append((blok, ad, gecerli))
    if not gecerli:
        break
geri_son_blok = geri[-1][0]
print(f'geri tarama: son geçerli kayıt b{geri_son_blok} @'
      f'{geri[-1][1]:#x} ({len(geri)} kayıt tarandı)')
# ilk geçersizden önceki sürekli seri
print('son 6 kayıt:')
for blok, ad, g in geri[-6:]:
    a, x, y = struct.unpack('<III', oku(ad, 12))
    print(f'  b{blok} @{ad:#x}: A={a:#010x} X={x:#010x} Y={y:#010x} '
          f"{'✓' if g else '✗✗✗'}")

# ---- ileri tarama ----
ileri = []
ad = TABLO_B120
blok = 120
while ad + 12 <= RET1_HI and len(ileri) < 500:
    ad += 12
    blok += 1
    gecerli = kayit_gecerli(ad)
    ileri.append((blok, ad, gecerli))
    if not gecerli:
        break
ileri_son = ileri[-1][0]
print(f'\nileri tarama: son geçerli kayıt b{ileri_son} @{ileri[-1][1]:#x} '
      f'({len(ileri)} kayıt)')
print('son 6 kayıt:')
for blok, ad, g in ileri[-6:]:
    a, x, y = struct.unpack('<III', oku(ad, 12))
    print(f'  b{blok} @{ad:#x}: A={a:#010x} X={x:#010x} Y={y:#010x} '
          f"{'✓' if g else '✗✗✗'}")

# ---- geçersiz bölge örnekleri (sınırın ötesi) ----
if geri[-1][2] is False:
    ad_oz = geri[-1][1]
    print(f'\ngeride ilk geçersiz kayıt içeriği (@{ad_oz:#x}): '
          f'{oku(ad_oz - 24, 48).hex()}')
if ileri[-1][2] is False:
    ad_oz = ileri[-1][1]
    print(f'ilerde ilk geçersiz kayıt içeriği (@{ad_oz:#x}): '
          f'{oku(ad_oz - 24, 48).hex()}')

json.dump({
    'geri_son_gecerli': {'blok': geri_son_blok, 'adres': hex(geri[-1][1])},
    'ileri_son_gecerli': {'blok': ileri_son, 'adres': hex(ileri[-1][1])},
    'geri_kayitlar': [{'blok': b, 'adres': hex(a), 'gecerli': g} for b, a, g in geri],
    'ileri_kayitlar': [{'blok': b, 'adres': hex(a), 'gecerli': g} for b, a, g in ileri],
}, open(f'{W}/v435_2b2_cizelge_gercek_sinir.json', 'w'), indent=1)
print(f'→ v435_2b2_cizelge_gercek_sinir.json ({time.time()-t0:.0f} sn)')
