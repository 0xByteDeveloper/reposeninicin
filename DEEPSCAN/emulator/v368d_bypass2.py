#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V368d — KOŞULLU KAPI BYPASS: jne'yi SADECE geç fazda (insn > 122M) çevir.
Taze tam koşu (restore yok), bölüm yazma izleyici, büyük bütçe."""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, MAGIC_RET
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
FLIP_ADDR = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x10721d60
FLIP_AFTER = int(sys.argv[2]) if len(sys.argv) > 2 else 122_000_000
BUDGET = 250_000_000

h = KHarness(DLL, verbose=False)
writes = {}
def on_write(uc, access, address, size, value, ud):
    r = address - BASE
    sec = ('.text' if 0x1000<=r<0x10b000 else '.rdata' if 0x10b000<=r<0x133000 else
           '.data' if 0x133000<=r<0x154000 else '.retard0' if 0x154000<=r<0x550000 else
           '.retard1' if 0x550000<=r<0xc01000 else 'stack' if 0x200000<=address<0x300000 else
           'heap' if 0x400000<=address<0xc00000 else 'nullteb' if address < 0x3000 else
           'fake-mod' if 0x75000000<=address<0x78000000 else f'0x{(address & ~0xFFFF):08x}')
    writes[sec] = writes.get(sec, 0) + size
    return True
h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

orig = h._on_code
flipped = [False]
def cb(uc, addr, size, ud):
    if addr == FLIP_ADDR and not flipped[0] and h.insn > FLIP_AFTER:
        flipped[0] = True
        efl = uc.reg_read(UC_X86_REG_EFLAGS)
        uc.reg_write(UC_X86_REG_EFLAGS, efl ^ 0x40)
        print(f"[FLIP] 0x{FLIP_ADDR:08x} @insn {h.insn:,} çevrildi")
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, cb)

print(f"[KOŞU] flip=0x{FLIP_ADDR:x} (>{FLIP_AFTER:,} sonrası ilk çalıştırılışta), bütçe {BUDGET:,}")
t0 = time.time()
h.run(h.pe.entry_rva, max_insn=BUDGET)
print(f"\n[SONUÇ] {h.insn:,} insn, {time.time()-t0:.0f}s, crash={h.crash}")
print(f"EAX=0x{h.uc.reg_read(UC_X86_REG_EAX):08x} EIP=0x{h.uc.reg_read(UC_X86_REG_EIP):08x} flip={'yapıldı' if flipped[0] else 'YAPILMADI'}")
wts = any('WTSSend' in f for f, d, a, r in h.api_log)
print(f"WTS: {'VAR — kapı kapalı' if wts else 'YOK — AŞILDI!'}")
print(f"API'ler ({len(h.api_log)}): {[f'{d}!{f}' for f,d,a,r in h.api_log][:15]}")
print(f"\nBELLEK YAZIMALRI ({sum(writes.values()):,} bayt):")
for k, v in sorted(writes.items(), key=lambda x: -x[1]):
    print(f"   {k:<14} {v:>12,} bayt")
sec_writes = {k: v for k, v in writes.items() if k.startswith('.')}
if sec_writes:
    print("\n" + "!"*70)
    print("!!! BÖLÜMLERE YAZILDI — DEŞİFRE FAZI BAŞLADI !!!")
    print("!"*70)
