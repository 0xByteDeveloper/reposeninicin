#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-1-STATİK: SING .UzA2 + MOB .retard1 içinde CRC32^K S-kutusu taraması.
Soru: SING'in çalışma-zamanı S-kutusu (en sıcak sayfa 0x10564000, 5.89M okuma)
statik dosyada nerede ve K sabiti ne? (Aile: S[i]=CRC_tab[i]^K, koşuda ^K iptal)
Tarama: her 4-bayt hizalı konumda K=win[0]^TAB[0] adayı → 256 giriş doğrula.
"""
import struct

WORK = '/home/z/my-project/work'
SING_F = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()

TAB = [0] * 256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c

SECTIONS = {
    'SING': {'dosya': SING_F, 'bölümler': [
        ('.text', 0x10001000, 0x84f64, 0x6f1800),
        ('.rdata', 0x10086000, 0xd29c8, 0x776800),
        ('.data', 0x10159000, 0x5c23c, 0x849200),
        ('.UzA0', 0x101b6000, 0x34e883, 0x8a4c00),
        ('.UzA1', 0x10505000, 0x764, 0x8a4800),
        ('.UzA2', 0x10506000, 0x6f01b0, 0xc00)]},
    'MOB': {'dosya': MOB_F, 'bölümler': [
        ('.text', 0x10001000, 0x109a21, 0x6b1000),
        ('.rdata', 0x1010b000, 0x27642, 0x7bac00),
        ('.data', 0x10133000, 0x20734, 0x7e2400),
        ('.retard0', 0x10154000, 0x3fbe0d, 0x800e00),
        ('.retard1', 0x10550000, 0x6b0320, 0x400)]},
}

for img, info in SECTIONS.items():
    dosya = info['dosya']
    print(f'=== {img} — CRC32^K S-kutusu taraması (4-bayt hizalı) ===')
    toplam = 0
    for ad, va, vs, ra in info['bölümler']:
        hits = []
        for off in range(0, vs - 1024, 4):
            k = struct.unpack_from('<I', dosya, ra + off)[0] ^ TAB[0]
            if k == 0:
                continue
            ok = True
            for i in range(1, 256):
                if struct.unpack_from('<I', dosya, ra + off + 4 * i)[0] != (TAB[i] ^ k):
                    ok = False
                    break
            if ok:
                hits.append((va + off, k))
        if hits:
            for hva, k in hits:
                print(f'  {ad}: S-kutusu @0x{hva:08x} · K={k:#010x}')
                toplam += 1
    print(f'  toplam: {toplam}')
