#!/usr/bin/env python3
"""v497n — 'metin2-mobware-v3.dll' + 'sbiedll' dizgeleri ve kod atıfları (unpacked)."""
import struct
from capstone import *

UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
data = open(UNP, 'rb').read()
BASE = 0x400000
e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))

Hedefler = [b'metin2-mobware-v3.dll', b'sbiedll.dll', b'xinput1_3.dll',
            b'C:\\mobware_mt2', b'saved_items', b'.route']
for name, va, vs, rp, rs in secs:
    if rs == 0: continue
    blob = data[rp:rp+rs]
    for hedef in Hedefler:
        q = 0
        while True:
            j = blob.find(hedef, q)
            if j < 0: break
            rva = va + j
            print(f'{name:<9} RVA 0x{rva:06x}: "{hedef.decode()}"')
            # atıflar: VA'lı dword (push imm32 = VA)
            pat = struct.pack('<I', BASE + rva)
            for name2, va2, vs2, rp2, rs2 in secs:
                if rs2 == 0: continue
                b2 = data[rp2:rp2+rs2]
                q2 = 0
                while True:
                    k = b2.find(pat, q2)
                    if k < 0: break
                    print(f'    atıf: {name2} RVA 0x{va2+k:06x}')
                    q2 = k + 1
            q = j + 1
