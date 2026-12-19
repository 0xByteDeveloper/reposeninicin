#!/usr/bin/env python3
"""v497c — yazarın anti-VM kontrol fonksiyonunun tam anatomisi (unpacked.exe)."""
import struct
from capstone import *

UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
BASE = 0x400000
data = open(UNP, 'rb').read()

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

def dump(va1, va2, label):
    print('=' * 76)
    print(f'### {label}  [0x{va1:08x}..0x{va2:08x}]')
    o1, o2 = rva2off(va1-BASE), rva2off(va2-BASE)
    if o1 is None or o2 is None:
        print('  dosyada yok'); return
    for ins in md.disasm(data[o1:o2], va1):
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<18} {ins.mnemonic} {ins.op_str}")

dump(0x004d77c0, 0x004d78a0, 'VM-fail hedefi 0x4d77e3 + önce')
dump(0x004d78a0, 0x004d7990, 'kontrol gövdesi (fonksiyon başı?)')
dump(0x004d7a20, 0x004d7b00, 'kontrol gövdesi devamı')
