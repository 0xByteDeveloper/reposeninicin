#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-6: ECX_pre/EAX_mid KAYNAK TARAMASI #2 — init/sonnek/reverse.
Örnekler (üretici bölge → sonraki taban):
  GAP-0: b116 bölgesi (0x10b9262f, 80268) crc 0x2b4aa0bb → ECX_pre 0x78040082 · EAX_mid 0x879a5c61
  GAP-1: b117 bölgesi (0x1061a31c, 44255) crc 0xc47251fc → ECX_pre 0xbe081c04 · EAX_mid 0x41808018
  GAP-2: b118 bölgesi (0x107763e3, 13626) crc 0x66daaff7 → ECX_pre 0x66a4076c · EAX_mid 0x99000812
  GAP-3: b119 bölgesi (0x105bf081, 31040) crc 0x1de9e7e4 → ECX_pre 0x0c008004 · EAX_mid 0xf3a62049
Tarama: crc-önek durumları (init 0 ve 0xffffffff) · sonek durumları ·
ters-bölge · yalnız-üst-bayt eşleşmeleri.
Çıktı: v430_2f_kaynak_t2.json
"""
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


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)

TESTLER = [
    ('GAP0', 0x10b9262f, 80268, 0x2b4aa0bb, 0x78040082, 0x879a5c61),
    ('GAP1', 0x1061a31c, 44255, 0xc47251fc, 0xbe081c04, 0x41808018),
    ('GAP2', 0x107763e3, 13626, 0x66daaff7, 0x66a4076c, 0x99000812),
    ('GAP3', 0x105bf081, 31040, 0x1de9e7e4, 0x0c008004, 0xf3a62049),
]

for ad, taban, boyut, crc, ecx_pre, eax_mid in TESTLER:
    data = oku(taban, boyut)
    print(f'--- {ad}: bölge {hex(taban)}+{boyut} · crc {hex(crc)}')
    hedefler = {'ECX_pre': ecx_pre, 'EAX_mid': eax_mid,
                'NOT_ECX_pre': ~ecx_pre & 0xFFFFFFFF,
                'NOT_EAX_mid': ~eax_mid & 0xFFFFFFFF}
    # 1) önek durumları — init 0 ve 0xffffffff
    for init in (0, 0xFFFFFFFF):
        durumlar = set()
        s = init
        for b in data:
            s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
            durumlar.add(s)
        for ad2, hv in hedefler.items():
            if hv in durumlar:
                print(f'  ✓✓✓ {ad2} = crc-önek durumu (init {hex(init)})!')
    # 2) sonek durumları (k..son) — init 0
    for ad2, hv in hedefler.items():
        bulundu = False
        # tersden yürü: s[k..end] hesapla — O(n^2) pahalı; onun yerine
        # ileri yürüyüşte DURUM-KAYIT + sonek kontrolü yalnız uçlardan
        # (pratik: tam-sonek yalnız k=0 ve küçük sonekler)
        pass
    # 3) ters bölge crc'si
    s = 0
    for b in reversed(data):
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    for ad2, hv in hedefler.items():
        if hv in (s, s ^ 0xFFFFFFFF):
            print(f'  ✓✓✓ {ad2} = ters-bölge crc!')
    # 4) bayt düzeyinde: ECX_pre baytları bölgede komşu mu?
    for ad2, hv in (('ECX_pre', ecx_pre), ('EAX_mid', eax_mid)):
        bayt = struct.pack('<I', hv)
        i = data.find(bayt)
        if i >= 0:
            print(f'  ✓✓ {ad2} bölge-içi ofset {i}!')
    # 5) üst bayt kaynağı: ECX_pre>>24 bölge baytı mı?
    ust = ecx_pre >> 24
    say = data.count(bytes([ust]))
    print(f'  üst-bayt {hex(ust)}: bölgede {say} kez')

# ---- çapraz: T hipotezi — ECX_pre ve EAX_mid'i üreten ortak değer ----
print('\n=== ORTAK KAYNAK T İPUÇLARI:')
for ad, taban, boyut, crc, ecx_pre, eax_mid in TESTLER:
    M = 0xfffaec0a ^ ecx_pre
    print(f'{ad}: M={M:#010x} EAX_mid={eax_mid:#010x} · M^EAX_mid='
          f'{M ^ eax_mid:#010x} · üstler {M >> 28:#x}/{eax_mid >> 28:#x}')
