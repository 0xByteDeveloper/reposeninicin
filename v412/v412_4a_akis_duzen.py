#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-4a: TANIMLAYICI AKIŞI STATİK ÇÖZÜMÜ (Görev 4 — adım 1: düzen keşfi).
Bilinen: akış [0x106f10dc, 0x106f14cd) ≈ 1009 B; bölge-1: bas=0x105d9984
son=0x105ddedd boyut=0x4559 crc=0xba42e463; okuyucu EIP 0x1070008f; EBX=0xef340745.
Yöntem: UNPACKED imajından akış baytlarını çıkar → bilinen değerleri ara
(düz / xor EBX / rolling) → kayıt düzenini belirle.
"""
import struct, json

UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
img = open(UNP, 'rb').read()

# --- PE bölüm eşlemesi (Y263: RAW düzende, bölüm tablosuyla) ---
e_lfanew = struct.unpack('<I', img[0x3c:0x40])[0]
nsec = struct.unpack('<H', img[e_lfanew+6:e_lfanew+8])[0]
opt_sz = struct.unpack('<H', img[e_lfanew+20:e_lfanew+22])[0]
secs = []
so = e_lfanew + 24 + opt_sz
for i in range(nsec):
    o = so + i*40
    ad = img[o:o+8].rstrip(b'\0').decode('latin1')
    vsz, va, rsz, ro = struct.unpack('<IIII', img[o+8:o+24])
    secs.append((ad, va, vsz, ro, rsz))
    print(f'{ad:10s} VA=0x{va:08x} VSZ=0x{vsz:08x} RAW=0x{ro:08x} RSZ=0x{rsz:08x}')

BASE = 0x10000000
def va2off(va):
    rva = va - BASE
    for ad, sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

AKIS = 0x106f10dc
off = va2off(AKIS)
print(f'\nakış VA 0x{AKIS:08x} → dosya ofseti 0x{off:x}')
blob = img[off:off+0x3f1]
print('ilk 128 bayt:', blob[:128].hex())

# --- bilinen değerleri ara ---
bilinen = {
    'bolge1_bas': 0x105d9984, 'bolge1_son': 0x105ddedd,
    'bolge1_crc': 0xba42e463, 'bolge1_boyut': 0x4559,
    'anahtar_ebx': 0xef340745, 'bolge2_bas': 0x10589791,
    'bolge2_crc': 0xbf20f499,
}
print('\n== düz dword arama ==')
for ad, v in bilinen.items():
    b = struct.pack('<I', v)
    p = blob.find(b)
    print(f'  {ad}: {"BULUNDU @"+str(p) if p>=0 else "yok"}')

print('\n== xor-EBX dword arama ==')
for ad, v in bilinen.items():
    b = struct.pack('<I', v ^ 0xef340745)
    p = blob.find(b)
    print(f'  {ad}: {"BULUNDU @"+str(p) if p>=0 else "yok"}')

# --- (byte,dword) ve (dword,byte) ayrıştırmaları: ilk 12 kayıt ---
print('\n== (dword,byte) ilk 12: dword' ' ==')
for i in range(12):
    dw = struct.unpack('<I', blob[i*5:i*5+4])[0]
    by = blob[i*5+4]
    print(f'  r{i}: dword=0x{dw:08x} byte=0x{by:02x}   (byte,dword: dw2=0x{struct.unpack("<I", blob[i*5+1:i*5+5])[0]:08x} by2=0x{blob[i*5]:02x})')

# xor-EBX ile çözülmüş dword'lar
print('\n== (dword,byte) xor-EBX ilk 12 ==')
for i in range(12):
    dw = struct.unpack('<I', blob[i*5:i*5+4])[0] ^ 0xef340745
    by = blob[i*5+4]
    print(f'  r{i}: dword=0x{dw:08x} byte=0x{by:02x}')
