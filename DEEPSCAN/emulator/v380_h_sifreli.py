#!/usr/bin/env python3
"""V380 Analiz H: ŞİFRELİ DİZE KAYNAĞI — düzmetin↔şifreli ilişkisi.
Bilinen: düzmetin "File corrupted!..." (UTF-16), şifreli kaynak 0x10ba4d51+ (word/çevrim).
  H1) imajda 0x10ba4d40-0x10ba4e60 dökümü
  H2) düzmetin↔şifreli word ilişkisi (XOR zinciri, konum bağımlılığı)
  H3) bölüm kimliği (0x10ba4d51 hangi section'da?)
"""
import json, struct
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
    isim = s[:8].rstrip(b'\x00').decode('ascii', 'replace')
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
    bol.append((isim, va, vs, ra, rs))
    print(f"bölüm {isim}: RVA {va:#x} boy {vs:#x} (raw {rs:#x} @ {ra:#x})")

def img_byte(adres):
    rva = adres - BASE
    for isim, va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d < rs: return img[ra+d]
    return None

def img_word(adres):
    b1, b2 = img_byte(adres), img_byte(adres + 1)
    if b1 is None or b2 is None: return None
    return b1 | (b2 << 8)

# hangi bölümde 0x10ba4d51?
rva = 0x10ba4d51 - BASE
for isim, va, vs, ra, rs in bol:
    if va <= rva < va + max(vs, rs):
        print(f"\n0x10ba4d51 → bölüm {isim} (RVA {rva:#x}, bölüm içi ofset {rva-va:#x})")

# H1: döküm
print(f"\nH1) 0x10ba4d40-0x10ba4e60 imaj dökümü:")
for a in range(0x10ba4d40, 0x10ba4e60, 16):
    satir = [img_byte(x) for x in range(a, a + 16)]
    print(f"  {a:#x}: " + ' '.join('%02x' % b for b in satir) + '  |' + ''.join(chr(b) if 32 <= b < 127 else '.' for b in satir) + '|')

# H2: düzmetin-şifreli ilişkisi
düzmetin = "File corrupted! This program has been manipulated and maybe\nit's infected by a Virus or cracked. This file won't work anymore."
print(f"\nH2) düzmetin ({len(düzmetin)} karakter) ↔ şifreli word'ler (0x10ba4d51'den):")
kayit = []
for k, ch in enumerate(düzmetin):
    enc = img_word(0x10ba4d51 + 2 * k)
    p = ord(ch)
    xor = enc ^ p if enc is not None else None
    kayit.append((k, ch, p, enc, xor, (enc ^ p ^ k) if enc is not None else None))
for k, ch, p, enc, xor, xork in kayit[:28]:
    print(f"  [{k:3d}] '{ch}' p={p:#06x} enc={enc if enc is None else hex(enc)} xor={xor if xor is None else hex(xor)} xor^k={xork if xork is None else hex(xork)}")
# xor desen analizi
xorlar = [x[4] for x in kayit if x[4] is not None]
print(f"  xor dağılımı (benzersiz): {len(set(xorlar))}/{len(xorlar)}")
print(f"  ilk 10 xor: {[hex(x) for x in xorlar[:10]]}")
# düşük/yüksek bayt ayrımı
print(f"  düşük bayt xor: {[hex(x & 0xFF) for x in xorlar[:16]]}")
print(f"  yüksek bayt xor: {[hex(x >> 8) for x in xorlar[:16]]}")
