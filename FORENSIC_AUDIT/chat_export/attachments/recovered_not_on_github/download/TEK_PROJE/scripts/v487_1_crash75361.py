#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 1 — +0x75361 çökme noktasının statik teşhisi.

kal8/9/10'da süreç sessiz öldü; V483'te VEH '+0x75361 0x00000001 okur' yakalamıştı.
Bu betik: UNPACKED dökümünde RVA 0x75361 çevresini disassemble eder,
talimatı, işaretçi kaynağını ve fonksiyon bağlamını teşhis eder.
"""
import json
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
RVA = 0x75361
CEVRE_ONCU = 96      # ileri/geri bayt
GERI_TARA = 512      # fonksiyon başı arama penceresi

pe = pefile.PE(DOSYA, fast_load=True)
print('=== bölümler ===')
for s in pe.sections:
    print(f"  {s.Name.decode(errors='replace').strip(chr(0)):10s} VA={s.VirtualAddress:08X} "
          f"VSZ={s.Misc_VirtualSize:08X} RAW={s.PointerToRawData:08X} RSZ={s.SizeOfRawData:08X}")

def rva_dosyaya(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress), s.Name.decode(errors='replace').strip(chr(0))
    return None, None

veri = open(DOSYA, 'rb').read()
off, bolum = rva_dosyaya(RVA)
print(f"\nRVA {RVA:08X} → dosya ofseti {off:08X} (bölüm {bolum})")

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

bas = off - CEVRE_ONCU
blok = veri[bas:off + CEVRE_ONCU]
print(f"\n=== disassembly (RVA {RVA-CEVRE_ONCU:08X} .. {RVA+CEVRE_ONCU:08X}) ===")
for i in md.disasm(blok, RVA - CEVRE_ONCU):
    isaret = ' <<< ÇÖKME' if i.address == RVA else ('  << çevre' if abs(i.address - RVA) <= 8 else '')
    print(f"  {i.address:08X}  {i.bytes.hex():20s} {i.mnemonic:8s} {i.op_str}{isaret}")

# Geriye doğru fonksiyon başı ara: klasik prologlar (55 8B EC / push ebx... / sub esp)
print(f"\n=== fonksiyon başı araması (RVA {RVA-GERI_TARA:08X}..{RVA:08X}) ===")
pencere = veri[off-GERI_TARA:off]
adaylar = []
for j in range(len(pencere)-4):
    b = pencere[j:j+4]
    rva_j = RVA - GERI_TARA + j
    if b[:3] == b'\x55\x8b\xec' or b[:2] == b'\x55\x89' or (b[0] == 0x53 and b[1] in (0x56, 0x55, 0x57, 0x83, 0x81)) \
       or b[:2] == b'\x56\x57' or b[:2] == b'\x57\x56':
        adaylar.append(rva_j)
print('prolog adayları (son 6):', [hex(a) for a in adaylar[-6:]])

# 0x75361 civarındaki tüm rip-göreli/kesin adres operandlarını topla
print(f"\n=== kesin adres referansları ({RVA-CEVRE_ONCU:08X}..{RVA+CEVRE_ONCU:08X}) ===")
refs = []
for i in md.disasm(blok, RVA - CEVRE_ONCU):
    for op in i.operands:
        if op.type == 2 and 0x10000000 <= op.imm < 0x10200000:  # x86: capstone X86_OP_IMM=2
            refs.append((i.address, i.mnemonic + ' ' + i.op_str, op.imm))
        if op.type == 3:  # MEM
            m = op.mem
            if m.base == 0 and 0x10000000 <= m.disp < 0x10200000:
                refs.append((i.address, i.mnemonic + ' ' + i.op_str, m.disp))
for a, t, hedef in refs:
    print(f"  {a:08X}: {t:40s} → {hedef:08X}")

# .data bölgesinde bu referansların içindeki değer (ImageBase varsayımı)
print("\n=== referans hedeflerindeki ilk 16 bayt ===")
for a, t, hedef in refs[:12]:
    ho, hb = rva_dosyaya(hedef - pe.OPTIONAL_HEADER.ImageBase) if hedef >= pe.OPTIONAL_HEADER.ImageBase else (None, None)
    if ho:
        print(f"  {hedef:08X} ({hb}): {veri[ho:ho+16].hex()}")

json.dump({'rva': hex(RVA), 'dosya_ofseti': hex(off), 'bolum': bolum,
           'prolog_adaylari': [hex(a) for a in adaylar[-6:]],
           'referanslar': [[hex(a), t, hex(h)] for a, t, h in refs]},
          open('/home/z/my-project/scripts/v487_1_sonuc.json', 'w'), indent=1, ensure_ascii=False)
print('\nsonuç: scripts/v487_1_sonuc.json')
