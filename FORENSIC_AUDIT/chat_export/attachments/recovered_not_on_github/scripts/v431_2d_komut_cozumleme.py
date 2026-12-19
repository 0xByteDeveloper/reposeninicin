#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2d: ÜRETİCİ ZİNCİRİ KOMUT ÇÖZÜMLEMESİ — capstone ile EIP'lerdeki
gerçek x86 komutları. Zincir EIP'leri (GAP-4 geri-dilimi):
  0x106a0e6c (not ecx — NOT1) · 0x106a0e62 · 0x1055c366 · 0x1055c364 ·
  0x1055c362 · 0x1073c2e4 · 0x1073c2e0 · 0x105ed51a · 0x105ed512 ·
  0x105ed509
Ek: kelebek siteleri 0x106db7cc (not eax) · 0x105c5972 (xor).
Bölüm tablosu + oku + disassemble (16 komut geriye doğru bağlam dahil).
Çıktı: v431_2d_komut_cozumleme.json
"""
import json
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
print('BÖLÜM TABLOSU:')
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode()
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))
    print(f'  {ad:10s} VA={va:#010x} VSZ={vsz:#x} RSZ={rsz:#x} RP={rp:#x}')
ILK = min(b[1] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for ad, va, vsz, rsz, rp in BOL:
        if va <= img < va + max(vsz, rsz):
            d = img - va
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


md = Cs(CS_ARCH_X86, CS_MODE_32)
EIPLER = [
    (0x106a0e6c, 'NOT1 — ECX_mid=NOT(ECX_pre) (kelebek)'),
    (0x106a0e62, 'tohum+0x605aa20 adımı'),
    (0x1055c366, 'tohum oluşumu +0x513f5'),
    (0x1055c364, 'not adımı'),
    (0x1055c362, 'inc adımı'),
    (0x1073c2e4, '2x+1 adımı (LFSR-tarzı)'),
    (0x1073c2e0, '+0x43cb2bf6 adımı'),
    (0x105ed51a, '+0xefa086ed adımı'),
    (0x105ed512, '+0x4ca8e712 adımı'),
    (0x105ed509, '+0x15 adımı'),
    (0x106db7cc, 'NOT2 — EAX_final=NOT(EAX_mid) (kelebek)'),
    (0x105c5972, 'XOR — RVA (kelebek)'),
]
SONUC = []
for eip, not_ in EIPLER:
    # 32 bayt geriye + hedef: bağlam içinde çözümle
    ger = 24
    kod = oku(eip - ger, ger + 16)
    satirlar = []
    for insn in md.disasm(kod, eip - ger):
        isaretle = '>>>' if insn.address <= eip < insn.address + insn.size \
            else '   '
        satirlar.append({'adres': hex(insn.address), 'komut': insn.mnemonic,
                         'operand': insn.op_str,
                         'hedef': insn.address == eip})
        print(f'  {isaretle} {insn.address:#010x}: {insn.mnemonic:8s} '
              f'{insn.op_str}'
              + (f'   ← {not_}' if insn.address == eip else ''))
    SONUC.append({'eip': hex(eip), 'not': not_, 'komutlar': satirlar})
    print()

json.dump(SONUC, open('/home/z/my-project/work/v393/v431_2d_komut_cozumleme.json',
                      'w'), indent=1)
print('→ v431_2d_komut_cozumleme.json')
