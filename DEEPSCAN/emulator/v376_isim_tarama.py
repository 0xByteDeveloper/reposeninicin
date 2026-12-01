#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-E: İSİM TABLOSU STATİK DEVİRT'U — V376'nın ana kapı açıcı bulgusu.

KDF (emülatör izinden çözüldü, 21-talimat VMP döngüsü):
  dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]
  SEED = 0x37A93A62 (MOB; her iterasyonda mov eax,SEED ile yeniden yüklenir)
  çıkış: dec[i] == 0 (je) — NUL sonlandırmalı; üst sınır 0x104
  isimler blob içinde DAĞINIK (kernel32@0x6dfb5f, ntdll@0xbd490c)

Bu script: TÜM bölüm baytlarını her ofsetten çözüp geçerli isim adaylarını
toplar → şifreli isim tablosunun TAM envanteri (statik, koşusuz).
"""
import struct
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
M32 = 0xFFFFFFFF

def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

# anahtar bayt akışı (i → key byte) — bir kez hesapla
KEY = bytes(((rol32(SEED, i) & 0xFF) + i) & 0xFF for i in range(264))

def coz(data, off):
    """off'ten başlayan şifreli ismi çöz → (string, uzunluk) veya None"""
    out = bytearray()
    for i in range(260):
        b = data[off + i]
        d = KEY[i] ^ b
        if d == 0:
            if len(out) < 3:
                return None
            return bytes(out), i + 1
        out.append(d)
        if not (0x20 < d < 0x7f):
            return None
        if i > 200:
            return None
    return None

def isim_gecerli(s):
    """API/modül ismi kalitesi: harf ile başlar, çoğunluk alfanümerik."""
    if not s or not s[:1].isalpha():
        return False
    harf = sum(1 for c in s if c.isalnum())
    return harf / len(s) >= 0.7

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
print("Bölümler:")
for s in pe.sections:
    print(f"  {s.Name.decode(errors='replace').rstrip(chr(0)):<10} RVA=0x{s.VirtualAddress:08x} "
          f"RSZ=0x{s.SizeOfRawData:08x} ROFF=0x{s.PointerToRawData:08x}")

bulunan = []
for s in pe.sections:
    if s.SizeOfRawData == 0:
        continue
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    lo, hi = s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData
    for off in range(lo, hi - 8):
        r = coz(data, off)
        if r and isim_gecerli(r[0].decode('latin-1')):
            va = 0x10000000 + s.VirtualAddress + (off - lo)
            bulunan.append((va, nm, r[0].decode('latin-1'), r[1]))

print(f"\n=== BULUNAN İSİMLER: {len(bulunan)} ===")
for va, sec, isim, uz in bulunan:
    print(f"  0x{va:08x} [{sec:<9}] ({uz:3d}) {isim}")

# bilinen isimlerin kontrolü
print("\n=== DOĞRULAMA ===")
for beklenen_va, beklenen in ((0x106dfb5f, 'kernel32.dll'), (0x10bd490c, 'ntdll.dll')):
    hit = [b for b in bulunan if b[0] == beklenen_va]
    print(f"  0x{beklenen_va:08x}: {'BULUNDU: ' + hit[0][2] if hit else 'YOK!'} (beklenen: {beklenen})")
