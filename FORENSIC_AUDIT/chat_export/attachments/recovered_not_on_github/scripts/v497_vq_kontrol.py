#!/usr/bin/env python3
"""v497b — UNPACKED loader'da VirtualQuery kontrol zincirini çözümle.
Hedef: 0x004d79a8 (V496 relay'de VirtualQuery'nin ret adresi) çevresi.
"""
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
    print(f"{name:<9} VA=0x{va:08x} VS=0x{vs:08x} RAW=0x{rp:08x} RS=0x{rs:08x}")

def rva2off(rva):
    for name, va, vs, rp, rs in secs:
        if va <= rva < va + max(vs, rs):
            if rs == 0: return None
            return rp + (rva - va)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

def disasm_at(va, back=300, fwd=120, label=''):
    rva = va - BASE
    off = rva2off(rva)
    print('=' * 76)
    print(f"[{label}] VA=0x{va:08x} RVA=0x{rva:08x} dosya=0x{off:08x}" if off else
          f"[{label}] VA=0x{va:08x} dosyada yok")
    if off is None: return
    # ret adresine tam düşen çözümü bul (geriye kaydırmalı)
    start0 = off - back
    best = None
    for delta in range(0, 200):
        s = start0 - delta
        if s < 0: break
        try:
            insns = list(md.disasm(data[s:off], BASE + (off - s))
                         if False else md.disasm(data[s:off], va - (off - s)))
            if insns and insns[-1].address + insns[-1].size == va:
                best = insns; break
        except Exception:
            pass
    pre = best if best else list(md.disasm(data[off-back:off], va-back))
    for ins in pre[-30:]:
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<18} {ins.mnemonic} {ins.op_str}")
    print('  --- hedef adres sonrası ---')
    for ins in md.disasm(data[off:off+fwd], va):
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<18} {ins.mnemonic} {ins.op_str}")

disasm_at(0x004d79a8, 400, 200, 'VirtualQuery ret (relay V496)')
