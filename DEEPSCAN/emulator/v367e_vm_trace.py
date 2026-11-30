#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367e — VM girişinin ilk 40 talimatını register'larla izle: anahtar kaynağını bul."""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, MAGIC_RET, STACK_BASE, STACK_SIZE, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)
entry = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x10375a58

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
h.run(h.pe.entry_rva, max_insn=20_000_000)
ctx = h.uc.context_save()

# iz hook'u
trace = []
n = [0]
regs_of_interest = {
    'eax': UC_X86_REG_EAX, 'ebx': UC_X86_REG_EBX, 'ecx': UC_X86_REG_ECX, 'edx': UC_X86_REG_EDX,
    'esi': UC_X86_REG_ESI, 'edi': UC_X86_REG_EDI, 'ebp': UC_X86_REG_EBP, 'esp': UC_X86_REG_ESP,
}
orig = h._on_code
MAXT = 60
def tracing(uc, addr, size, ud):
    if n[0] < MAXT:
        rv = {k: uc.reg_read(r) for k, r in regs_of_interest.items()}
        code = bytes(uc.mem_read(addr, min(size, 15)))
        ins = next(md.disasm(code, addr), None)
        # bellek okuma/yazma operand değerleri
        trace.append((addr, ins.mnemonic if ins else '???', ins.op_str if ins else '', rv))
    n[0] += 1
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

# güvenli arena kur
ARENA = 0x20000000
h.uc.mem_map(ARENA, 0x10000)
h.uc.mem_write(ARENA, struct.pack('<I', ARENA+0x100)*(0x10000//4))
esp = STACK_BASE + STACK_SIZE - 0x4000
frame = [MAGIC_RET, ARENA+0x100, ARENA+0x200, ARENA+0x300, ARENA+0x400, ARENA+0x500, ARENA+0x600]
h.uc.context_restore(ctx)
h.uc.mem_write(esp-len(frame)*4, b''.join(struct.pack('<I', x) for x in frame))
h.uc.reg_write(UC_X86_REG_ESP, esp-len(frame)*4)
h.uc.reg_write(UC_X86_REG_EBP, esp+0x100)
for r, a in [(UC_X86_REG_EAX,0x100),(UC_X86_REG_EBX,0x200),(UC_X86_REG_ECX,0x300),(UC_X86_REG_EDX,0x400),(UC_X86_REG_ESI,0x500),(UC_X86_REG_EDI,0x600)]:
    h.uc.reg_write(r, ARENA+a)

try:
    h.uc.emu_start(entry, MAGIC_RET, 0, 2000)
except UcError as e:
    print("ERR:", e)

print(f"VM GİRİŞ 0x{entry:08x} — ilk {len(trace)} talimat:\n")
for i, (addr, mn, ops, rv) in enumerate(trace):
    print(f"{i:3}. 0x{addr:08x}: {mn:<8} {ops}")
    if i % 1 == 0:
        rstr = ' '.join(f"{k}={v:08x}" for k, v in rv.items())
        print(f"      {rstr}")
