#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-20: OEP adayı fonksiyon başı + .rdata thunk tablosu yapısı."""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def secva(name):
    for s in pe.sections:
        if s.Name.decode().rstrip(chr(0)) == name:
            return BASE + s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData, s.Misc_VirtualSize
    return None

tva, tro, trs, trv = secva('.text')
text = data[tro:tro + trs]

def dis(va, n=30, geri=0):
    off = va - tva + geri - 0 if va >= tva else None
    if off is None or off < 0:
        return
    for i in md.disasm(text[off:off + 200], va):
        print(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")
        if i.address >= va + n * 4:
            break

# --- CRT init bölgesi: 0x10007c90'dan GERİYE fonksiyon başı ara ---
print("=== 0x10007c50-0x10007d00 (CRT TLS init bölgesi) ===")
dis(0x10007c50, 24)

# --- 0x10109c30 (push edilen fonksiyon işaretçisi — DllMain adayı!) ---
print("\n=== 0x10109c30 (DllMain adayı — .text sonu) ===")
dis(0x10109c30, 20)

# --- .rdata thunk tablosu: 0x1010b000-0x1010b400 içerik dökümü ---
rva, rro, rrs, rrv = secva('.rdata')
rdata = data[rro:rro + rrs]
print("\n=== .rdata thunk bölgesi dökümü (0x1010b140-0x1010b360) ===")
for a in range(0x1010b140, 0x1010b360, 4):
    off = a - rva
    if 0 <= off < len(rdata) - 4:
        v = struct.unpack_from('<I', rdata, off)[0]
        print(f"  [0x{a:08x}] = 0x{v:08x}")

# --- .text içindeki TÜM dolaylı çağrı slotları (FF 15 + FF 25) ---
print("\n=== TÜM dolaylı çağrı/jmp slotları (FF15/FF25) — .rdata tablosu ===")
slots = {}
for i in range(len(text) - 6):
    if text[i] == 0xFF and text[i+1] in (0x15, 0x25):
        tgt = struct.unpack_from('<I', text, i + 2)[0]
        if 0x1010b000 <= tgt < 0x1010c000:
            slots.setdefault(tgt, []).append((tva + i, 'call' if text[i+1] == 0x15 else 'jmp'))
print(f"slot sayısı: {len(slots)}, toplam çağrı: {sum(len(v) for v in slots.values())}")
for s in sorted(slots)[:40]:
    tip = slots[s][0][1]
    print(f"  0x{s:08x}: {len(slots[s])}x {tip} — ilk site 0x{slots[s][0][0]:08x}")
