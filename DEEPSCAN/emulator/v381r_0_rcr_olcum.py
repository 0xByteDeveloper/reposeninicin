#!/usr/bin/env python3
"""V381R-0: RCR/RCL sayı-maskeleme semantiği — unicorn ölçümü (Y110).
SAPMA HİPOTEZİ (kayıt 41,707 @#128,029,181, yazar 0x1058b96c = `rcr bx,0x79`):
  motor: sayı & 0xFF  → 121 % 17 = 2   (yanlış efektif rotasyon)
  gerçek: sayı & 0x1F → 25 % 17 = 8
Ölçüm: unicorn'da 16/32-bit RCR/RCL, sayı=0x79 — hangi halka-rotasyonu tutuyor?
"""
import sys, struct
from unicorn import *
from unicorn.x86_const import *


def olcum(opbytes, reg, reg_uc, deger, cf, genislik):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x1000, 0x4000)
    uc.mem_write(0x2ffc, struct.pack('<I', 0x2000))       # ret hedefi
    uc.mem_write(0x2000, b'\xc3')
    val = 0x00000202 | cf
    tal = bytes.fromhex('68') + struct.pack('<I', val) + bytes.fromhex('9d')
    tal += opbytes + b'\xc3'                            # op; ret → 0x2000
    uc.mem_write(0x1000, tal)
    uc.reg_write(reg_uc, deger)
    uc.reg_write(UC_X86_REG_ESP, 0x2ffc)
    uc.emu_start(0x1000, 0x2000, count=64)
    return uc.reg_read(reg_uc), uc.reg_read(UC_X86_REG_EFLAGS)


def halka_rcr(v, width, n):
    """v = (değer | CF<<width); n = halka adımı (width+1 periyot)"""
    ring = width + 1
    nn = n % ring
    if nn == 0:
        return v & ((1 << width) - 1), (v >> width) & 1
    son = ((v >> nn) | (v << (ring - nn))) & ((1 << width) - 1)
    return son, (v >> (nn - 1)) & 1


def halka_rcl(v, width, n):
    ring = width + 1
    nn = n % ring
    if nn == 0:
        return v & ((1 << width) - 1), (v >> width) & 1
    son = ((v << nn) | (v >> (ring - nn))) & ((1 << width) - 1)
    return son, (v >> (width - nn)) & 1


def bit16(ebx):
    return ebx & 0xFFFF


out = []
out.append("=== RCR 16-bit, sayı=0x79 (bayt 66 C1 DB 79) — üst16=0xAB00 sabit kalmalı ===")
for bx, cf in [(0x1234, 0), (0xabcd, 1), (0xffff, 0), (0x0001, 1), (0xc690, 0), (0x2468, 0), (0x1357, 1)]:
    eb, fl = olcum(bytes.fromhex('66C1DB79'), 'ebx', UC_X86_REG_EBX, 0xAB000000 | bx, cf, 16)
    ub, ucf = bit16(eb), fl & 1
    ust_ok = (eb >> 16) == 0xAB00
    r2b, r2c = halka_rcr(bx | (cf << 16), 16, 2)     # 121 % 17  (motor modeli)
    r8b, r8c = halka_rcr(bx | (cf << 16), 16, 8)     # (0x79&0x1F)%17 (gerçek hipotezi)
    out.append(f"  bx={bx:#07x} cf={cf} | unicorn: bx={ub:#07x} CF={ucf} üst16={'OK' if ust_ok else 'BOZUK'}"
               f" | motor-model(2): {r2b:#7x}/CF{r2c} {'ESLESIR' if ub == r2b and ucf == r2c else 'farkli'}"
               f" | gercek-model(8): {r8b:#7x}/CF{r8c} {'ESLESIR' if ub == r8b and ucf == r8c else 'farkli'}")

out.append("")
out.append("=== RCR 32-bit, sayı=0x79 (bayt C1 D8 79) ===")
for eax, cf in [(0x12345678, 0), (0xdeadbeef, 1), (0xffffffff, 0)]:
    ea, fl = olcum(bytes.fromhex('C1D879'), 'eax', UC_X86_REG_EAX, eax, cf, 32)
    r22b, r22c = halka_rcr(eax | (cf << 32), 32, 22)   # 121 % 33
    r25b, r25c = halka_rcr(eax | (cf << 32), 32, 25)   # (0x79 & 0x1F) = 25 → 25 % 33
    out.append(f"  eax={eax:#011x} cf={cf} | unicorn={ea:#011x}/CF{fl & 1}"
               f" | 121%33=22: {r22b:#11x}/CF{r22c} {'ESLESIR' if ea == r22b and (fl & 1) == r22c else 'farkli'}"
               f" | 25%33=25: {r25b:#11x}/CF{r25c} {'ESLESIR' if ea == r25b and (fl & 1) == r25c else 'farkli'}")

out.append("")
out.append("=== RCL 16-bit, sayı=0x79 (bayt 66 C1 D3 79) ===")
for bx, cf in [(0x1234, 0), (0xabcd, 1), (0xc690, 1)]:
    eb, fl = olcum(bytes.fromhex('66C1D379'), 'ebx', UC_X86_REG_EBX, 0xAB000000 | bx, cf, 16)
    ub, ucf = bit16(eb), fl & 1
    r2b, r2c = halka_rcl(bx | (cf << 16), 16, 2)
    r8b, r8c = halka_rcl(bx | (cf << 16), 16, 8)
    out.append(f"  bx={bx:#07x} cf={cf} | unicorn={ub:#07x}/CF{ucf}"
               f" | motor-model(2): {r2b:#7x}/CF{r2c} {'ESLESIR' if ub == r2b and ucf == r2c else 'farkli'}"
               f" | gercek-model(8): {r8b:#7x}/CF{r8c} {'ESLESIR' if ub == r8b and ucf == r8c else 'farkli'}")

out.append("")
out.append("=== ROL 16-bit, sayı=0x79 — 96≡0 (mod 16) olduğundan iki model aynı olmalı ===")
for bx in [0x1234, 0xabcd]:
    eb, fl = olcum(bytes.fromhex('66C1C379'), 'ebx', UC_X86_REG_EBX, 0xAB000000 | bx, 0, 16)
    g9 = ((bx << (121 % 16)) | (bx >> (16 - 121 % 16))) & 0xFFFF
    out.append(f"  bx={bx:#07x} | unicorn={bit16(eb):#07x} | 121%16={121 % 16}:{g9:#7x} {'ESLESIR' if bit16(eb) == g9 else 'farkli'}")

out.append("")
out.append("=== SAYI=0x20 (0x20&0x1F=0 → hiçbir şey YAPILMAMALI; motor 0x20%17=15 yapar) ===")
for bx, cf in [(0x1234, 0), (0xc690, 1)]:
    eb, fl = olcum(bytes.fromhex('66C1DB20'), 'ebx', UC_X86_REG_EBX, 0xAB000000 | bx, cf, 16)
    out.append(f"  bx={bx:#07x} cf={cf} sayı=0x20 | unicorn={bit16(eb):#07x}/CF{fl & 1}"
               f" | degismedi mi? {'EVET (bx ayni)' if bit16(eb) == bx and (fl & 1) == cf else 'HAYIR — degismis!'}")

print("\n".join(out))
