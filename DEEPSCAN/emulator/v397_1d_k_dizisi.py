#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1d: K-DİZİSİ + EVRİM KURALI — mesaj anahtar-evrim formülünün kapanışı.

V397-1c bulgusu (çevrim 1 dilimlemesi):
    pt[2] = NOT(0xf70a | NOT(ct[1])) | NOT(NOT(0xf70a) | ct[1])
          = XNOR(ct[1], 0x08f5)   [De Morgan]
    → pt[j+1] = XNOR(ct[j], K_j)  →  K_j = ct[j] ^ NOT(pt[j+1])

Bu betik:
  A) K_j dizisi (125 değer) + yapısal analiz
  B) küçük parametre dizisi (0x2f6e24, 21 çevrim) — K evrimiyle ilişki
  C) evrim hipotezleri: K[j+1] = 2K[j]+b · LFSR (Fibonacci/Galois) ·
     ct/pt biti girdili · küçük-değer kaydırmalı
  D) İKİNCİ ÇEVRİM dilim doğrulaması (XNOR deseni tekrarı)
  E) FİNAL doğrulama: kural + K_0'dan 126 karakterin yeniden üretimi
"""
import json
import struct
from collections import Counter

import capstone

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")
CEVRIM = 33934
W0 = 135500249

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


pt = [ord(c) for c in MESAJ]
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
ks = [ct[k] ^ pt[k] for k in range(126)]

# ============================== A) K DİZİSİ ===================================
R('A) K DİZİSİ (K_j = ct[j] ^ NOT(pt[j+1])):')
K = [ct[j] ^ (pt[j + 1] ^ 0xFFFF) for j in range(125)]
R('   ' + ' '.join(f'{x:04x}' for x in K[:24]))
R('   ' + ' '.join(f'{x:04x}' for x in K[24:48]))
R('   ' + ' '.join(f'{x:04x}' for x in K[48:72]))
# yapı: ardışık kayma artıkları
artik = [K[j + 1] - ((K[j] << 1) & 0xFFFF) for j in range(124)]
R(f'   K[j+1] − 2·K[j] ilk 24: {artik[:24]}')
R(f'   artık dağılımı: {Counter(artik).most_common(10)}')
xorfb = [K[j + 1] ^ ((K[j] << 1) & 0xFFFF) for j in range(124)]
R(f'   K[j+1] ⊕ 2·K[j] ilk 24: {[hex(x) for x in xorfb[:24]]}')
R(f'   xor-artık dağılımı: {[(hex(a), b) for a, b in Counter(xorfb).most_common(10)]}')
# K'nın kendi XOR farkları
kxor = [K[j + 1] ^ K[j] for j in range(124)]
R(f'   K[j+1] ⊕ K[j] ilk 24: {[hex(x) for x in kxor[:24]]}')
# bit-doluluk
R(f'   popcount(K) ilk 24: {[bin(x).count("1") for x in K[:24]]}')
# K ve ks ilişkisi: ks[j+1] = ct[j+1] ^ XNOR(ct[j],K_j) — K'lı yaz
R(f'   ks[j+1] ⊕ ct[j+1] = NOT(K_j)? ilk 10: '
  f'{[hex(ks[j + 1] ^ ct[j + 1]) for j in range(10)]} (NOT(K_j)= '
  f'{[hex(K[j] ^ 0xFFFF) for j in range(10)]})')

# ============================== B) KÜÇÜK PARAMETRELER =========================
R('B) KÜÇÜK PARAMETRE DİZİSİ (0x2f6e24):')
yp_raw = json.load(open(f'{WORK}/v379/{TAG}_yaz_pencere.json'))
kucuk = {}
for n, a, s, v, e in yp_raw:
    n, a, v = int(n), int(a, 16), int(v, 16)
    if a == 0x2f6e24:
        j = (n - W0) // CEVRIM
        if 0 <= j < 21:
            kucuk[j] = v & 0xFFFF
R(f'   {len(kucuk)} çevrim: {[kucuk.get(j) for j in range(min(21, len(kucuk)))]}')
R(f'   kucuk[j] vs artık: ' + ' '.join(
    f'{kucuk.get(j, 0):2d}/{artik[j]:+d}' for j in range(min(15, len(kucuk) - 1))))
# kucuk/2 = kaydırma miktarı mı? K[j+1] = rol16(K[j], kucuk[j]/2)?
def rol16(x, n):
    n &= 15
    return ((x << n) | (x >> (16 - n))) & 0xFFFF if n else x


R('   rol16(K[j], kucuk[j]) vs K[j+1]:')
for j in range(min(18, len(kucuk) - 1)):
    s2 = kucuk.get(j, 0) // 2
    R(f'      j={j}: rol(K,{s2})={rol16(K[j], s2):04x} · K[j+1]={K[j + 1]:04x} '
      f'· xor={rol16(K[j], s2) ^ K[j + 1]:04x}')

# ============================== C) EVRİM HİPOTEZLERİ ==========================
R('C) EVRİM HİPOTEZLERİ:')
# C1: Galois LFSR: K[j+1] = (K[j]<<1) ^ (TAP if K[j] & 0x8000 else 0)
for tap in (0x2b, 0x25, 0x29, 0x2d, 0x39, 0x3c, 0x3e, 0x1b, 0x17):
    isabet = sum(1 for j in range(124)
                 if K[j + 1] == (((K[j] << 1) & 0xFFFF) ^
                                 (tap if K[j] & 0x8000 else 0)))
    if isabet > 10:
        R(f'   Galois LFSR tap 0x{tap:x}: {isabet}/124')
# C2: K[j+1] = (K[j]<<1) + ct-bit
for bitno in range(16):
    isabet = sum(1 for j in range(124)
                 if K[j + 1] == (((K[j] << 1) + ((ct[j] >> bitno) & 1)) & 0xFFFF))
    if isabet > 10:
        R(f'   2K + ct[{bitno}].bit: {isabet}/124')
# C2b: K[j+1] = (K[j]<<1) + pt-bit
for bitno in range(16):
    isabet = sum(1 for j in range(124)
                 if K[j + 1] == (((K[j] << 1) + ((pt[j + 1] >> bitno) & 1)) & 0xFFFF))
    if isabet > 10:
        R(f'   2K + pt[j+1].bit{bitno}: {isabet}/124')
# C3: K[j+1] = (K[j] rol 1) + ct düşük biti vs.
# C4: XOR-kanal: K[j+1] = (K[j]<<1) ^ ct[j] dilim?
for ad, maske in (('lo8', 0xFF), ('hi8', 0xFF00), ('tam', 0xFFFF)):
    isabet = sum(1 for j in range(124)
                 if K[j + 1] == (((K[j] << 1) & 0xFFFF) ^ (ct[j] & maske)))
    if isabet > 10:
        R(f'   2K ⊕ ct-{ad}: {isabet}/124')
# C5: K[j+1] = f(K[j]) bağımsız — tersinir boru ailesi: dene add/rol/xor sabit
for c in range(1, 256):
    isabet = sum(1 for j in range(124)
                 if K[j + 1] == (((K[j] << 1) + c) & 0xFFFF))
    if isabet > 20:
        R(f'   2K + {c}: {isabet}/124')
for c in range(1, 256):
    isabet = sum(1 for j in range(124) if K[j + 1] == (K[j] ^ c))
    if isabet > 20:
        R(f'   K ⊕ {c}: {isabet}/124')
# C6: 8-bit şerit — K'nın baytları ayrı mı evriliyor?
lo = [x & 0xFF for x in K]
hi = [x >> 8 for x in K]
R(f'   lo8 K ilk 20: {[hex(x) for x in lo[:20]]}')
R(f'   hi8 K ilk 20: {[hex(x) for x in hi[:20]]}')
lo_d = [lo[j + 1] - ((lo[j] << 1) & 0xFF) for j in range(124)]
R(f'   lo8 artık ilk 20: {lo_d[:20]} · dağılım {Counter(lo_d).most_common(6)}')
hi_d = [hi[j + 1] - ((hi[j] << 1) & 0xFF) for j in range(124)]
R(f'   hi8 artık ilk 20: {hi_d[:20]} · dağılım {Counter(hi_d).most_common(6)}')
# C7: K[j+1] = 2·K[j] + 2·bit dizisi — artıkların bit analizi
R(f'   artık değerleri (ikili): {[bin(a & 0xFFFF) for a in artik[:16]]}')
# C8: ks ile doğrudan: K[j+1] = 2K[j] + (ks[j] tek-bit?)
R('   artık ↔ önceki değerler:')
for j in range(14):
    R(f'      j={j}: artık={artik[j]:+5d} (0x{artik[j] & 0xFFFF:04x}) · '
      f'K[j]={K[j]:04x} · ct[j]={ct[j]:04x} · ks[j]={ks[j]:04x} · '
      f'pt[j+1]={pt[j + 1]:04x}')

SONUC['K'] = [hex(x) for x in K]
SONUC['artik'] = artik
SONUC['kucuk'] = {str(k): v for k, v in kucuk.items()}
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_k_dizisi.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_k_dizisi.json')
