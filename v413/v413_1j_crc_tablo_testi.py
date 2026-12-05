#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1j: AKIŞLAR = BEKLENEN-CRC TABLOSU MU? (statik hipotez testi)
Hipotez: gizemli fazın akışları (A/B/C/D + ~20 küçük segment) süpürmenin 197
hesaplanan CRC'siyle karşılaştırılacak BEKLENEN değerleri (veya tümleyenlerini)
taşıyor olabilir.
Test: 197 CRC değerini ve ikinin-tümleyenlerini akış bölgelerinde ara (dword,
tüm hizalar). Eşleşme oranı yüksek → akışlar = beklenen-CRC tablosu.
"""
import json
import struct

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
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

# akış segmentleri (1c çıktısından) + genişletilmiş çevre
AKISLAR = [
    (0x10569940, 0x10569d60), (0x10571cd0, 0x10571f90),
    (0x1057cee0, 0x1057d1e0), (0x1057d290, 0x1057d350),
    (0x1059c1e0, 0x1059c740), (0x105a1810, 0x105a2070),
    (0x105ade40, 0x105ae170), (0x105b7f70, 0x105b86a0),
    (0x105ba370, 0x105ba710), (0x105c62a0, 0x105c6790),
    (0x105d4b80, 0x105d4f70), (0x105e5aa0, 0x105e5f30),
    (0x106035f0, 0x10603d90), (0x10607a70, 0x10607b80),
    (0x106295a0, 0x10629990), (0x106b58c0, 0x106b5f30),
    (0x106cf780, 0x106cf7f0), (0x106d1ec0, 0x106d1f30),
    (0x10702d40, 0x10703350), (0x1076fe00, 0x10770330),
    (0x10778bd0, 0x107794a0), (0x10782260, 0x10782740),
    (0x10b72860, 0x10b72be0), (0x10b82100, 0x10b825e0),
    (0x10b852a0, 0x10b85730), (0x10b86200, 0x10b86680),
    (0x10bd62f0, 0x10bd6cd0), (0x10becc00, 0x10bed080),
]
# okuma sayısı yüksek olanlar önce (A/B/C ana)
AKISLAR.sort(key=lambda x: -(x[1]-x[0]))

crc_kayit = json.load(open(f'{W}/v411k1_crc_write.json'))
crc197 = [int(r[7], 16) for r in crc_kayit]      # ECX = CRC (v411_2a formatına göre kontrol)
# format kontrolü: [insn, eip, addr, size, value, eax, ebx, ecx(crc?)] — doğrula:
print('kayıt örneği:', crc_kayit[0])
crc197 = [int(r[4], 16) for r in crc_kayit]       # value = CRC (0x2f7b58'e yazılan)
print('ilk 3 CRC:', [hex(c) for c in crc197[:3]])

crc_set = set(crc197)
tum_set = set(c ^ 0xFFFFFFFF for c in crc197)
neg_set = set((-c) & 0xFFFFFFFF for c in crc197)

top_es = 0
top_bolge = 0
for lo, hi in AKISLAR:
    off = va2off(lo)
    if off is None:
        continue
    n = hi - lo
    veri = D[off:off+n]
    es = 0
    ornek = []
    for i in range(n - 4):
        v = struct.unpack_from('<I', veri, i)[0]
        if v in crc_set:
            es += 1
            ornek.append(('CRC', hex(lo + i), hex(v)))
        elif v in tum_set:
            es += 1
            ornek.append(('TUM', hex(lo + i), hex(v)))
        elif v in neg_set:
            es += 1
            ornek.append(('NEG', hex(lo + i), hex(v)))
    if es:
        print(f'[{hex(lo)}, {hex(hi)}): {es} eşleşme')
        for t, a, v in ornek[:6]:
            print(f'    {t} @ {a} = {v}')
    top_es += es
    top_bolge += 1

print(f'\nTOPLAM: {top_es} eşleşme / {len(crc197)} CRC × (3 form) — {top_bolge} segment tarandı')
print('SONUÇ:', 'HIPOTEZ DESTEKLENDİ' if top_es > 20 else 'HIPOTEZ DESTEKLENMEDİ (akışlar düz CRC tablosu değil)')
