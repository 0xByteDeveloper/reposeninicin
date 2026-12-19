#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 3 — 0x5cda0 (imza taraması) çağrı noktaları + tarayıcı nesnesinin
aralık (this+4/this+8) başlatıcısının bulunması.

Yöntem: .text içinde 'E8 rel32 → 0x5cda0' çağrıları tara; her çağrının
öncesindeki ~240 baytlık pencerede this+4/this+8 yazımlarını ve import
çağrılarını (GetModuleHandle vb.) işaretle."""
import pefile, json
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
HEDEF = 0x5cda0
pe = pefile.PE(DOSYA, fast_load=True)
veri = open(DOSYA, 'rb').read()
IB = pe.OPTIONAL_HEADER.ImageBase

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

# import tablosu (IAT VA → isim)
pe.parse_data_directories()
iat = {}
for k in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in k.imports:
        if imp.address:
            iat[imp.address] = f"{k.dll.decode()}!{imp.name.decode() if imp.name else imp.ordinal}"

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

# .text'teki çağrı noktaları
t = next(s for s in pe.sections if s.Name.startswith(b'.text'))
off, boy = t.PointerToRawData, t.SizeOfRawData
text = veri[off:off+boy]
cagrilar = []
i = 0
while i < boy - 5:
    if text[i] == 0xE8:
        rel = int.from_bytes(text[i+1:i+5], 'little', signed=True)
        kaynak = t.VirtualAddress + i
        if kaynak + 5 + rel == HEDEF:
            cagrilar.append(kaynak)
    i += 1
print(f'0x{HEDEF:X} çağrı noktaları: {[hex(c) for c in cagrilar]}')

# her çağrı öncesi pencereyi disassemble et; this+4/this+8 yazımı + IAT çağrısı ara
for c in cagrilar:
    bas = c - 260
    o = rva2off(bas)
    print(f'\n===== çağrı @{c:08X} — önceki pencere =====')
    try:
        for insn in md.disasm(veri[o:rva2off(c)+5], bas):
            isaret = ''
            # this+4 / this+8 yazımı (mov [reg+4], reg2 / mov [reg+8], reg2)
            if insn.mnemonic == 'mov' and 'ptr [' in insn.op_str:
                import re as _re
                m = _re.search(r'\[(\w+) \+ (4|8)\]', insn.op_str)
                if m and insn.op_str.startswith('dword'):
                    isaret += f'   <<< NESNE+{m.group(2)} YAZIMI (aralık!)'
            # IAT çağrısı: call dword [0x10xxxxxx]
            if insn.mnemonic == 'call' and 'ptr [' in insn.op_str:
                for op in insn.operands:
                    if op.type == 3 and op.mem.disp in iat:  # MEM
                        isaret += f'   <<< {iat[op.mem.disp]}'
            print(f"  {insn.address:08X}  {insn.bytes.hex():16s} {insn.mnemonic:7s} {insn.op_str}{isaret}")
    except Exception as e:
        print('  hata:', e)
json.dump([hex(c) for c in cagrilar], open('/home/z/my-project/scripts/v487_3_cagrilar.json', 'w'))
