#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 5 — UNPACKED dll'de tarayıcı zincirinin statik çözümlemesi:
+0x5cda0 (tarayıcı), +0x75361/+075364 (çöken yer), +0x69DA0 / +0xCCFBD (çağıranlar).
Amaç: tarama aralığı mantığı (this+4/this+8?) ve NULL zincirinin kökü."""
import sys
import pefile
from capstone import *

DLL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
pe = pefile.PE(DLL)
print('ImageBase:', hex(pe.OPTIONAL_HEADER.ImageBase), 'SizeOfImage:', hex(pe.OPTIONAL_HEADER.SizeOfImage))
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def coz(rva, n, baslik):
    print(f'\n===== {baslik} (RVA {rva:#x}) =====')
    try:
        d = pe.get_data(rva, n)
    except Exception as e:
        print('okunamadı:', e); return
    for i in md.disasm(d, rva):
        ek = ''
        # call/jmp hedeflerini RVA olarak etiketle
        if i.mnemonic in ('call', 'jmp') and i.op_str.startswith('0x'):
            t = int(i.op_str, 16)
            ek = f'  → hedef RVA {t:#x}'
        print(f'{i.address:#x}: {i.mnemonic} {i.op_str}{ek}')
        if i.address > rva + n - 16: break

# tarayıcı fonksiyon gövdesi
coz(0x5cda0, 260, 'TARAYICI +0x5cda0')
# çöken bölge
coz(0x75320, 140, 'ÇÖKME BÖLGESİ +0x75320..+0x753ac')
# çağıranlar
coz(0x69d90, 80, 'ÇAĞIRAN-1 +0x69d90')
coz(0xccf9d, 80, 'ÇAĞIRAN-2 +0xccf9d')
