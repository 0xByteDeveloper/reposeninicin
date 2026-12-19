#!/usr/bin/env python3
"""v497d — OEP avı: CRT startup'ı _initterm/_configure_narrow_argv çağrılarından izle."""
import struct
from capstone import *

UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
BASE = 0x400000
data = open(UNP, 'rb').read()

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

def rva2off(rva):
    for name, (va, vs, rp, rs) in secs.items():
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va) if rs else None
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

# 1) .text başlangıcı — mainCRTStartup genelde başta
print('### .text başı (RVA 0x1000..0x1100):')
o = rva2off(0x1000)
for ins in md.disasm(data[o:o+0x100], 0x401000):
    print(f"  0x{ins.address:08x}: {ins.bytes.hex():<16} {ins.mnemonic} {ins.op_str}")

# 2) thunk atıf taraması: _initterm vb. çağıranları bul
THUNKS = {
    0x4bc421: '_initterm', 0x6391cc: '_initterm_e',
    0x509cb6: '_configure_narrow_argv', 0x5353c8: '_exit',
    0x4a0f03: 'ExitProcess', 0x6353c8: '_exit2',
}
print('\n### thunk atıfları (call/jmp/mov [VA] veya doğrudan rel32):')
for va, ad in THUNKS.items():
    pat4 = struct.pack('<I', va)
    # FF 15 VA  (call [mem]) veya FF 25 VA (jmp [mem]) veya 8B xx VA
    hits = []
    for name, (sva, vs, rp, rs) in secs.items():
        if rs == 0: continue
        blob = data[rp:rp+rs]
        q = 0
        while True:
            i = blob.find(pat4, q)
            if i < 0: break
            rva = sva + i
            prev = blob[max(0,i-2):i]
            hits.append((rva, prev.hex()))
            q = i + 1
    print(f'  {ad} (VA 0x{va:x}): {len(hits)} atıf')
    for rva, prev in hits[:8]:
        print(f'     RVA 0x{rva:06x}  önceki-baytlar: {prev}')
