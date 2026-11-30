#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367d — Tek VM stub profilleme: zaman nerede geçiyor?"""
import struct, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v367_kzincir import KHarness, MAGIC_RET, STACK_BASE, STACK_SIZE, BASE
from unicorn import *
from unicorn.x86_const import *
from collections import Counter

which = sys.argv[1] if len(sys.argv) > 1 else '0x10375a58'
entry = int(which, 16)
budget = int(sys.argv[2]) if len(sys.argv) > 2 else 10_000_000

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
h.run(h.pe.entry_rva, max_insn=20_000_000)
ctx = h.uc.context_save()

# profil altyapısı: her 50K talimatta EIP örneklemi
h.samples = Counter()
h.reg_samples = Counter()
orig_on_code = h._on_code
SAMPLE_EVERY = 50_000
def profiled_on_code(uc, addr, size, ud):
    if h.insn % SAMPLE_EVERY == 0:
        h.samples[addr] += 1
        ebx = uc.reg_read(UC_X86_REG_EBX)
        esi = uc.reg_read(UC_X86_REG_ESI)
        edi = uc.reg_read(UC_X86_REG_EDI)
        # VM bağlamı: vip/vsp/key register tahmini
        h.reg_samples[('ebx', ebx >> 12)] += 1
        h.reg_samples[('esi', esi >> 12)] += 1
        h.reg_samples[('edi', edi >> 12)] += 1
    return orig_on_code(uc, addr, size, ud)

# hook'u değiştir: eskiyi kaldır, yenisini ekle
h.uc.hook_del(h.hook_code)
h.hook_code = h.uc.hook_add(UC_HOOK_CODE, profiled_on_code)

h.api_log = []
h.log = []
h.insn = 0
esp = STACK_BASE + STACK_SIZE - 0x4000
h.uc.context_restore(ctx)
h.uc.mem_write(esp-4, struct.pack('<I', MAGIC_RET))
h.uc.reg_write(UC_X86_REG_ESP, esp-4)
h.uc.reg_write(UC_X86_REG_EBP, 0)
h.uc.reg_write(UC_X86_REG_ECX, 0x11111111)
h.uc.reg_write(UC_X86_REG_EDX, 0x22222222)

print(f"STUB {hex(entry)} koşuluyor (bütçe {budget:,})...")
t0 = time.time()
try:
    h.uc.emu_start(entry, MAGIC_RET, 0, budget)
except UcError as e:
    print("HATA:", e)
dt = time.time()-t0
print(f"Bitti: {h.insn:,} insn, {dt:.1f}s, crash={h.crash}")
print(f"API çağrıları: {[(f,d) for f,d,a,r in h.api_log][:20]}")
print(f"Log: {h.log[:20]}")

def sec_of(a):
    r = a - BASE
    if 0x1000 <= r < 0x86000: return '.text'
    if 0x86000 <= r < 0x159000: return '.rdata'
    if 0x159000 <= r < 0x1b5000: return '.data'
    if 0x1b6000 <= r < 0x504883: return '.UzA0 (VM)'
    if 0x506000 <= r < 0xBF61B0: return '.UzA2 (loader VM)'
    if 0x77C00000 <= a < 0x78000000: return 'fake-modüller'
    if a < 0x3000: return 'null-TEB'
    if STACK_BASE <= a < STACK_BASE+STACK_SIZE: return 'stack'
    return f'?0x{a:08x}'

print(f"\nEIP ÖRNEKLEM DAĞILIMI ({sum(h.samples.values())} örnek):")
sec_c = Counter()
for a, c in h.samples.most_common(30):
    sec_c[sec_of(a)] += c
    print(f"  0x{a:08x} [{sec_of(a)}] × {c}")
print(f"\nBölüm bazında: {dict(sec_c)}")
print(f"\nRegister üst-bit dağılımı (VM vip/vsp/key tespiti): {h.reg_samples.most_common(8)}")
