#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V368c — KAPI BYPASS DENEMESİ: jne flip ile loader'ı deşifre fazına sok.
Bölüm yazmalarını izle — .text/.retard0 YAZILIRSA = TAM RUNTIME UNPACK!
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, MAGIC_RET
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
CHECKPOINT_AT = 120_000_000
FLIP_ADDR = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x10721d60
BUDGET = 60_000_000

h = KHarness(DLL, verbose=False)
snap = {}
saved_ctx = [None]
done = [False]

# bölüm yazı izleyici
writes = {}
def on_write(uc, access, address, size, value, ud):
    r = address - BASE
    sec = ('.text' if 0x1000<=r<0x10b000 else '.rdata' if 0x10b000<=r<0x133000 else
           '.data' if 0x133000<=r<0x154000 else '.retard0' if 0x154000<=r<0x550000 else
           '.retard1' if 0x550000<=r<0xc01000 else 'stack' if 0x200000<=address<0x300000 else
           'heap' if 0x400000<=address<0xc00000 else f'0x{(address & ~0xFFFF):08x}')
    writes[sec] = writes.get(sec, 0) + size
    return True
h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

orig = h._on_code
def tracing(uc, addr, size, ud):
    if not done[0] and h.insn >= CHECKPOINT_AT:
        saved_ctx[0] = uc.context_save()
        for (start, end, perms) in uc.mem_regions():
            sz = end - start + 1
            if sz > 0x2000000: continue
            try: snap[start] = bytes(uc.mem_read(start, sz))
            except: pass
        done[0] = True
        print(f"[CKPT] #{h.insn:,} — {len(snap)} bölge")
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

h.run(h.pe.entry_rva, max_insn=200_000_000)  # checkpoint'a kadar
print(f"[F1] checkpoint alındı (baz koşu: {h.insn:,} insn, WTS={'VAR' if any('WTSSend' in f for f,d,a,r in h.api_log) else 'YOK'})")

# restore + FLIP + büyük bütçe
h.uc.context_restore(saved_ctx[0])
for start, blob in snap.items():
    h.uc.mem_write(start, blob)
h.api_log = []; h.log = []; h.crash = None; h.insn = CHECKPOINT_AT
writes.clear()

flipped = [False]
def cb(uc, addr, size, ud):
    if addr == FLIP_ADDR and not flipped[0]:
        flipped[0] = True
        efl = uc.reg_read(UC_X86_REG_EFLAGS)
        uc.reg_write(UC_X86_REG_EFLAGS, efl ^ 0x40)  # ZF çevir
        print(f"[FLIP] 0x{FLIP_ADDR:08x} çevrildi (insn #{h.insn:,})")
    return h._on_code(uc, addr, size, ud)
hk = h.uc.hook_add(UC_HOOK_CODE, cb)

print(f"\n[FLIP-KOŞU] 0x{FLIP_ADDR:08x}, bütçe {BUDGET:,}...")
t0 = time.time()
try:
    h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), MAGIC_RET, 0, BUDGET)
except UcError as e:
    print(f"hata: {e}")
h.uc.hook_del(hk)
print(f"\n[SONUÇ] +{h.insn-CHECKPOINT_AT:,} insn, {time.time()-t0:.0f}s, crash={h.crash}")
print(f"EAX=0x{h.uc.reg_read(UC_X86_REG_EAX):08x} EIP=0x{h.uc.reg_read(UC_X86_REG_EIP):08x}")
print(f"WTS: {'VAR — kapı yine kapandı' if any('WTSSend' in f for f,d,a,r in h.api_log) else 'YOK — KAPI AŞILDI!'}")
print(f"API'ler: {[f'{d}!{f}' for f,d,a,r in h.api_log][:12]}")
print(f"\nBELLEK YAZIMALRI ({sum(writes.values()):,} bayt):")
for k, v in sorted(writes.items(), key=lambda x: -x[1]):
    print(f"   {k:<14} {v:>12,} bayt")
