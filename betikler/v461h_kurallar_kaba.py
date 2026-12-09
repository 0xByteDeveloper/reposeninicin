#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461h: k1-bayrağı ve X.bit2 için kaba kuvvet üretici kural araması.
Adaylar: t-fonksiyonları (parite, popcount, çarpım bitleri), karakter
dönüşümleri (rol/ror/xor/çarpım), önceki/sonraki karakter bağımlılıkları.
"""
import json

W = '/home/z/my-project/work/v393'
e = json.load(open(f'{W}/v461e_yazici_baglami.json'))
X = [int(v, 16) if v else None for v in e['X_dizisi']]
k1 = [int(v, 16) if v else None for v in e['k1_p4']]
mes = json.load(open(f'{W}/v445u1_ozet.json'))['olay_metin']
CH = [ord(c) for c in mes]
fk1 = [(v >> 2) & 1 for v in k1]
b2x = [(v >> 2) & 1 for v in X]
U32 = lambda x: x & 0xffffffff

sonuc = {}

# 1) t-fonksiyonları
def popcount(x):
    return bin(x).count('1')

adaylar_t = {
    'parite(t)': lambda t: t & 1,
    'popcount(t)&1': lambda t: popcount(t) & 1,
    'popcount(t)&1 tersten': lambda t: 1 - (popcount(t) & 1),
    't mod 2 (çift=1)': lambda t: 1 - (t & 1),
}
for ad, f in adaylar_t.items():
    uy = sum(1 for t in range(126) if fk1[t] == f(t))
    sonuc[ad] = uy
    print(f'k1.flag vs {ad}: {uy}/126')

# 2) karakter dönüşümleri: flag = bit_k(ROL/ROR/XOR-sabit/çarpım)
en_iyi = []
for yon in ('rol', 'ror'):
    for r in range(1, 8):
        for bit in range(8):
            uy = 0
            for t in range(126):
                c = CH[t]
                v = ((c << r) | (c >> (8 - r))) & 0xff if yon == 'rol' \
                    else ((c >> r) | (c << (8 - r))) & 0xff
                if fk1[t] == ((v >> bit) & 1):
                    uy += 1
            if uy >= 110:
                en_iyi.append((uy, f'{yon}{r}.bit{bit}'))
for sabit in (0x37, 0x50, 0x3a, 0x5c, 0x14, 0x2c):
    for bit in range(8):
        uy = sum(1 for t in range(126)
                 if fk1[t] == (((CH[t] ^ sabit) >> bit) & 1))
        if uy >= 110:
            en_iyi.append((uy, f'(c^{hex(sabit)}).bit{bit}'))
for carpan in range(2, 32):
    for bit in range(8):
        uy = sum(1 for t in range(126)
                 if fk1[t] == (((CH[t] * carpan) >> bit) & 1))
        if uy >= 110:
            en_iyi.append((uy, f'(c*{carpan}).bit{bit}'))
print('karakter dönüşümü adayları (>=110):', en_iyi)

# 3) X.bit2 için aynı tarama (parite/popcount)
for ad, dizi in (('X.bit2', b2x),):
    uy = sum(1 for t in range(126) if dizi[t] == (t & 1))
    print(f'{ad} vs parite(t): {uy}/126')
    uy = sum(1 for t in range(126) if dizi[t] == (popcount(t) & 1))
    print(f'{ad} vs popcount(t)&1: {uy}/126')

# 4) k1.flag vs X.bit2 kaymalı
for d in range(-4, 5):
    uy = 0
    n = 0
    for t in range(126):
        if 0 <= t + d < 126:
            n += 1
            if fk1[t] == b2x[t + d]:
                uy += 1
    if uy / n > 0.75:
        print(f'k1.flag == X.bit2(t{d:+d}): {uy}/{n}')

# 5) k1.flag vs X.bit4 kaymalı
b4x = [(v >> 4) & 1 for v in X]
for d in range(-4, 5):
    uy = 0
    n = 0
    for t in range(126):
        if 0 <= t + d < 126:
            n += 1
            if fk1[t] == b4x[t + d]:
                uy += 1
    if uy / n > 0.75:
        print(f'k1.flag == X.bit4(t{d:+d}): {uy}/{n}')

# 6) k1.flag = X.bit2 XOR X.bit4?
uy = sum(1 for t in range(126) if fk1[t] == (b2x[t] ^ b4x[t]))
print(f'k1.flag == X.b2^X.b4: {uy}/126')
uy = sum(1 for t in range(126) if fk1[t] == (b2x[t] & b4x[t]))
print(f'k1.flag == X.b2&X.b4: {uy}/126')

# 7) çift-kayıtlı: (k1.flag, X.bit2, X.bit4) üçlüsünün t'ye göre tablosu
print('\nt · flag · Xb2 · Xb4 · char (ilk 40):')
for t in range(40):
    print(f'  {t:3d} {fk1[t]} {b2x[t]} {b4x[t]} '
          f'{mes[t]!r} ({hex(CH[t])})')
