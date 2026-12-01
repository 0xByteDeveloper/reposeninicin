#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-4: X-yazıcı talimatların disasm'i + akış slotu (0x2f7b58) okuma-zinciri.
X1 yazıcı @0x10be11ef, X2 @0x105b884c/0x10b8f6c6, X3 @0x10735327, D1 @0x105512a5.
"""
import json
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V374 = '/home/z/my-project/work/v374'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def dis(va, back=0, n=80):
    start = va - back
    off = rva2off(start - BASE)
    if off is None: return f'  {start:#x} <dosya dışı>'
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    return '\n'.join(f"  {i.address:08x}  {i.bytes.hex():<20} {i.mnemonic} {i.op_str}"
                     for i in md.disasm(data[off:off+n], start))

for ad, ad3, etiket in [(0x10be11ef, 96, 'X1 YAZICI'),
                        (0x105b884c, 96, 'X2 YAZICI-1'),
                        (0x10b8f6c6, 64, 'X2 YAZICI-2'),
                        (0x10735327, 96, 'X3 YAZICI'),
                        (0x105512a5, 48, 'D1/vAdd YAZICI')]:
    print(f"=== {etiket} @0x{ad:08x} ({ad3} bayt geriye) ===")
    print(dis(ad, ad3))
    print()

# Akış slotu 0x2f7b58 okumaları — X1 yazımından önceki pencere
R = json.load(open(f'{V374}/mvadd_olay_okuma.json'))
print("=== Akış slotu [0x2f7b58] okumaları (#123,190,000-#123,218,000) ===")
for r in R:
    if r[1] == '0x2f7b58' and 123_190_000 < r[0] < 123_218_000:
        print(f"  #{r[0]:,} [0x2f7b58]={r[2]} EIP={r[3]}")

print("\n=== 0x2f7b44/0x2f7b3c/0x2f7b38 slota SON yazmalar (X yazıcılarının girdileri) ===")
Y = json.load(open(f'{V374}/mvadd_olay_yazma.json'))
hedef = {'0x2f7b44': [], '0x2f7b3c': [], '0x2f7b38': []}
for y in Y:
    if y[1] in hedef and 123_200_000 < y[0] < 123_218_000:
        hedef[y[1]].append(y)
for k, v in hedef.items():
    print(f"  {k}: {[(f'#{y[0]:,}', y[3], y[4]) for y in v[:8]]}")
