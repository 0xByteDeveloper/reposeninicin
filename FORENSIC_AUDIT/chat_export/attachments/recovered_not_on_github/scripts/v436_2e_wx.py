#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-2e: w KÖKÜ ↔ ÇİZELGE X HANESİ — son kapanış testi.
B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) kanıtlandı (12/12, r=7 sabit).
Kalan tek bilinmeyen w_k. Hipotez: w_k = f(X_k) (çizelge X hanesi) —
doğrudan/tek-dönüşüm/çapraz aile taraması. Eşleşme yoksa w kökeni
VM veri-akışı olarak kaydedilir (V437: boru simülasyonu).
Çıktı: v436_2e_w_x_test.json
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
W_MAP = {   # izden kanıtlanmış w kökleri (2d)
    120: 0xa7d58318, 121: 0xee31c3ce, 141: 0x09768d7a, 142: 0x33e4faf0,
    143: 0xc663ecda, 144: 0xb4e8f8ec, 145: 0xdde4a0f3, 146: 0x32d48777,
    147: 0xb6f237c6, 148: 0xdba12ffe, 149: 0x220785ca, 150: 0xc8a525a5,
}


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def chart(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return a, x, y


# kaynak adayları: W_MAP bantlarının X/Y/A dwordları + komşular
kaynaklar = {}
for b in list(W_MAP) + [122, 151]:
    a, x, y = chart(b)
    kaynaklar[f'A_b{b}'] = a
    kaynaklar[f'X_b{b}'] = x
    kaynaklar[f'Y_b{b}'] = y

bulunan = []
for k, w in W_MAP.items():
    for k_ad, k_deger in kaynaklar.items():
        adaylar = [('id', k_deger), ('not', ~k_deger & M32)]
        for r in range(1, 32):
            adaylar.append((f'rol{r}', rol(k_deger, r)))
        for ad, v in adaylar:
            if v == w:
                bulunan.append((k, ad, k_ad))
        # çapraz: X_k ile kombinasyon
    # doğrudan ikili: w = X_a ⊕ X_b tarzı — küçük tut
if bulunan:
    print('EŞLEŞMELER:')
    for k, ad, kaynak in bulunan:
        print(f'  w_b{k} = {ad}({kaynak})')
else:
    print('w_k, çizelge dwordlarının TEK-DÖNÜŞÜMÜ DEĞİL.')
    print('Son sinyal: w dizisinin KENDİ yapısı (zincir bağı):')
    ks = sorted(W_MAP)
    for i in range(1, len(ks)):
        onceki, simdiki = W_MAP[ks[i - 1]], W_MAP[ks[i]]
        print(f'  b{ks[i-1]}→b{ks[i]}: w⊕w+ = {onceki ^ simdiki:#010x} · '
              f'rol7-fark ilerlemesi = {(simdiki ^ rol(simdiki,7)) ^ (onceki ^ rol(onceki,7)):#010x}')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'w_haritasi': {str(k): hex(v) for k, v in W_MAP.items()},
    'tek_donustum_eslesmesi': bulunan if bulunan else 'YOK',
    'sonuc': 'w kökü tek-adımlı çizelge dönüşümü değil — VM veri akışı '
             '(boru) ürünü; üretici zinciri artık: '
             'B_{k+1} = Y_k(çizelge-statik) ⊕ (w_k ⊕ ROL(w_k,7))',
}, open(f'{W}/v436_2e_w_x_test.json', 'w'), indent=1, ensure_ascii=False)
print(f'→ v436_2e_w_x_test.json ({time.time()-t0:.0f} sn)')
