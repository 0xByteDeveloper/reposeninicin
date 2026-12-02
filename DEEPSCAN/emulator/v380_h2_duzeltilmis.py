#!/usr/bin/env python3
"""V380 Analiz H2 (düzeltilmiş taban): düzmetin↔şifreli ilişkisi.
Dize bağı = 0x10ba4c69 (pozisyon 0 = 'F'). 126 karakter.
Çapraz kanıt: pozisyon 116 'k' ← 0x10ba4d51 (0x7b6c) [gözlemlendi], pozisyon 102 'f' ← 0x2f71e8'e yazıldı [gözlemlendi].
"""
import struct
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts
bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))

def img_word(adres):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d + 2 <= rs: return struct.unpack('<H', img[ra+d:ra+d+2])[0]
    return None

düzmetin = "File corrupted! This program has been manipulated and maybe\nit's infected by a Virus or cracked. This file won't work anymore."
KAYNAK = 0x10ba4c69
print(f"düzmetin: {len(düzmetin)} karakter")
print(f"çapraz-kanıt: pozisyon 116 = '{düzmetin[116]}' (k olmalı), enc(0x10ba4d51) = {hex(img_word(0x10ba4d51))} (0x7b6c olmalı)")
print(f"            pozisyon 102 = '{düzmetin[102]}' (f olmalı)")

print(f"\n{'poz':>4} {'char':>5} {'p':>6} {'enc':>6} {'xor':>6} {'xor_d':>6} {'xor_y':>6}")
satirlar = []
for k, ch in enumerate(düzmetin):
    enc = img_word(KAYNAK + 2 * k)
    p = ord(ch)
    xor = enc ^ p
    satirlar.append((k, ch, p, enc, xor))
    if k < 24 or k >= 112:
        print(f"{k:>4} {ch!r:>5} {p:#06x} {enc:#06x} {xor:#06x} {xor & 0xFF:>4x} {xor >> 8:>4x}")

xorlar = [x[4] for x in satirlar]
print(f"\nxor benzersiz: {len(set(xorlar))}/{len(xorlar)}")
# düşük bayt ve yüksek bayt ayrı desenler?
dusuk = [x & 0xFF for x in xorlar]
yuksek = [x >> 8 for x in xorlar]
print(f"düşük bayt benzersiz: {len(set(dusuk))}/126, yüksek bayt benzersiz: {len(set(yuksek))}/126")
print(f"düşük bayt ilk 20: {[hex(x) for x in dusuk[:20]]}")
print(f"yüksek bayt ilk 20: {[hex(x) for x in yuksek[:20]]}")
# komşu-xor ilişkisi (LFSR/PRNG kontrolü)
print(f"\nxor[1]^xor[0] zinciri ilk 12: {[hex(a ^ b) for a, b in zip(xorlar, xorlar[1:13])]}")
# sabit mi? (enc = p ^ C ile C sabit değil — peki enc_{k+1} ^ enc_k?)
encler = [x[3] for x in satirlar]
print(f"enc[1]^enc[0] zinciri ilk 12: {[hex(a ^ b) for a, b in zip(encler, encler[1:13])]}")
# belki dönüşüm xor değil: p = f(enc) — rol/add/sub dene
print(f"\nenc→p dönüşüm denemeleri (ilk 8):")
for k, ch, p, enc, xor in satirlar[:8]:
    print(f"  enc={enc:#06x} p={p:#06x}: rol8(enc,1)={((enc<<1)|(enc>>15))&0xFFFF:#06x} enc-p={enc-p:#06x} p-enc={p-enc:#06x} rol(enc,7)={((enc<<7)|(enc>>9))&0xFFFF:#06x} not(enc)={(~enc)&0xFFFF:#06x}")
# kayan okuma yönü: belki kaynak TERS yönde? (çevrim 0 = son karakter?)
print(f"\nters-yön kontrol: pozisyon 125 '.', enc={hex(img_word(KAYNAK + 2*125))}")
# imajda kaynak bölge dökümü
print(f"\nKAYNAK bölgesi 0x10ba4c60-0x10ba4d70:")
for a in range(0x10ba4c60, 0x10ba4d70, 16):
    rva = a - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            satir = img[ra+d:ra+d+16]
            print(f"  {a:#x}: " + ' '.join('%02x' % b for b in satir))
            break
