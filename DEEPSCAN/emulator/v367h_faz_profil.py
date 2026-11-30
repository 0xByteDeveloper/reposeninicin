#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367h — DllMain'in 702K-2.38M arası fazı ne yapıyor? Örnekleme histogramı."""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from collections import Counter

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

samples = Counter()
mem_samples = Counter()
orig = h._on_code
S = 20_000
def counted(uc, addr, size, ud):
    if h.insn % S == 0:
        samples[addr] += 1
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, counted)

# okuma örneklemesi: hangi adresler okunuyor (loop tespiti)
def on_read(uc, access, address, size, value, ud):
    if h.insn % S == 0:
        mem_samples[address & ~0xFFF] += 1
    return True
h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

h.run(pe.entry_rva, max_insn=20_000_000)

def sec_of(a):
    r = a - BASE
    if 0x1000 <= r < 0x86000: return '.text'
    if 0x86000 <= r < 0x159000: return '.rdata'
    if 0x159000 <= r < 0x1b5000: return '.data'
    if 0x1b6000 <= r < 0x504883: return '.UzA0'
    if 0x506000 <= r < 0xBF61B0: return '.UzA2'
    if 0x77A00000 <= a < 0x78000000: return 'fake-mod'
    if a < 0x3000: return 'null-TEB'
    if 0x200000 <= a < 0x300000: return 'stack'
    if 0x400000 <= a < 0xC00000: return 'heap'
    return 'dig'

print(f"Toplam {sum(samples.values())} EIP örneği:")
sec_c = Counter()
for a, c in samples.most_common(40):
    sec_c[sec_of(a)] += c
for a, c in samples.most_common(25):
    print(f"  0x{a:08x} [{sec_of(a):<8}] × {c}")
print(f"\nBölüm dağılımı: {dict(sec_c)}")
print(f"\nEn çok okunan sayfalar (örneklem):")
for p, c in mem_samples.most_common(15):
    print(f"  0x{p:08x} [{sec_of(p)}] × {c}")
