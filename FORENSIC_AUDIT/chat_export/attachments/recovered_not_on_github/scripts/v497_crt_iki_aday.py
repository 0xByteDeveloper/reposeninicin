#!/usr/bin/env python3
"""v497k — CRT başlangıç adayları 0x44ba0 ve 0x52d0 tam gövde."""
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

def slot_oku(v):
    so = rva2off(v - BASE)
    if so is None: return ''
    val = struct.unpack_from('<I', data, so)[0]
    no = rva2off(val - BASE) if val else None
    if no is not None:
        raw = data[no+2:no+44].split(b'\x00')[0]
        if raw and all(32 <= c < 127 for c in raw):
            return f'   [slot 0x{v:x} → {raw.decode("latin1")}]'
    return f'   [slot 0x{v:x} = 0x{val:x}]'

for ad in (0x44ba0, 0x52d0):
    print('=' * 74)
    print(f'### RVA 0x{ad:x} (VA 0x{ad+BASE:08x})')
    o = rva2off(ad)
    for ins in md.disasm(data[o:o+0x2c0], BASE + ad):
        if ins.mnemonic == 'int3' and ins.address > BASE + ad + 0x10:
            break
        ek = ''
        if '[' in ins.op_str and ins.mnemonic in ('call', 'jmp'):
            try:
                v = int(ins.op_str.split('[')[1].rstrip(']'), 16)
                ek = slot_oku(v)
            except Exception: pass
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<18} {ins.mnemonic} {ins.op_str}{ek}")
