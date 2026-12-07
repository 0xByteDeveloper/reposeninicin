#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-5: ECX_pre / EAX_final KAYNAĞI — crc-yuvarlama durumu taraması.
Bilinen: RVA = ECX_pre ^ EAX_final (kanıtlandı). ECX_pre (0xbe081c04/
0x66a4076c) ve EAX_final (0xbe7f7fe7/0x66fff7ed) bölge baytlarından
geliyor olabilir.
Hipotez: bunlar bölgenin crc-yuvarlama durumları (s_k, k. bayt sonrası,
final-xor'suz veya xor'lu). B117 bölgesi (44.255 bayt) ve B118 bölgesi
(13.626 bayt) üzerinde TÜM ön-ek durumları taranır.
Çıktı: v430_2e_crc_durum.json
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
    ('GAP1→b118', 0x1061a31c, 44255,          # b117 bölgesi
     {'ECX_pre': 0xbe081c04, 'EAX_final': 0xbe7f7fe7,
      'EAX_mid': 0x41808018, 'ECX_mid': 0x41f7e3fb}),
    ('GAP2→b119', 0x107763e3, 13626,          # b118 bölgesi
     {'ECX_pre': 0x66a4076c, 'EAX_final': 0x66fff7ed,
      'EAX_mid': 0x99000812, 'ECX_mid': 0x995bf893}),
]

for ad, taban, boyut, hedefler in TESTLER:
    data = oku(taban, boyut)
    print(f'--- {ad}: bölge {hex(taban)}+{boyut}')
    # tüm ön-ek durumları (s=0 başlangıç, final-xor YOK)
    durumlar = {}
    s = 0
    for k, b in enumerate(data, 1):
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
        durumlar[s] = k
        durumlar.setdefault(('xor', s ^ 0xFFFFFFFF), k)
    # ters: hedef değerleri ara
    for ad2, hv in hedefler.items():
        yer = durumlar.get(hv)
        print(f'  {ad2} {hex(hv)}: ön-ek durumu olarak '
              f'{"BULUNDU — k=" + str(yer) if yer else "yok"}')
    # final crc teyidi
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    print(f'  bölge crc (final-xor): {hex(s ^ 0xFFFFFFFF)}')
    # ek: 0xfffaec0a sabiti ve 0x34 — bölge-içi mi?
    print(f'  ECX_0 sabiti 0xfffaec0a bölge-içi aranıyor...')
    for v in (0xfffaec0a, 0x000513f5):
        bayt = struct.pack('<I', v)
        i = data.find(bayt)
        print(f'    {hex(v)}: {"ofset " + str(i) if i >= 0 else "yok"}')
