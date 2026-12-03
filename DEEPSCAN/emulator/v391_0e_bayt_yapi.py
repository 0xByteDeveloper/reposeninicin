#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0e: BAYT-DÜZEYİ YAPI İNCELEMESİ.
(1) Gerçek isim blob'larının çevresi: önek baytı? sonrası ne?
(2) Kısa isabetlerin çevresi: yapı var mı, rastgele mi?
(3) Sayısal fazlalığın kaynağı: gerçek isim blob'larının İÇİNDEN gelen
    yanlış hizalı çözülmeler mi? (kontrol taramaları bunları üretemez —
    çünkü yanlış SEED'de isim şifresi de çözülmez, hizasız çözmeler
    tamamen rastgele olur; doğru SEED'de isim şifreli baytları KEY ile
    xorianır → hizasız taramalar KEY⊕KEY yapısı görür → fazlalık!)
"""
import json, struct, re
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
env.sort(key=lambda e: int(e[0], 16))

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData


def va2off(va):
    return roff + (va - BASE - rva)


def key_stream(seed):
    def rol32(x, n):
        n &= 31
        return ((x << n) | (x >> (32 - n))) & M32 if n else x
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(264))


KEY = key_stream(SEED)


def coz(va, n):
    o = va2off(va)
    return bytes(KEY[i] ^ data[o + i] for i in range(n))


print("=== (1) GERÇEK İSİM BLOB YAPISI (10 örnek) ===")
for va_hex, sec, nm, uz in [e for e in env if len(e[2]) > 5][:10]:
    va = int(va_hex, 16)
    o = va2off(va)
    once = data[o - 8:o]            # önceki 8 bayt (ham)
    sonra = data[o + uz:o + uz + 8]  # NUL sonrası 8 bayt (ham)
    print(f"{va_hex} {nm[:24]:24s} önce={once.hex(' ')} · sonra={sonra.hex(' ')}")

print("\n=== (2) KISA İSABET YAPISI (10 örnek) ===")
for va_hex, sec, nm, uz in [e for e in env if len(e[2]) <= 5][:10]:
    va = int(va_hex, 16)
    o = va2off(va)
    once = data[o - 8:o]
    sonra = data[o + uz:o + uz + 8]
    print(f"{va_hex} {nm:8s} uz={uz} önce={once.hex(' ')} · sonra={sonra.hex(' ')}")

print("\n=== (3) HİZASIZ-FAZLALIK HİPOTEZİ ===")
# her UZUN isim blob'u için: blob içindeki her kaydırmalı başlangıçtan
# çözme dene (kendi KEY dizisiyle) — kısa geçerli isim çıkıyor mu?
KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')
kaynaktan = 0
for va_hex, sec, nm, uz in [e for e in env if len(e[2]) > 5]:
    va = int(va_hex, 16)
    o = va2off(va)
    for kay in range(1, min(uz - 4, 30)):  # blob içi kaymalar
        dl = []
        for i in range(64):
            if o + kay + i >= len(data):
                break
            d = KEY[i] ^ data[o + kay + i]
            if d == 0:
                if len(dl) >= 4 and KELIME.match(bytes(dl)):
                    kaynaktan += 1
                break
            if not (0x20 < d < 0x7f):
                break
            dl.append(d)
print(f"uzun-blob içi hizasız başlangıçlardan geçerli kısa isim: {kaynaktan} adet")

# karşılaştırma: rastgele bölgelerden aynı sayıda başlangıç
import random
random.seed(1)
rast = 0
den = 0
for _ in range(500000):
    off = random.randrange(roff, roff + rsz - 70)
    dl = []
    den += 1
    for i in range(64):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            if len(dl) >= 4 and KELIME.match(bytes(dl)):
                rast += 1
            break
        if not (0x20 < d < 0x7f):
            break
        dl.append(d)
print(f"rastgele {den:,} başlangıçtan geçerli kısa isim: {rast} adet "
      f"(oran {rast/den:.2e}/bayt · 7MB'da beklenen ≈ {rast/den*rsz:.0f})")
