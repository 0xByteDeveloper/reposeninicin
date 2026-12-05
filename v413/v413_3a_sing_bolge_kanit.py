#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-3a: SING BÖLGE LİSTESİ CRC-KANITLI TAMAMLANMA (Görev 3).
Yöntem: 
  (1) yaz_pencere'den [0x2f78ec] yazımları:
      - @EIP 0x10b4988e → bölge CRC sonucu
      - @EIP 0x10549235 → sonraki bölge TABANI
  (2) statik doğrulama: UNPACKED imajdan base'den koşan CRC32-aile hesabı,
      yazılan CRC'yi veren uzunluğu bul → (taban, uzunluk, CRC) kanıtlı bölge.
Önce bölge-3 ile yöntem kanıtı: [0x105d3cae, +25.683) CRC 0x66ca7cfc mi?
"""
import json
import struct

YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)

def crc32_aile(data, init=0):
    s = init
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return s & 0xFFFFFFFF

def crc32_aile_final_not(data, init=0):
    return (crc32_aile(data, init) ^ 0xFFFFFFFF) & 0xFFFFFFFF

def crc32_std(data):
    # standart zlib CRC-32 (init=0xFFFFFFFF, final NOT)
    s = 0xFFFFFFFF
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF

# ---- YÖNTEM KANITI: bölge-3 ----
taban, uzunluk, beklenen_crc = 0x105d3cae, 25683, 0x66ca7cfc
off = va2off(taban)
veri = D[off:off+uzunluk]
print(f'bölge-3: taban 0x{taban:08x} uzunluk {uzunluk:,} beklenen 0x{beklenen_crc:08x}')
print(f'  crc32_aile(init=0, final yok) : 0x{crc32_aile(veri):08x}')
print(f'  crc32_aile(init=0, final NOT) : 0x{crc32_aile_final_not(veri):08x}')
print(f'  crc32_std (zlib)              : 0x{crc32_std(veri):08x}')

# uzunluk taraması: koşan CRC, beklenen değeri hangi ofsette bulur?
print()
print('koşan CRC taraması (ilk eşleşme):')
for ad, fn in [('aile/init0', crc32_aile), ('aile/init0+NOT', crc32_aile_final_not),
               ('std', crc32_std)]:
    s = 0xFFFFFFFF if ad == 'std' else 0
    bulundu = None
    for i, b in enumerate(veri, 1):
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
        son = ((s ^ 0xFFFFFFFF) & 0xFFFFFFFF) if ad in ('aile/init0+NOT', 'std') else s
        if son == beklenen_crc:
            bulundu = i
            break
    print(f'  {ad}: eşleşme {bulundu:,} bayıtta' if bulundu else f'  {ad}: eşleşme YOK ({len(veri):,} içinde)')
