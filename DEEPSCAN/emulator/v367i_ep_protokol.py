#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367i — EP (çalışan) vs stub (çalışmayan) VM giriş protokollerini karşılaştır.
Çalışan zincirin anahtar kaynağını bul → stub'a uygula."""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

# EP ilk talimatları (emülasyondan ÖNCE, saf disasm)
print("EP STUB (0x5408D3) saf disasm:")
off = pe.rva2off(0x5408d3)
code = bytes(pe.data[off:off+64])
for i, ins in enumerate(md.disasm(code, BASE+0x5408d3)):
    print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    if i >= 12: break
# call hedefi
rel = struct.unpack_from('<i', code, 6)[0]
tgt = 0x5408d3 + 10 + rel
print(f"  → call hedefi: 0x{BASE+tgt:08x} (RVA 0x{tgt:x})")
off2 = pe.rva2off(tgt)
code2 = bytes(pe.data[off2:off2+128])
print(f"\nEP VM GİRİŞİ (0x{tgt:x}) saf disasm — ilk 25:")
for i, ins in enumerate(md.disasm(code2, BASE+tgt)):
    print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    if i >= 25: break

# Şimdi EMÜLE: EP'den ilk 30 talimat (trace ile) — anahtar okumaları
print("\n" + "="*90)
print("EP EMÜLASYON İZİ (ilk 30 talimat, register'larla):")
trace = []
n = [0]
REGS = {'eax': UC_X86_REG_EAX, 'ebx': UC_X86_REG_EBX, 'ecx': UC_X86_REG_ECX, 'edx': UC_X86_REG_EDX,
        'esi': UC_X86_REG_ESI, 'edi': UC_X86_REG_EDI}
orig = h._on_code
def tracing(uc, addr, size, ud):
    if n[0] < 30:
        rv = {k: uc.reg_read(r) for k, r in REGS.items()}
        c = bytes(uc.mem_read(addr, min(size, 15)))
        ins = next(md.disasm(c, addr), None)
        trace.append((addr, ins.mnemonic if ins else '?', ins.op_str if ins else '', rv))
    n[0] += 1
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)
h.run(pe.entry_rva, max_insn=20_000_000)
for i, (a, mn, ops, rv) in enumerate(trace):
    print(f"{i:3}. 0x{a:08x}: {mn:<9} {ops}")
    print(f"      {' '.join(f'{k}={v:08x}' for k,v in rv.items())}")
