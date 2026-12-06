#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-4c (rev2): ROL/ROR/RCL/RCR sayı-matrisi — DOĞRU OPCODE'LARLA.
V420-4b'nin düzeltilmesi: D0/D1 = sayı-1 opcode'u, D2/D3 = CL'li; C0/C1 = imm8'li.
Ayrıca emu_start count=1 tek talimat — çoklu zincirlerde sadece ilkini çalıştırıyordu.
"""
import sys
from unicorn import *
from unicorn.x86_const import *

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


def rot_uzunluk(g, v, bits):
    """v'nin ROR g sonrası — gözlemin kaç-birim döndürme olduğunu bul."""
    for k in range(bits):
        if ((v >> k) | (v << (bits - k))) & ((1 << bits) - 1) == \
           (((0) | 0) if False else None):
            pass
    return None


print('=== A) ROR al, imm8 — sayı 0..31 (CF_g=1, al=0xB7: bit7=1, bit0=1) ===')
print(f'{"imm":>3} {"mask5":>5} {"al_ç":>4} {"CF":>3}  yorum')
for imm in range(0, 32):
    ef = 0x202 | CF
    al_c, cf_c = olc(bytes([0xc0, 0xc8, imm]), {'eax': 0xB7}, ef, 'eax', 0xFF)
    # yorum: efektif döndürme = ?
    eff = None
    for k in range(8):
        if ((0xB7 >> k) | (0xB7 << (8 - k))) & 0xFF == al_c:
            eff = k
            break
    print(f'{imm:3d} {imm & 0x1F:5d} {al_c:4x} {cf_c:3d}  '
          f'efektif-ROR={eff}')

print()
print('=== B) ROL al, imm8 — sayı 8,16,24 (CF_g=1) ===')
for imm in (0, 8, 16, 24, 9, 17):
    ef = 0x202 | CF
    al_c, cf_c = olc(bytes([0xc0, 0xc0, imm]), {'eax': 0xB7}, ef, 'eax', 0xFF)
    eff = None
    for k in range(8):
        if ((0xB7 << k) | (0xB7 >> (8 - k))) & 0xFF == al_c:
            eff = k
            break
    print(f'rol al,{imm:2d} → al={al_c:#04x} CF={cf_c} efektif-ROL={eff}')

print()
print('=== C) ROR 16-bit (bx) — sayı 16 (CF_g=1, bx=0xA5A5: bit15=1,bit0=1) ===')
for imm in (0, 16, 17, 32 & 0x1F):
    ef = 0x202 | CF
    v_c, cf_c = olc(bytes([0x66, 0xc1, 0xc8, imm]), {'ebx': 0xA5A5}, ef,
                    'ebx', 0xFFFF)
    print(f'ror bx,{imm:2d} (maskeli {imm & 0x1F:2d}) → bx={v_c:#06x} '
          f'CF={cf_c}')

print()
print('=== D) İZ-PİNİ: ror al, cl (al=0x0b, cl=0x38 → maskeli 24) CF_g=1 ===')
ef = 0x202 | CF
al_c, cf_c = olc(bytes([0xd2, 0xc8]), {'eax': 0xffa7be0b, 'ecx': 0x38}, ef,
                 'eax', 0xFF)
print(f'ror al,cl · al=0x0b cl=0x38 → al={al_c:#04x} CF_çıkış={cf_c} '
      f'(iz gereksinimi: CF=0)')

print()
print('=== E) ROR 32-bit (eax) — sayı 32(=genişlik) ve 0 (CF_g=1) ===')
for imm in (0, 32 & 0x1F):
    ef = 0x202 | CF
    v_c, cf_c = olc(bytes([0xc1, 0xc8, imm]), {'eax': 0xA5A5A5A5}, ef,
                    'eax', 0xFFFFFFFF)
    print(f'ror eax,{imm} → eax={v_c:#010x} CF={cf_c}')

print()
print('=== F) RCL/RCR sayı ≡ 0 (mod genişlik+1) — CF korunumu teyidi ===')
for etiket, kod, regs, reg, maske in [
        ('rcl al,0x12 (18%9=0)', bytes([0xc0, 0xd0, 0x12]), 0xA5, 'eax', 0xFF),
        ('rcr al,0x12', bytes([0xc0, 0xd8, 0x12]), 0xA5, 'eax', 0xFF),
        ('rcl eax,0x21 (33%33=0)', bytes([0xc1, 0xd0, 0x21]),
         0xA5A5A5A5, 'eax', 0xFFFFFFFF),
        ('rcr eax,0x21', bytes([0xc1, 0xd8, 0x21]), 0xA5A5A5A5, 'eax',
         0xFFFFFFFF)]:
    for cf_g in (0, 1):
        ef = 0x202 | (CF if cf_g else 0)
        v_c, cf_c = olc(kod, {'eax': regs}, ef, reg, maske)
        print(f'{etiket} · CF_g={cf_g} → v={v_c:#x} CF={cf_c}')
