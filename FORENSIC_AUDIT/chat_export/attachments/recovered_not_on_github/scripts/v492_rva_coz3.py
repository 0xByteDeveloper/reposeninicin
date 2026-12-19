#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 RE-3: kök null-çağrı +0xC18C bağlamı + import tablosu + framework dizgeleri."""
import sys, struct
from capstone import *

DOSYA = '/home/z/my-project/download/TEK_PROJE/work/binaries/metin2-mobware-v3.UNPACKED.dll'
ham = open(DOSYA, 'rb').read()

e_lfanew = struct.unpack_from('<I', ham, 0x3C)[0]
nsec = struct.unpack_from('<H', ham, e_lfanew + 6)[0]
opt_size = struct.unpack_from('<H', ham, e_lfanew + 20)[0]
image_base = struct.unpack_from('<I', ham, e_lfanew + 24 + 28)[0]
sec_tab = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    off = sec_tab + i * 40
    ad = ham[off:off+8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rpa = struct.unpack_from('<IIII', ham, off + 8)
    bolumler.append((ad, va, vsz, rpa, rsz))

def rva_to_off(rva):
    for ad, va, vsz, rpa, rsz in bolumler:
        if va <= rva < va + max(vsz, rsz):
            if rpa == 0:
                return rva
            return rpa + (rva - va)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

print('===== 0xC18C kökü: fonksiyon başından çöz (int3 tara geri) =====')
off = rva_to_off(0xC18C)
i = off
while i > 0x1000 and ham[i-1] != 0xCC:
    i -= 1
fonk = 0xC18C - (off - i)
print(f'fonksiyon basi ~ RVA {fonk:08X}')
kod = ham[i:i + 400]
for ins in md.disasm(kod, fonk):
    y = ' <<<' if ins.address == 0xC18C else ''
    print(f'  {ins.address:08X}: {ins.bytes.hex():<18s} {ins.mnemonic} {ins.op_str}{y}')
    if ins.address > 0xC18C + 48:
        break

print('\n===== import tablosu (RVA 0xC000 boolumunde olabilir — directory oku) =====')
imp_rva = struct.unpack_from('<I', ham, e_lfanew + 24 + 96 + 8)[0]   # DataDirectory[1].Imports
imp_size = struct.unpack_from('<I', ham, e_lfanew + 24 + 96 + 12)[0]
print(f'import RVA={imp_rva:08X} boyut={imp_size}')
if imp_rva:
    off = rva_to_off(imp_rva)
    idx = 0
    while True:
        ilt, ts, fc, name_rva, iat = struct.unpack_from('<IIIII', ham, off + idx*20)
        if name_rva == 0:
            break
        noff = rva_to_off(name_rva)
        ad = ham[noff:noff+64].split(b'\x00')[0].decode('ascii', 'replace')
        print(f'  DLL: {ad}')
        idx += 1
        if idx > 40:
            break

print('\n===== framework dizgeleri: INSTANCES/FUNCTIONS/OnRender xrefleri =====')
# .text'te 0x1012284C gibi push edilen adresleri tara (68 xx xx xx xx)
tarama = rva_to_off(0x1000)
son_rva = 0x10AA21
hedef = image_base + 0x12284C
for o in range(tarama, min(rva_to_off(son_rva), len(ham)-5)):
    if ham[o] == 0x68:
        v = struct.unpack_from('<I', ham, o+1)[0]
        if v in (hedef, image_base+0x12285D, image_base+0x122870):
            rva_b = 0x1000 + (o - tarama)
            print(f'  push @ RVA {rva_b:08X}: 0x{v:08X}')
