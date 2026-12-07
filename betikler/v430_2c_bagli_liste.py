#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-3: BAĞLI-LİSTE HİPOTEZİ — taban[n+1] bölge[n] içinde gömülü mü?
Test: her bölge[n]'nin baytları içinde taban[n+1] (LE 4-bayt) ara —
doğrudan ve basit dönüşümlü (xor crc[n] · +crc · rol/ror 8/16 · bswap).
Bulunursa: bağlı-liste kanıtı (üretici yalnız DEKODER).
Bulunamazsa: taban hesaplanır (VM aritmetiği) — ek örnek gerekir.
Çıktı: v430_2c_bagli_liste.json
"""
import json
import struct

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


ZINCIR = [
    ('b117', 0x1061a31c, 44255, 0xc47251fc, 0x107763e3),
    ('b118', 0x107763e3, 13626, 0x66daaff7, 0x105bf081),
    ('b119', 0x105bf081, 31040, 0x1de9e7e4, 0x10595fb2),
]
M32 = 0xFFFFFFFF


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


def bswap(v):
    return struct.unpack('<I', struct.pack('>I', v))[0]


sonuc = {}
for ad, taban_n, boyut, crc, taban_np1 in ZINCIR:
    data = oku(taban_n, boyut)
    adaylar = {
        'direkt': taban_np1,
        'xor_crc': taban_np1 ^ crc,
        'xor_crc_not': taban_np1 ^ (~crc & M32),
        'add_crc': (taban_np1 + crc) & M32,
        'sub_crc': (taban_np1 - crc) & M32,
        'crc_sub': (crc - taban_np1) & M32,
        'bswap': bswap(taban_np1),
        'rol8': rol(taban_np1, 8),
        'ror8': rol(taban_np1, 24),
        'rol16': rol(taban_np1, 16),
        'rva_direkt': taban_np1 & 0xFFFFFF,
        'rva_xor_crc': (taban_np1 & 0xFFFFFF) ^ crc,
    }
    print(f'--- {ad} (bölge {hex(taban_n)}+{boyut} · crc {hex(crc)} · '
          f'aranan taban[n+1] {hex(taban_np1)}):')
    kayit = {}
    for ad2, v in adaylar.items():
        bayt = struct.pack('<I', v)
        idx = data.find(bayt)
        kayit[ad2] = {'deger': hex(v), 'konum': idx}
        if idx >= 0:
            print(f'  ✓✓ {ad2} ({hex(v)}): bölge-içi ofset {idx} '
                  f'(VA {hex(taban_n + idx)})')
    if not any(k['konum'] >= 0 for k in kayit.values()):
        print('  — hiçbir aday bulunamadı (bağlı-liste hipotezi RED)')
    sonuc[ad] = {'bölge': hex(taban_n), 'boyut': boyut, 'crc': hex(crc),
                 'taban_np1': hex(taban_np1), 'adaylar': kayit}

# ekstra: taban[n+1] baytları kısmi (2-bayt RVA parçaları) aranıyor mu?
print('\n--- kısmi arama (son 3 bayt RVA · LE 3-bayt):')
for ad, taban_n, boyut, crc, taban_np1 in ZINCIR:
    data = oku(taban_n, boyut)
    rva3 = struct.pack('<I', taban_np1)[:3]      # e3 63 77
    idxler = []
    i = data.find(rva3)
    while i >= 0 and len(idxler) < 5:
        idxler.append(i)
        i = data.find(rva3, i + 1)
    print(f'  {ad}: RVA-3bayt {rva3.hex()} → {len(idxler)} yer: {idxler}')

json.dump(sonuc, open('/home/z/my-project/work/v393/v430_2c_bagli_liste.json',
                      'w'), indent=1)
print('\n→ v430_2c_bagli_liste.json')
