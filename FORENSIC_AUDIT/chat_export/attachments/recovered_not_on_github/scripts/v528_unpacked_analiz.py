#!/usr/bin/env python3
"""v528_unpacked_analiz — UNPACKED loader'da EasyHook engeli deşifre.
Hedef: 'Error at hooking API "NtQueryAttributesFile"' diyaloğunun kaynağı —
0x7FFE0300 (WOW64 SystemCallStub) sabit karşılaştırmaları + dizgi xref'leri.
Çıktı: yama adayları (koşullu sıçramalar)."""
import struct
from capstone import *

YOL = '/home/z/my-project/download/metin2-mobware-v3-loader.UNPACKED.exe'
data = open(YOL, 'rb').read()
BASE = 0x400000
md = Cs(CS_ARCH_X86, CS_MODE_32)

e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = {}
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs[name] = (va, vs, rp, rs)
    print(f'  {name:10s} VA=0x{va:06x} VS=0x{vs:06x}')

def rva2off(rva):
    for n, (va, vs, rp, rs) in secs.items():
        if va <= rva < va + vs and rva - va < rs:
            return rp + (rva - va)
    return None

def off2rva(off):
    for n, (va, vs, rp, rs) in secs.items():
        if rp <= off < rp + rs:
            return va + (off - rp)
    return None

# 1) dizgiler
print('\n=== 1) DİZGİ TARAMASI ===')
for hedef in (b'Error at hooking API', b'NtQueryAttributesFile',
              b'Dumping first 32 bytes', b'MIT-MAGIC-COOKIE'):
    konumlar = []
    bas = 0
    while True:
        i = data.find(hedef, bas)
        if i < 0:
            break
        konumlar.append(i)
        bas = i + 1
    for i in konumlar[:8]:
        rva = off2rva(i)
        print(f'  {hedef.decode()!r} @off=0x{i:x} RVA=0x{rva:x}' if rva else
              f'  {hedef.decode()!r} @off=0x{i:x} (RVA yok)')

# 2) 0x7FFE0300 sabiti (4 bayt: 00 03 FE 7F) .text'te
print('\n=== 2) 0x7FFE0300 SABİTLERİ ===')
tva, tvs, trp, trs = secs.get('.text', (0, 0, 0, 0))
tblob = data[trp:trp+trs]
sabit = struct.pack('<I', 0x7FFE0300)
i = 0
adaylar = []
while True:
    i = tblob.find(sabit, i)
    if i < 0:
        break
    rva = tva + i
    adaylar.append(rva)
    i += 1
print(f'  {len(adaylar)} aday:')
for rva in adaylar[:40]:
    # önceki bayt — cmp/mov/push imm32 formu
    print(f'  RVA 0x{rva:x}  önceki-2bayt: {tblob[rva-tva-2:rva-tva].hex()}')

# 3) adaylar çevresinde disassembly (karşılaştırma + dallanma)
print('\n=== 3) ADAY ÇEVRESİ DİZASSEMBLY ===')
for rva in adaylar[:14]:
    print(f'--- RVA 0x{rva:x} ---')
    bas = rva - 12
    for insn in md.disasm(data[trp + (bas - tva):trp + (rva - tva) + 24], BASE + bas):
        marker = ' <<<' if insn.address + insn.size > BASE + rva >= insn.address else ''
        print(f'  {insn.address:08x}: {insn.mnemonic:10s} {insn.op_str}{marker}')
