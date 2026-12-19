#!/usr/bin/env python3
"""V499 — DLL'e aynı batarya yaması (DLL'in kendi VMP stub'ı da CPUID bakar)."""
import hashlib
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

KAYNAK = '/home/z/my-project/work/v499/mobware-external/metin2-mobware-v3.dll'
HEDEF  = '/home/z/my-project/download/metin2-mobware-v3.dll.VM499.dll'
PENCERE = 64

def batarya_mi(buf, p):
    son = min(len(buf), p + 2 + PENCERE)
    var_eax = var_ebx = var_ecx = False
    for i in range(p + 2, son - 2):
        if buf[i] == 0x89:
            m = buf[i+1] & 0xF8
            if m == 0x40 and buf[i+2] == 0x0C: var_eax = True
            elif m == 0x58 and buf[i+2] == 0x08: var_ebx = True
            elif m == 0x48 and buf[i+2] == 0x04: var_ecx = True
    return var_eax and var_ebx and var_ecx

veri = bytearray(open(KAYNAK, 'rb').read())
print(f"kaynak: {len(veri)} B  SHA256={hashlib.sha256(bytes(veri)).hexdigest()}")

yamalar = []
i = 0
while True:
    i = veri.find(b'\x0f\xa2', i)
    if i < 0: break
    if batarya_mi(veri, i):
        yamalar.append(i)
    i += 2

for off in yamalar:
    veri[off:off+2] = b'\x31\xc9'

open(HEDEF, 'wb').write(bytes(veri))
print(f"batarya: {len(yamalar)}  → {HEDEF}")
print(f"yeni SHA256={hashlib.sha256(bytes(veri)).hexdigest()}")
print(f"offsetler: {[hex(o) for o in yamalar]}")
