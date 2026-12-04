#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-1c: TOHUM-KAYMASI ÖNGÖRÜSÜ — PATCH [0x106d4d51] → ilk iniş hesabı.

Doğal zincir (v403a REGRING'den):
  EBX_0 = tohum = 0x10615fe0; cursor_1 = 0x10615fdc
  x  = [0x10615fdc] ⊕ EBX_0 = 0x27f9c1de ⊕ 0x10615fe0 = 0x37989e3e
  pipe_1: not → rol1 → sub 0x3a081084 → bswap → operand_1 = 0xffb2c656
  anahtar_1 = EBX_0 ⊕ operand_1 = 0xefd399b6
  iniş_1 = EBP_0(0x10bb2287) + operand_1 = 0x106de8dd ✓ (geçerli handler)

PATCH [0x106d4d51] += Δ → tohum' = 0x10615fe0 + Δ:
  EBX_0' = tohum'; cursor_1' = 0x10615fdc + Δ
  x' = [cursor_1']_dosya ⊕ EBX_0'
  iniş_1' = 0x10bb2287 + bswap(rol1(not x') - 0x3a081084)
Bu script her Δ için iniş_1' hesaplar + handler-evreni kontrolü.
"""
import struct

PACKED = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
M32 = 0xFFFFFFFF


def rva2off(rva):
    if 0x550000 <= rva <= 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None


def rd_dword(va):
    off = rva2off(va - BASE)
    return struct.unpack_from('<I', PACKED, off)[0]


def rol1(x):
    return ((x << 1) | (x >> 31)) & M32


def bswap(x):
    return struct.unpack('<I', struct.pack('>I', x))[0]


def pipe1(x):
    x = (~x) & M32          # not
    x = rol1(x)             # rol 1
    x = (x - 0x3a081084) & M32   # sub
    return bswap(x)         # bswap


EBP0 = 0x10bb2287
DOGAL_TOHUM = 0x10615fe0

# ---- 0) DOĞRULAMA: doğal ilk adım ----
x_nat = rd_dword(0x10615fdc) ^ DOGAL_TOHUM
op_nat = pipe1(x_nat)
print("=== 0) DOĞAL DOĞRULAMA ===")
print(f"  [0x10615fdc] dosya = 0x{rd_dword(0x10615fdc):08x} (runtime 0x27f9c1de — "
      f"eşleşme {rd_dword(0x10615fdc) == 0x27f9c1de})")
print(f"  x_nat=0x{x_nat:08x} (beklenen 0x37989e3e)")
print(f"  operand_1=0x{op_nat:08x} (beklenen 0xffb2c656)")
print(f"  iniş_1=0x{(EBP0 + op_nat) & M32:08x} (beklenen 0x106de8dd)")
print(f"  anahtar_1=0x{(DOGAL_TOHUM ^ op_nat):08x} (beklenen 0xefd399b6)")

# ---- 1) handler evreni: 338 dispatch inişi (v399b ring) ----
import json, re
inisler = set()
for line in open('/home/z/my-project/work/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        inisler.add(int(m.group(2), 16))
print(f"\n=== 1) handler-evreni: {len(inisler)} tekil EIP (ring) ===")

# ---- 2) Δ taraması ----
print("\n=== 2) TOHUM-KAYMASI ÖNGÖRÜ CETVELİ ===")
baslik = f"{'Δ':>7} {'tohum':>10} {'cursor_1':>10} {'x':>10} {'operand':>10} {'inis_1':>10} {'imaj?':>5} {'ring?':>5} {'anahtar_1':>10}"
print(baslik)
sonuclar = []
for delta in (-0x20, -0x10, -8, -5, -4, -1, 1, 4, 5, 8, 0x10, 0x20, 0x479):
    tohum = (DOGAL_TOHUM + delta) & M32
    cur = (0x10615fdc + delta) & M32
    off = rva2off(cur - BASE)
    if off is None:
        print(f"{delta:+#6x} — cursor imaj DIŞI")
        continue
    x = rd_dword(cur) ^ tohum
    op = pipe1(x)
    inis = (EBP0 + op) & M32
    imaj = 0x10000000 <= inis < 0x10c03000
    ringde = inis in inisler
    anahtar1 = (tohum ^ op) & M32
    isaret = ''
    if delta == 0:
        isaret = '  ← DOĞAL'
    print(f"{delta:+#6x} 0x{tohum:08x} 0x{cur:08x} 0x{x:08x} 0x{op:08x} "
          f"0x{inis:08x} {'EVET' if imaj else 'HAYIR':>6} {'EVET' if ringde else '-':>6} "
          f"0x{anahtar1:08x}{isaret}")
    sonuclar.append(dict(delta=delta, tohum=hex(tohum), cursor1=hex(cur),
                         operand1=hex(op), inis1=hex(inis),
                         imaj=imaj, ring=ringde, anahtar1=hex(anahtar1)))

json.dump(sonuclar, open('/home/z/my-project/work/v380/v404_tohum_ongoru.json', 'w'),
          indent=1, default=str)
print("\n→ work/v380/v404_tohum_ongoru.json yazıldı")
