#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V469-2: capstone'dan FPU (D8-DF, mod=3) geçerlilik tablosu çıkarma.

Her (opcode, reg, rm) üçlüsü için 2-bayt diziyi capstone'a çözdürür;
geçersizse (skipdata=1-bayt) tabloya 0, geçerliyse 1 yazar.
Çıktı: vmp394/x86mini'ye gömülecek Python sözlüğü.
"""
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.skipdata = True

tablo = {}
for op in range(0xD8, 0xE0):
    for reg in range(8):
        satir = []
        for rm in range(8):
            modrm = 0xC0 | (reg << 3) | rm
            bayt = bytes([op, modrm])
            ins = next(md.disasm(bayt, 0))
            satir.append(1 if ins.size == 2 and ins.mnemonic != '.byte' else 0)
        tablo[(op, reg)] = satir

print('# FPU mod=3 geçerlilik tablosu (capstone 5.0.9, CS_MODE_32)')
print('# anahtar: (opcode, reg) → [rm 0..7], 1=geçerli 2-bayt talimat')
print('_FPU_MOD3 = {')
for (op, reg), satir in sorted(tablo.items()):
    if any(satir):
        print(f'    (0x{op:02X}, {reg}): {tuple(satir)!r},')
print('}')
gecerli = sum(sum(s) for s in tablo.values())
print(f'# geçerli: {gecerli}/64×8')
