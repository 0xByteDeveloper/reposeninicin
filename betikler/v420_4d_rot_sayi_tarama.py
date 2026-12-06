#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-4d: ROL/ROR TAM SAYI TARAMASI (8/16/32-bit × imm 0..31) — motor #12
ampirik kuralı. CF_giriş=1 · kaynak değerleri bit-desenli (0xB7/0xA5A5/0xA5A5A5A5).
Çıktı: her (genişlik, talimat, sayı) için değer-efektif-döndürme + CF + CF-formül adayı.
"""
import sys
from unicorn import *
from unicorn.x86_const import *
import json

KOD = 0x40000000
CF = 1


def kos(kod, regs, eflags):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(KOD, 0x1000)
    uc.mem_write(KOD, kod + b'\x90' * 8)
    for r, v in regs.items():
        uc.reg_write(getattr(sys.modules['unicorn.x86_const'],
                             f'UC_X86_REG_{r.upper()}'), v)
    uc.reg_write(UC_X86_REG_EFLAGS, eflags)
    uc.emu_start(KOD, KOD + len(kod), count=1)
    return uc


def olc(kod, regs, eflags, reg_oku, maske):
    uc = kos(kod, regs, eflags)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    return (uc.reg_read(getattr(sys.modules['unicorn.x86_const'],
                                f'UC_X86_REG_{reg_oku.upper()}')) & maske,
            1 if ef & CF else 0)


SONUC = {}
for bits, deger, reg, maske, kod_ror, kod_rol in [
        (8, 0xB7, 'eax', 0xFF, bytes([0xc0, 0xc8]), bytes([0xc0, 0xc0])),
        (16, 0xA5A5, 'ebx', 0xFFFF, bytes([0x66, 0xc1, 0xc8]),
         bytes([0x66, 0xc1, 0xc0])),
        (32, 0xA5A5A5A5, 'eax', 0xFFFFFFFF, bytes([0xc1, 0xc8]),
         bytes([0xc1, 0xc0]))]:
    for mn, kod in (('ror', kod_ror), ('rol', kod_rol)):
        for c in range(32):
            ef = 0x202 | CF
            v_c, cf_c = olc(kod + bytes([c]), {reg: deger}, ef, reg, maske)
            # efektif döndürme
            eff = None
            for k in range(1, bits + 1):
                if mn == 'ror':
                    aday = ((deger >> k) | (deger << (bits - k))) & maske
                else:
                    aday = ((deger << k) | (deger >> (bits - k))) & maske
                if aday == v_c:
                    eff = k % bits
                    break
            if v_c == deger:
                eff = 0
            SONUC[f'{mn}_{bits}_c{c}'] = {
                'deger_cikti': v_c, 'cf': cf_c, 'efektif': eff,
                'bit_kaynak_cf': None}
            # CF kaynak biti bul (değerin hangi biti CF'yi açıklıyor)
            # 0xA5A5 tarzı desenler: bit k = (k//4)%2 ? desenli... genel:
            #   0xB7=10110111 · 0xA5A5=10100101... · tekrar eden
            print(f'{mn} {bits:2d}b c={c:2d} → v={v_c:0{bits//4}x} '
                  f'CF={cf_c} eff={eff}')

json.dump(SONUC, open('/home/z/my-project/work/v393/v420_4d_rot_sayi.json', 'w'),
          indent=0)
print('→ v420_4d_rot_sayi.json')
