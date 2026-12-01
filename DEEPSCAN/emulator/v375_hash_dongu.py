#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-2: hash döngüsünü dosyadan birebir çöz + Python'da harfiyen kur.
Prolog @0x10b51143, epilog @0x106141e0, SBOX @RVA 0x75d7e0, K=0x23824EDA.
"""
import json, struct, zlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V374 = '/home/z/my-project/work/v374'
BASE = 0x10000000

pe = pefile.PE(DLL)
data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def dis(va, n=96, back=0):
    """VA'dan (veya geriye) disassemble."""
    start = va - back
    off = rva2off(start - BASE)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    out = []
    for insn in md.disasm(data[off:off + n], start):
        out.append(f"  {insn.address:08x}  {insn.bytes.hex():<16} {insn.mnemonic} {insn.op_str}")
        if len(out) > 24: break
    return '\n'.join(out)

print("=== PROLOG bölgesi @0x10b51143 (48 bayt geriye, 96 ileri) ===")
print(dis(0x10b51143, 128, 48))
print("\n=== EPILOG bölgesi @0x106141e0 ===")
print(dis(0x106141e0, 128, 32))

# SBOX'u dosyadan çek
soff = rva2off(0x75d7e0)
SBOX = list(struct.unpack_from('<256I', data, soff))
# standart CRC-32 tablosu
def make_crc_table():
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (0xEDB88320 if c & 1 else 0)
        tbl.append(c)
    return tbl
T = make_crc_table()
K = 0x23824EDA
ok = all(SBOX[i] == (T[i] ^ K) for i in range(256))
print(f"\nSBOX == CRC32_tablosu ^ 0x{K:08x}: {ok}")

# --- VMP döngüsünü HARFIYEN kur (3 varyant) ---
def vmp_exact(bs, K):
    c = 0
    for b in bs:
        esi = (b ^ c) & 0xFF
        esi = SBOX[esi]              # T ^ K
        c = (c >> 8) ^ esi ^ K       # shr; xor ecx,esi; xor ecx,K
    return c & 0xFFFFFFFF

def vmp_nok(bs):
    c = 0
    for b in bs:
        c = (c >> 8) ^ T[(b ^ c) & 0xFF]
    return c & 0xFFFFFFFF

def crc_zlib(bs):
    return zlib.crc32(bs, 0)

# segmentler
prog = json.load(open(f'{V374}/mseg_eiplog.json'))
epi = json.load(open(f'{V374}/mepi_eiplog.json'))
segs = []
for p, e in zip(prog, epi):
    start, ln = int(p[2], 16), int(p[5], 16)
    raw = int(e[4], 16)
    segs.append((start, ln, raw))

def seg_bytes(start_va, ln):
    out = bytearray()
    for va in range(start_va, start_va + ln):
        off = rva2off(va - BASE)
        out.append(data[off] if off is not None else 0)
    return bytes(out)

print("\n=== İlk 8 segmentte varyant testi ===")
for i, (start, ln, raw) in enumerate(segs[:8]):
    bs = seg_bytes(start, ln)
    r1, r2, r3 = vmp_exact(bs, K), vmp_nok(bs), crc_zlib(bs)
    print(f"seg#{i} {start:#x}+{ln:#x}: emul={raw:08x} | exact={r1:08x}{'✓' if r1==raw else ' '} "
          f"nok={r2:08x}{'✓' if r2==raw else ' '} zlib={r3:08x}{'✓' if r3==raw else ' '} "
          f"not(exact)={(r1^0xFFFFFFFF):08x} -E=... ")
