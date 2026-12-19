#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-2c: Y-KÖPRÜSÜ DÜZELTMESİ — u = ROL(w, r_k) bant-bazlı r taraması.
Düzeltme: shld sayısı PRE-state yanlış-okumasıydı — b121'de cl=0x07 (0x76
eski değerdi). u = ROL(w, 7).
D_k = B_{k+1} ⊕ Y_k = w ⊕ ROL(w, r_k) — her bant için HANGİ r'lerde
çözülebilir? Tutarlı desen (tek r / r kümesi) aranır.
Çıktı: v436_2c_r_tarama.json
"""
import json
import struct
import time
from math import gcd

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
B_MAP = {
    142: 0x69642f6a, 143: 0xede3f1f5, 144: 0xc80e3ab2, 145: 0x6d860189,
    146: 0x4e05bd96, 147: 0x050e3a87, 148: 0x69dbb4e0,
    149: 0x824022c1, 150: 0x410f992b, 151: 0xf21122d3, 152: 0x22cae305,
    121: 0xf9a70015,
}


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def cozulebilir_r(D_hedef, r):
    """w ⊕ rol_r(w) = D — yörünge-parite koşulu (kurucu çözümle birlikte)."""
    if r == 0:
        return (D_hedef == 0), 0
    gorunen = [False] * 32
    for b0 in range(32):
        if gorunen[b0]:
            continue
        orbit = []
        b = b0
        while True:
            orbit.append(b)
            gorunen[b] = True
            b = (b + r) % 32
            if b == b0:
                break
        par = 0
        for bb in orbit:
            par ^= (D_hedef >> bb) & 1
        if par:
            return False, None
    # kurucu çözüm
    w = 0
    gorunen2 = [False] * 32
    for b0 in range(32):
        if gorunen2[b0]:
            continue
        orbit = []
        b = b0
        while True:
            orbit.append(b)
            gorunen2[b] = True
            b = (b + r) % 32
            if b == b0:
                break
        for i in range(len(orbit)):
            bi = orbit[i]
            bj = orbit[(i + 1) % len(orbit)]
            # D_bj = w_bj ⊕ w_bi  (rol_r(w)_bj = w_{bj−r} = w_bi)
            # → w_bj = w_bi ⊕ D_bj
            wbj = ((w >> bi) & 1) ^ ((D_hedef >> bj) & 1)
            if wbj:
                w |= 1 << bj
    return ((w ^ rol(w, r)) & M32) == D_hedef, w


def chart(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return a, x, y


print('BANT-BAZLI r TARAMASI: D_k = B_{k+1} ⊕ Y_k = w ⊕ ROL(w, r_k)')
print(f"{'bant':>5s} {'D_k':>10s} {'çözülebilir r kümesi':>34s} popcount")
kayitlar = []
for k in (120, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150):
    if k + 1 not in B_MAP:
        continue
    B = B_MAP[k + 1]
    A, X, Y = chart(k)
    Dk = B ^ Y
    r_set = []
    for r in range(1, 32):
        ok, w = cozulebilir_r(Dk, r)
        if ok:
            r_set.append(r)
    pc = bin(Dk).count('1')
    kayitlar.append({'k': k, 'D_k': hex(Dk), 'r_kumesi': r_set,
                     'popcount': pc})
    print(f"b{k:>4d} {Dk:#010x} {str(r_set):>34s} {pc}")

# tutarlılık: tüm bantlarda ortak r var mı?
if kayitlar:
    ortak = set(kayitlar[0]['r_kumesi'])
    for kay in kayitlar[1:]:
        ortak &= set(kay['r_kumesi'])
    print(f"\nTÜM BANTLARDA ortak çözülebilir r: {sorted(ortak)}")
    print("(r=7 b121'de kanıtlı — shld cl=0x07)")

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'duzeltme': 'shld sayısı PRE-state hatası: b121 cl=0x07 (0x76 eski değer) '
                '→ u = ROL(w, 7)',
    'bantlar': kayitlar,
    'ortak_r': sorted(ortak) if kayitlar else [],
    'not': 'r_k yığın baytından ([ebp+8]) gelir — bant-bazlı olabilir; '
           'kesin r_k izden şld satırının POST-state indireceği',
}, open(f'{W}/v436_2c_r_tarama.json', 'w'), indent=1)
print(f'→ v436_2c_r_tarama.json ({time.time()-t0:.0f} sn)')
