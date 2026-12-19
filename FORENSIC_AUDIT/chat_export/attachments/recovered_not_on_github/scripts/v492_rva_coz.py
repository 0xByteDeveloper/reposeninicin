#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 — mob DLL çökme RVA'larının çözümlenmesi (kalkan IPTAL kayıtlarından).
RVA'lar: +00C18C (null çağrı cagiran), +0A2963 (read [2]), +001196 (read [0]),
+00115B (null-çağrı döngüsü), +0B38BC, +001140, +009CB0, +00115B cagiran.
Unpack dump: metin2-mobware-v3.UNPACKED.dll (12570112 = 0xBF8000)."""
import sys, struct

DOSYA = '/home/z/my-project/download/TEK_PROJE/work/binaries/metin2-mobware-v3.UNPACKED.dll'
ham = open(DOSYA, 'rb').read()

# PE bölüm tablosu
e_lfanew = struct.unpack_from('<I', ham, 0x3C)[0]
nsec = struct.unpack_from('<H', ham, e_lfanew + 6)[0]
opt_size = struct.unpack_from('<H', ham, e_lfanew + 20)[0]
image_base = struct.unpack_from('<I', ham, e_lfanew + 24 + 28)[0]
sec_tab = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    off = sec_tab + i * 40
    ad = ham[off:off+8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rpa = struct.unpack_from('<IIII', ham, off + 8)
    bolumler.append((ad, va, vsz, rpa, rsz))
    print(f'  bolum {ad:10s} VA={va:08X} boyut={vsz:08X} dosya={rpa:08X}+{rsz:08X}')

print(f'image_base={image_base:08X}, boyut={len(ham):X}')

def rva_to_off(rva):
    for ad, va, vsz, rpa, rsz in bolumler:
        if va <= rva < va + max(vsz, rsz):
            d = rva - va
            if rpa == 0:      # bellek düzeni dump: VA=offset
                return rva
            return rpa + d
    return None

from capstone import *
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

SITLER = {
    'READ_2  (+0A2963)': 0x0A2963,
    'READ_0  (+001196)': 0x001196,
    'NULLLOOP(+00115B)': 0x00115B,
    'CALLER_A(+001140)': 0x001140,
    'NULLCALL(+00C18C)': 0x00C18C,
    'CALLER_B(+009CB0)': 0x009CB0,
    'NULLCAL2(+0B38BC)': 0x0B38BC,
}

for etiket, rva in SITLER.items():
    print(f'\n===== {etiket} RVA={rva:08X} =====')
    off = rva_to_off(rva)
    if off is None:
        print('  (RVA boolum disi!)')
        continue
    # 48 bayt önce + 32 bayt sonra çözümle
    bas = max(0, off - 48)
    kod = ham[bas:off + 32]
    for ins in md.disasm(kod, rva - 48):
        isaret = ' <<< CRASH' if ins.address == rva else ''
        print(f'  {ins.address:08X}: {ins.bytes.hex():<20s} {ins.mnemonic} {ins.op_str}{isaret}')
        if ins.address > rva + 16:
            break
