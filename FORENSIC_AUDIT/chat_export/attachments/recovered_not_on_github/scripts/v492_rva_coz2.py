#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 RE-2: çökme zincirinin üst katları — 0x1520/0x1590/0xb5430 çözümle,
0x1110'un fonksiyon başını bul, xref'leri tara, .data göstergelerine bak."""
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

def coz(rva, geri=0, ileri=64, isaret=None):
    off = rva_to_off(rva)
    if off is None:
        print(f'  RVA {rva:08X} boolum disi')
        return
    bas = max(0, off - geri)
    kod = ham[bas:off + ileri]
    for ins in md.disasm(kod, rva - geri):
        y = ' <<<' if isaret and ins.address == isaret else ''
        print(f'  {ins.address:08X}: {ins.bytes.hex():<18s} {ins.mnemonic} {ins.op_str}{y}')
        if ins.address > rva + ileri - 16:
            break

print('===== 0x1520 (sarmalayici — arg donusturucu) =====')
coz(0x1520, geri=0, ileri=64)

print('\n===== 0x1590 (ilerletici/cozucu?) =====')
coz(0x1590, geri=0, ileri=80)

print('\n===== 0xb5430 (0xA2963 oncesi cagri) =====')
coz(0xb5430, geri=0, ileri=96)

print('\n===== 0x1110 fonksiyonunun BASI (int3 taranir) =====')
off = rva_to_off(0x1110)
i = off
while i > 0x1000 and ham[i-1] != 0xCC:
    i -= 1
fonk_bas_rva = 0x1110 - (off - i)
print(f'  fonksiyon basi ~ RVA {fonk_bas_rva:08X}')
coz(fonk_bas_rva, geri=0, ileri=90)

print('\n===== .data 0x1012284C (push edilen adres — 0x12284C RVA) =====')
off = rva_to_off(0x12284C)
print('  baytlar:', ham[off:off+48].hex())
print('  ascii  :', repr(ham[off:off+48]))
print('\n===== global 0x10152dd4 / 0x10152d58 (0x152dd4/0x152d58 RVA) =====')
for g in (0x152dd4, 0x152d58):
    off = rva_to_off(g)
    print(f'  {g:08X}:', ham[off:off+16].hex(), repr(ham[off:off+16]))

print('\n===== xref: 0x1110-fonksiyonunu kim cagiriyor? (E8 rel32 tara) =====')
hedefler = {fonk_bas_rva}
# tum .text boyunca E8/E9 ile dogrudan cagirilar
tarama = rva_to_off(0x1000)
tsp = rva_to_off(0x10AA21)
adet = 0
for o in range(tarama, min(tsp, len(ham) - 5)):
    if ham[o] == 0xE8:
        rel = struct.unpack_from('<i', ham, o + 1)[0]
        rva_buradan = 0x1000 + (o - tarama)
        if (rva_buradan + 5 + rel) in hedefler:
            print(f'  call @ RVA {rva_buradan:08X} -> {rva_buradan + 5 + rel:08X}')
            adet += 1
            if adet > 12:
                break
print(f'  (toplam {adet} dogrudan cagiri)')
