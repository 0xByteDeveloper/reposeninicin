#!/usr/bin/env python3
"""v497i — 0x40ade0 (CRT başlangıç adayı) tam çözümleme: FF15 hedefleri + akış."""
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
def rva2off(rva):
    for name, va, vs, rp, rs in secs:
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va) if rs else None
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
VA1 = 0x40ade0
o = rva2off(VA1 - BASE)
# ada sonu: ilk cc'duraklamasına kadar insnlarla çöz
insns = []
for ins in md.disasm(data[o:o+3000], VA1):
    if ins.mnemonic == 'int3': break
    insns.append(ins)
print(f'0x40ade0 fonksiyonu: {len(insns)} talimat')
for ins in insns:
    ek = ''
    if ins.mnemonic in ('call', 'jmp') and 'dword ptr [' in ins.op_str:
        try:
            v = int(ins.op_str.split('[')[1].rstrip(']'), 16)
            # slot içeriği: pre-bind değeri (IAT slotunda isim-RVA'sı olur)
            so = rva2off(v - BASE)
            if so is not None:
                val = struct.unpack_from('<I', data, so)[0]
                no = rva2off(val - BASE) if val else None
                nm = ''
                if no is not None:
                    raw = data[no+2:no+40].split(b'\x00')[0]
                    if raw and all(32 <= c < 127 for c in raw):
                        nm = raw.decode('latin1')
                ek = f'   [slot@0x{v:x} = 0x{val:x}{(" → "+nm) if nm else ""}]'
        except Exception:
            pass
    print(f"  0x{ins.address:08x}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}{ek}")
