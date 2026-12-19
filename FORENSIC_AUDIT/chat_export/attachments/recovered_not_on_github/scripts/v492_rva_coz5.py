#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 RE-5: 0x101529A8 yuvasi — dumperdeki deger + kim yaziyor (mov [addr])?
+ yuva cevresi (fonksiyon tablosu mu?)"""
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

print('===== 0x1529A8 yuvasinin dumperdeki degeri =====')
off = rva_to_off(0x1529A8)
print('bayt:', ham[off-32:off+32].hex(' '))
print('yuva degeri:', hex(struct.unpack_from('<I', ham, off)[0]))
print('\n===== yuva cevresi (0x152980..0x1529C0 — fonksiyon tablosu?) =====')
for rva in range(0x152980, 0x1529C0, 4):
    o = rva_to_off(rva)
    v = struct.unpack_from('<I', ham, o)[0]
    print(f'  [{rva:08X}] = {v:08X}', end='')
    # .text icinde mi?
    if 0x1000 <= v - image_base < 0x10AA21:
        print(f'  -> .text+{(v - image_base):08X}')
    else:
        print()

print('\n===== .text icinde 0x101529A8 yazma/okuma taramasi =====')
hedef = struct.pack('<I', 0x101529A8)
# yaygin opkodlar: A3 (mov [addr],eax), 89 05, C7 05, A1 (mov eax,[addr]), 8B 0D, FF 15...
tarama_b, tarama_s = 0x1000, 0x10AA21
ob, os_ = rva_to_off(tarama_b), rva_to_off(tarama_s)
idx = 0
for o in range(ob, min(os_, len(ham) - 6)):
    # hedef adresi gecen herhangi bir komut — kaba tara: 4-byte adres eslesmesi
    j = ham.find(hedef, o, min(os_, len(ham)))
    if j < 0:
        break
    rva_b = tarama_b + (j - ob)
    # ondeki bayt/opkod
    print(f'  RVA {rva_b:08X}: bayt {ham[j-2:j+6].hex(" ")}')
    idx += 1
    o = j + 1
    if idx > 20:
        break
