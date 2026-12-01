#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-13: rdtsc→anahtar bölgesinin disassembly'si + zamanlama değeri mekaniği.

0x10706700 (78 kez rdtsc) → 0x10706723 (EBX'e küçük X yazma) arası ne oluyor?
Ayrıca 0x10be1189 (9 kez) ve 0x106c5433 siteleri.
"""
import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - BASE
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def dis(va, n=40):
    off = va2off(va)
    blob = data[off:off + 200]
    out = []
    for i in md.disasm(blob, va):
        out.append(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")
        if len(out) >= n:
            break
    return '\n'.join(out)

print("=== 0x10706700 BÖLGESİ (sıcak rdtsc → 0x10706723 EBX yazma) ===")
print(dis(0x107066f0, 34))

print("\n=== 0x10be1189 BÖLGESİ (X-fetch sitesi + rdtsc) ===")
print(dis(0x10be1180, 24))

print("\n=== 0x106c5433 BÖLGESİ (X=0x6ee0f yazan) ===")
print(dis(0x106c5420, 20))

# --- anahtar zincirindeki küçük X değeri istatistiği ---
kl = json.load(open('/home/z/my-project/work/v375/mkey1_keylog.json'))
deltas = []
for i in range(1, len(kl)):
    d = kl[i][2] ^ kl[i-1][2]
    deltas.append((kl[i][0], kl[i][1], d))
kucuk = [x for x in deltas if x[2] < 0x100 and x[2] != 0 and x[2] % 4 == 0]
print(f"\n=== KÜÇÜK 4-KATI X DEĞERLERİ: {len(kucuk)} ===")
from collections import Counter
print("değer dağılımı:", sorted(Counter(x[2] for x in kucuk).items()))
print("yazan EIP dağılımı:", Counter(hex(x[1]) for x in kucuk).most_common(8))
# insn dağılımı
print("insn aralığı:", min(x[0] for x in kucuk), "-", max(x[0] for x in kucuk))
c = Counter((x[0] // 1000000) for x in kucuk)
print("M bazında:", sorted(c.items()))
