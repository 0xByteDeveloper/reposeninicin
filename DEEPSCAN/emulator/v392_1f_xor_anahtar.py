#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1f: TEKRARLAYAN XOR ANAHTARI HİPOTEZİ — terminal tablo (26KB).
Sabit görünen 0x52/0xBE baytları = anahtar baytları olabilir (düz-metin sıfır).
Test: pozisyon (mod 12/6/4) başına bayt histogramı — baskın bayt = anahtar.
Ardından anahtar çıkarımı + tam bölge şifre çözme.
"""
import struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
B0, B1 = 0x10bf9800, 0x10c00320

data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

def va2off(va):
    return r1_off + (va - BASE - r1_rva)

bolge = data[va2off(B0):va2off(B1)]

# ---- 1) pozisyon başına bayt histogramı (mod 12) ----
print("=== 1) MOD-12 POZİSYON HİSTOGRAMLARI ===")
for m in (12, 6, 4):
    print(f"\n-- mod {m} --")
    baskin_skor = []
    for pos in range(m):
        c = Counter(bolge[i] for i in range(pos, len(bolge), m))
        deger, adet = c.most_common(1)[0]
        oran = adet / (len(bolge) // m)
        baskin_skor.append((oran, pos, deger))
        print(f"  pos {pos:2d}: baskın {deger:#04x} ×{adet} ({oran:.0%})"
              + (f" · 2.si: {c.most_common(2)[1]}" if len(c) > 1 else ""))
    baskin_skor.sort(reverse=True)
    print(f"  → en baskın pozisyonlar: {[(f'{o:.0%}', p, hex(v)) for o, p, v in baskin_skor[:4]]}")

# ---- 2) 12-byte XOR anahtar adayı ----
print("\n=== 2) ANAHTAR ÇIKARIMI ===")
# Sabit pozisyonlar: 5 (0x52), 8 (0xBE), 9 (0x52) — düz-metin sıfır varsayımı
# Diğer pozisyonlar için baskın bayt = anahtar adayı (küçük düz-metin varsayımı)
anahtar = bytearray(12)
for pos in range(12):
    c = Counter(bolge[i] for i in range(pos, len(bolge), m if False else 12))
    anahtar[pos] = c.most_common(1)[0][0]
print("anahtar adayı (baskın baytlar):", anahtar.hex(' '))
print("bilinen sabitler uyumu: pos5=0x52?", hex(anahtar[5]), "· pos8=0xBE?", hex(anahtar[8]),
      "· pos9=0x52?", hex(anahtar[9]))

# ---- 3) anahtarla çöz ve yapılandır ----
coz = bytes(bolge[i] ^ anahtar[i % 12] for i in range(len(bolge)))
print("\n=== 3) ÇÖZÜLMÜŞ İLK 256 BAYT ===")
for i in range(0, 256, 32):
    va = B0 + i
    hexs = ' '.join(f'{b:02x}' for b in coz[i:i+32])
    ascii_ = ''.join(chr(b) if 32 <= b < 127 else '.' for b in coz[i:i+32])
    print(f"  {va:#x}: {hexs}  |{ascii_}|")

# ---- 4) sıfır oranları çözülmüş bölgede ----
sifir_poz = Counter(i % 12 for i, b in enumerate(coz) if b == 0)
print("\nçözülmüş bölgede sıfır baytların mod-12 dağılımı:", dict(sifir_poz))
print(f"toplam sıfır: {coz.count(0)}/{len(coz)} ({coz.count(0)/len(coz):.1%})")

# ---- 5) kayıt istatistikleri (u32 üçlüsü olarak) ----
print("\n=== 5) ÇÖZÜLMÜŞ KAYIT ALAN İSTATİSTİKLERİ ===")
n = len(coz) // 12
for j, ad in ((0, 'A(0-3)'), (1, 'B(4-7)'), (2, 'C(8-11)')):
    vals = [struct.unpack_from('<I', coz, i*12 + j*4)[0] for i in range(n)]
    kucuk = sum(1 for v in vals if v < 0x10000)
    va_aralik = sum(1 for v in vals if 0x10000000 <= v < 0x10c00000)
    print(f"  {ad}: min={min(vals):#010x} max={max(vals):#010x} · <64K:{kucuk}/{n}"
          f" · VA-aralığı:{va_aralik}/{n}")
    if va_aralik > n // 10:
        ornekler = [hex(v) for v in vals if 0x10000000 <= v < 0x10c00000][:8]
        print(f"      VA örnekleri: {ornekler}")
