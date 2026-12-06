#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-4b: unicorn 16-bit SHLD/SHRD sayı-maskesi ölçümü — qemu tanımsız bölge
kuralının kesinleştirilmesi (T1 iz-pinli @#547,663 shld ax,sp,0x77 → 0x3259).
Ölçüm: ax=0xb24a, sp=0x7a64 üzerinde tüm sayılar (0..31) × {shld, shrd}."""
from unicorn import *
from unicorn.x86_const import *
import struct

kod = {
    'shld': bytes.fromhex('6601f4'),          # 66 01 f4?? — değil: shld r16,r16,imm8 = 66 0F A4 /r ib
}
# shld ax, sp, imm8 → 66 0F A4 E4 ib  (ModRM: mod=11 reg=ax(000) rm=sp(100) → 0xE4)
# shrd ax, sp, imm8 → 66 0F AC E4 ib
BAS = 0x400000
kodlar = []
for imm in range(32):
    kodlar.append(('shld', imm, bytes([0x66, 0x0F, 0xA4, 0xE4, imm])))
    kodlar.append(('shrd', imm, bytes([0x66, 0x0F, 0xAC, 0xE4, imm])))

print(f'{"talimat":<18} {"ax_önce":>8} {"sp_önce":>8} {"ax_son":>8} '
      f'{"standart":>8} {"qemu-kural":>10}')
AX0, SP0 = 0xb24a, 0x7a64
for mn, imm, kode in kodlar:
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(BAS, 0x1000)
    # kod + hemen sonra int3 (durdur)
    uc.mem_write(BAS, kode + b'\xcc')
    uc.mem_write(BAS + 0x100, b'\xcc')
    uc.reg_write(UC_X86_REG_EAX, AX0)
    uc.reg_write(UC_X86_REG_ESP, SP0)
    try:
        uc.emu_start(BAS, BAS + len(kode))
    except UcError:
        pass
    ax_son = uc.reg_read(UC_X86_REG_EAX) & 0xFFFF
    c5 = imm & 0x1F
    if c5 < 16:
        standart = ((AX0 << c5) | (SP0 >> (16 - c5))) & 0xFFFF if mn == 'shld' \
            else ((AX0 >> c5) | (SP0 << (16 - c5))) & 0xFFFF
    else:
        standart = None
    c4 = imm & 0xF
    if mn == 'shld':
        qemu_kural = (((SP0 << 16) | AX0) << c4 >> 16) & 0xFFFF
    else:
        qemu_kural = (((SP0 << 16) | AX0) >> c4) & 0xFFFF
    eslesti = ('✓' if standart is not None and ax_son == standart else '') + \
              ('Q' if ax_son == qemu_kural else '')
    if c5 >= 16 or standart is None or ax_son != standart:
        print(f'{mn} ax,sp,0x{imm:02x}{"":<6} {AX0:08x} {SP0:08x} {ax_son:08x} '
              f'{("0x%x" % standart) if standart is not None else "tanimsiz":>9} '
              f'0x{qemu_kural:04x}  {eslesti}')
