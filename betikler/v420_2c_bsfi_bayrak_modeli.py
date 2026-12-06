#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-2c: unicorn 2.1.4 BSF/BSR TAM BAYRAK MODELİ (motor #11 spesifikasyonu).

V420-2b bulgusu: PF = kaynak-düşük-bayt çift-paritesi (13 ölçüm noktası) —
QEMU'nun BSF/BSR bayrakları MANTIK-işlem modeliyle KAYNAK üzerinden hesapladığı
hipotezi. Bu betik hipotezi TAM bayrak setinde sınar:
  ZF = (kaynak==0)? · CF=0? · OF=0? · PF=parity(kaynak&0xFF)? ·
  SF=kaynak-MSB? (16-bitte bit15 mi bit31 mi?) · AF=?
Ayrıca 32-bit kaynaklarda üst-yarının PF'ye etkisi (alt bayt yeterli mi) ve
hafıza-kaynaklı bsf aynı mı.
"""
import sys
from unicorn import *
from unicorn.x86_const import *

KOD = 0x40000000
PF, AF, ZF, SF, CF, OF = 0x4, 0x10, 0x40, 0x80, 0x1, 0x800


def kos(kod_bayt, regs, eflags, adim=1):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(KOD, 0x1000)
    uc.mem_write(KOD, kod_bayt + b'\x90' * 16)
    for r, v in regs.items():
        uc.reg_write(getattr(sys.modules['unicorn.x86_const'],
                             f'UC_X86_REG_{r.upper()}'), v)
    uc.reg_write(UC_X86_REG_EFLAGS, eflags)
    uc.emu_start(KOD, KOD + len(kod_bayt) + 8 * (adim > 1), count=adim)
    return uc


def parite(v):
    return 1 if bin(v).count('1') % 2 == 0 else 0


print('=== 1) 16-bit bsf dx,di — TÜM bayraklar (giriş bayrakları 1-set) ===')
print(f'{"di":>6} {"ZF":>2} {"PF":>2} {"PF=par(di&FF)":>13} {"SF":>2} '
      f'{"SF=bit15":>8} {"SF=bit31":>8} {"CF":>2} {"OF":>2} {"AF":>2} {"AF_korun":>8}')
AF_g = 1
for di in [0x6b36, 0x3dfb, 0xfda6, 0x8001, 0x0001, 0x0000, 0xffff, 0x7fff,
           0x8000, 0x0080, 0x00ff, 0xaa55]:
    ef_g = 0x202 | CF | PF | AF | ZF | SF | OF      # hepsi 1 girsin
    uc = kos(bytes([0x66, 0x0f, 0xbc, 0xd7]), {'edi': di, 'edx': 0xcccccccc},
             ef_g)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    dx = uc.reg_read(UC_X86_REG_EDX) & 0xFFFF
    print(f'{di:6x} {1 if ef & ZF else 0:2d} {1 if ef & PF else 0:2d} '
          f'{parite(di & 0xFF):13d} {1 if ef & SF else 0:2d} '
          f'{(di >> 15) & 1:8d} {(di >> 31) & 1:8d} {1 if ef & CF else 0:2d} '
          f'{1 if ef & OF else 0:2d} {1 if ef & AF else 0:2d} {AF_g:8d} dx={dx:04x}')

print()
print('=== 2) 32-bit bsf edx,edi — üst-yarı PF/SF etkisi ===')
print(f'{"edi":>10} {"PF":>2} {"par(FF)":>7} {"par(32)":>7} {"SF":>2} {"bit31":>5}')
for edi in [0x0000006b, 0x8000006b, 0xffff006b, 0x106a3dfb, 0x00008000,
            0x80000000, 0x00000000, 0x12345678]:
    ef_g = 0x202
    uc = kos(bytes([0x0f, 0xbc, 0xd7]), {'edi': edi, 'edx': 0xcccccccc}, ef_g)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    print(f'{edi:10x} {1 if ef & PF else 0:2d} {parite(edi & 0xFF):7d} '
          f'{parite(edi):7d} {1 if ef & SF else 0:2d} {(edi >> 31) & 1:5d}')

print()
print('=== 3) bsr 16-bit — aynı model mi? ===')
for di in [0x6b36, 0x3dfb, 0xfda6, 0x0000, 0x8000]:
    uc = kos(bytes([0x66, 0x0f, 0xbd, 0xd7]), {'edi': di, 'edx': 0xcccccccc},
             0x202 | CF | PF | AF | ZF | SF | OF)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    dx = uc.reg_read(UC_X86_REG_EDX) & 0xFFFF
    print(f'bsr di={di:04x} → dx={dx:04x} · ZF={1 if ef & ZF else 0} '
          f'PF={1 if ef & PF else 0} (par-FF={parite(di & 0xFF)}) '
          f'SF={1 if ef & SF else 0} (bit15={(di >> 15) & 1}) '
          f'CF={1 if ef & CF else 0} OF={1 if ef & OF else 0} AF={1 if ef & AF else 0}')

print()
print('=== 4) bellek-kaynaklı bsf dx, word ptr [eax] — aynı mı? ===')
VERI = 0x50000000
for v16 in [0x6b36, 0xfda6, 0x0000]:
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(KOD, 0x1000)
    uc.mem_map(VERI, 0x1000)
    uc.mem_write(KOD, bytes([0x66, 0x0f, 0xbc, 0x10]) + b'\x90' * 8)  # bsf dx,[eax]
    uc.mem_write(VERI, v16.to_bytes(2, 'little'))
    uc.reg_write(UC_X86_REG_EAX, VERI)
    uc.reg_write(UC_X86_REG_EDI, 0xcccccccc)
    uc.reg_write(UC_X86_REG_EDX, 0xcccccccc)
    uc.reg_write(UC_X86_REG_EFLAGS, 0x202 | CF | PF | AF | ZF | SF | OF)
    uc.emu_start(KOD, KOD + 4, count=1)
    ef = uc.reg_read(UC_X86_REG_EFLAGS)
    dx = uc.reg_read(UC_X86_REG_EDX) & 0xFFFF
    print(f'bsf dx,[eax] · [eax]={v16:04x} → dx={dx:04x} · ZF={1 if ef & ZF else 0} '
          f'PF={1 if ef & PF else 0} (par-FF={parite(v16 & 0xFF)}) '
          f'SF={1 if ef & SF else 0} (bit15={(v16 >> 15) & 1}) CF={1 if ef & CF else 0}')

print()
print('=== 5) kaynak=0: hedef yazmaç DEĞİŞMEZ mi (QEMU/AMD modeli)? ===')
uc = kos(bytes([0x66, 0x0f, 0xbc, 0xd7]), {'edi': 0x0000, 'edx': 0x12345678}, 0x202)
dx = uc.reg_read(UC_X86_REG_EDX)
print(f'bsf dx,di · di=0 · edx=0x12345678 → edx=0x{dx:08x} '
      f'({"DEĞİŞMEDİ ✓" if dx == 0x12345678 else "DEĞİŞTİ ✗"})')
