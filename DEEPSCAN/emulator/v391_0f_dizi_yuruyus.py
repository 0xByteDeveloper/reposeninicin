#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0f: DİZİ-YÜRÜYÜŞÜ TESTİ — isim tablosunun GERÇEK yapısı.
Hipotez: tablo, her biri kendi başında hizalı KDF ile şifrelenmiş
NUL-sonlandırmalı dizilerin yığılı bölgesidir. Bilinen gerçek isimden
İLERİ yürü: dizeyi çöz → şifreli NUL'i geç → sonraki dize.
Çıktı: tablonun GERÇEK içeriği (kısa 'gizemli' kayıtlar dahil).
Karşılaştırma: envanterdeki 521 kayıttan kaçı yürüyüşte ortaya çıkıyor?
"""
import json, re
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
env.sort(key=lambda e: int(e[0], 16))
env_va = {int(e[0], 16): e[2] for e in env}

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData


def va2off(va):
    return roff + (va - BASE - rva)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


KEY = bytes(((rol32(SEED, i) & 0xFF) + i) & 0xFF for i in range(512))


def dize_coz(off, maks=260):
    """off'ten başlayan dizeyi çöz → (bytes, uzunluk_dahil_nul)"""
    out = bytearray()
    for i in range(maks):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            return bytes(out), i + 1
        if not (0x20 < d < 0x7f):
            return None, i  # yazdırılamaz — dize değil
        out.append(d)
    return None, maks


print("=== İLERİ YÜRÜYÜŞ (MoveWindow 0x1055e27f'ten, 25 dize) ===")
off = va2off(0x1055e27f)
for k in range(25):
    s, uz = dize_coz(off)
    va = BASE + rva + (off - roff)
    env_de_mi = env_va.get(va)
    etiket = 'ENVANTERDE' if env_de_mi else ('yazdırılamaz — DUR' if s is None else 'envanter-dışı')
    if s is None:
        print(f"  {k:2d} 0x{va:08x} ✗ YAZDIRILAMAZ (uz={uz}) — yürüyüş kırıldı")
        break
    print(f"  {k:2d} 0x{va:08x} ({uz:3d}) {s.decode('latin-1')!r:40s} {etiket}")
    off += uz

print("\n=== İLERİ YÜRÜYÜŞ (user32.dll 0x1058d892'den, 15 dize) ===")
off = va2off(0x1058d892)
for k in range(15):
    s, uz = dize_coz(off)
    va = BASE + rva + (off - roff)
    if s is None:
        print(f"  {k:2d} 0x{va:08x} ✗ YAZDIRILAMAZ (uz={uz}) — kırıldı")
        break
    env_de_mi = env_va.get(va)
    print(f"  {k:2d} 0x{va:08x} ({uz:3d}) {s.decode('latin-1')!r:40s} "
          f"{'ENVANTERDE' if env_de_mi else 'envanter-dışı'}")
    off += uz

print("\n=== TÜM GERÇEK İSİMLERDEN İLERİ İLK-ADIM TESTİ ===")
# her uzun isimden bir sonraki dizeyi çöz: envanterde mi?
toplam, isabet, kirik = 0, 0, 0
ornek_kirik, ornek_disi = [], []
for va_hex, sec, nm, uz in [e for e in env if len(e[2]) > 5]:
    va = int(va_hex, 16)
    off = va2off(va) + uz  # NUL'i geç
    s2, uz2 = dize_coz(off)
    toplam += 1
    if s2 is None:
        kirik += 1
        if len(ornek_kirik) < 5:
            ornek_kirik.append((va_hex, nm))
    else:
        va2 = BASE + rva + (off - roff)
        if va2 in env_va:
            isabet += 1
        elif len(ornek_disi) < 8:
            ornek_disi.append((hex(va2), s2.decode('latin-1'), uz2, len(s2)))
print(f"uzun isimlerden sonraki dize: {toplam} test · envanter-isabetli: {isabet} "
      f"· yazdırılamaz: {kirik}")
print("kırık örnekleri:", ornek_kirik)
print("envanter-dışı örnekleri:", ornek_disi)
