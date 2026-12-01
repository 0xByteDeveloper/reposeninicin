#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-3: X_i hesaplanan taraflarının geriye-akış izi (mvadd yazma halkası + mseg okuma halkası).

X_i değerleri (saf ×4 yolu, mseg/mvadd ortak):
  X1=0x2cbf9ddc (check1) X2=0x5bb8a33e (check2) X3=0xc2b1f28c (check3)
  X4=0xb5b6ba00 (check4) X5=0x2509d76f (check5)
Hedef: hangi EIP hangi slota yazıyor → yazıcı talimatı çöz → kaynak slota in.
"""
import json, struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V374 = '/home/z/my-project/work/v374'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def dis(va, n=64):
    off = rva2off(va - BASE)
    if off is None: return f'  {va:#x} <dosya dışı>'
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    return '\n'.join(f"  {i.address:08x}  {i.bytes.hex():<18} {i.mnemonic} {i.op_str}"
                     for i in md.disasm(data[off:off+n], va))

Y = json.load(open(f'{V374}/mvadd_olay_yazma.json'))   # [insn, addr, size, value, eip]
R = json.load(open(f'{V374}/mvadd_olay_okuma.json'))   # [insn, addr, value, eip]
print(f"yazma halkası: {len(Y)} kayıt  [{Y[0][0]:,} .. {Y[-1][0]:,}]")
print(f"okuma  halkası: {len(R)} kayıt  [{R[0][0]:,} .. {R[-1][0]:,}]")

XLER = {0x2cbf9ddc: 'X1', 0x5bb8a33e: 'X2', 0xc2b1f28c: 'X3',
        0xb5b6ba00: 'X4', 0x2509d76f: 'X5',
        0xffd084b7: 'agg1?', 0x000000a2c: 'D1'}
print("\n=== X değerlerini YAZANLAR ===")
for y in Y:
    v = int(y[3], 16)
    if v in XLER and 123_200_000 < y[0] < 123_225_000:
        print(f"  #{y[0]:,} slota={y[1]} boyut={y[2]} deger={y[3]} ({XLER[v]}) YAZAN EIP={y[4]}")

print("\n=== E-dizisi okumaları (0x106cf710-0x106cf7d4) — okuyan EIP'ler ===")
from collections import Counter
eok = [(r[0], r[1], r[2], r[3]) for r in R
       if 0x106cf710 <= int(r[1], 16) <= 0x106cf7d8 and 123_200_000 < r[0] < 123_230_000]
print(f"  toplam {len(eok)} okuma; EIP dağılımı: {Counter(e[3] for e in eok).most_common(8)}")
for e in eok[:12]:
    print(f"  #{e[0]:,} [{e[1]}]={e[2]} EIP={e[3]}")

print("\n=== vAdd slot yazmalarını bul: [esi]/[esi+4] slotları 0x2f7b30-0x2f7b48 ===")
slotw = [y for y in Y if 0x2f7b30 <= int(y[1], 16) <= 0x2f7b4c and 123_215_000 < y[0] < 123_222_000]
for y in slotw[:24]:
    print(f"  #{y[0]:,} [{y[1]}] = {y[3]}  (EIP={y[4]})")

print("\n=== epilog yazmaları (EIP=0x106141e9, mov [ebp],ecx) halka içinde ===")
epiw = [y for y in Y if y[4] == '0x106141e9']
print(f"  {len(epiw)} kayıt")
for y in epiw[:12]:
    print(f"  #{y[0]:,} [{y[1]}] = {y[3]}")
