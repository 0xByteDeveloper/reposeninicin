#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-3b: İMLEC HANDLER GÖVDELERİ + SEÇİCİ-BAĞLAM STATİK ÇÖZÜMLEMESİ.
Kanıtlanmış imleç EIP'leri: 0x105e51dc (birincil 2B okuyucu) · 0x105c0ed0
(ikincil/ayna okuyucu). Gövdeler + komşuluk çözümlemesi (capstone):
  - yükleme şekli, imleç kaynağı (hangi yazmaç), marker denetimi izi
  - 0x105e51dc civarında marker karşılaştırması var mı (cmp/imm tag)
MOB .retard1'den statik çözümleme (dosya-düzeyi; runtime==statik V399-2a).
"""
import json
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

WORK = '/home/z/my-project/work'
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
RET1_VA, RET1_VS, RET1_RA = 0x10550000, 0x6b0320, 0x400


def oku(va, n):
    return MOB_F[RET1_RA + (va - RET1_VA): RET1_RA + (va - RET1_VA) + n]


def coz(va, n=96, geri=0):
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    data = oku(va - geri, n + geri)
    bas = va - geri
    return list(md.disasm(data, bas))


R = print
for hedef, ad in ((0x105e51dc, 'BİRİNCİL okuyucu (marker+birimler)'),
                  (0x105c0ed0, 'İKİNCİL okuyucu (ayna/double-read)')):
    R('=' * 70)
    R(f'{ad} @0x{hedef:08x} — gövde (32B önce + 96B):')
    for i in coz(hedef, 96, geri=32):
        isaret = ' <<<<' if i.address == hedef else ''
        R(f'  0x{i.address:08x}: {i.bytes.hex():20s} {i.mnemonic} {i.op_str}{isaret}')

# 0x105e51dc civarında marker sabiti (0x3a24) veya blok VA araması
R('=' * 70)
R('marker sabiti 0x3a24 / blok VA 0x10ba4c6b civar araması (0x105e4000-0x105e6000):')
bolum = oku(0x105e4000, 0x2000)
for pat, ad in ((bytes([0x24, 0x3a]), 'marker 0x3a24 (LE)'),
                (bytes.fromhex('6b4cba10'), 'VA 0x10ba4c6b LE'),
                (bytes.fromhex('694cba10'), 'VA 0x10ba4c69 LE')):
    pos = 0
    hit = 0
    while True:
        pos = bolum.find(pat, pos)
        if pos < 0:
            break
        R(f'  {ad} @0x{0x105e4000 + pos:08x}')
        hit += 1
        pos += 1
    if not hit:
        R(f'  {ad}: YOK')

# aynı arama imleç ikincil civarında
bolum2 = oku(0x105c0000, 0x4000)
R('0x105c0000-0x105c4000 bölgesinde:')
for pat, ad in ((bytes([0x24, 0x3a]), 'marker 0x3a24'),):
    pos = bolum2.find(pat)
    R(f'  {ad}: {"0x%08x" % (0x105c0000 + pos) if pos >= 0 else "YOK"}')
