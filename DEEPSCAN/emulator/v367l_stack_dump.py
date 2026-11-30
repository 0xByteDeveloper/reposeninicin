#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367l — DllMain sonrası STACK DÖKÜMÜ:
  1) Yazılan stack bölgelerinde NE var? (string? tablo? kod?)
  2) 0x2F0000 bölgesindeki veriyi analiz et
  3) Çözülmüş import isimleri stack'te mi?
"""
import struct, sys, re
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, STACK_BASE, STACK_SIZE
from unicorn import *
from unicorn.x86_const import *

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
# yazı bölgelerini izle
writes = {}
def on_write(uc, access, address, size, value, ud):
    writes[address & ~0xFFF] = writes.get(address & ~0xFFF, 0) + size
    return True
hw = h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
h.run(h.pe.entry_rva, max_insn=20_000_000)
h.uc.hook_del(hw)

pages = sorted(writes.items())
print(f"Yazılan sayfalar: {len(pages)}")
for p, c in pages[:12]:
    print(f"  0x{p:08x}: {c:,} bayt")

# stack'i oku ve string/kod tara
stack = bytes(h.uc.mem_read(STACK_BASE, STACK_SIZE))
# yazılan sayfaların kesişimi
print("\nSTACK İÇERİK ANALİZİ (yazılan bölgeler):")
api_like = re.compile(rb'[A-Za-z_][A-Za-z0-9_@$.]{5,45}\x00')
for page, cnt in pages:
    if not (STACK_BASE <= page < STACK_BASE+STACK_SIZE): continue
    off = page - STACK_BASE
    chunk = stack[off:off+0x1000]
    if not any(chunk): continue
    # stringler
    strs = [m.group()[:-1].decode('latin1') for m in api_like.finditer(chunk)]
    strs = [s for s in strs if len(s) >= 6 and not re.match(r'^[A-Za-z]$', s)]
    # dword istatistikleri
    dwords = struct.unpack(f'<{len(chunk)//4}I', chunk[:(len(chunk)//4)*4])
    ptr_img = sum(1 for v in dwords if 0x10000000 <= v < 0x10C00000)
    ptr_stack = sum(1 for v in dwords if STACK_BASE <= v < STACK_BASE+STACK_SIZE)
    ptr_fake = sum(1 for v in dwords if 0x76000000 <= v < 0x78000000)
    nz = sum(1 for v in dwords if v)
    if nz > 8:
        print(f"\n  SAYFA 0x{page:08x} ({cnt:,}B yazım): dword sıfır-olmayan={nz}, imaj-ptr={ptr_img}, stack-ptr={ptr_stack}, fake-mod-ptr={ptr_fake}")
        if strs:
            print(f"    STRINGLER ({len(strs)}): {strs[:15]}")
        # ilk 16 nonzero dword
        sample = [hex(v) for v in dwords if v][:12]
        print(f"    nonzero dword örnek: {sample}")

# özel: stub'ın okuduğu .UzA0 tablo değeri bölgesi
print("\n.UzA0 0x46F930-0x46F980 (stub'ın okuduğı tablo):")
d = bytes(h.uc.mem_read(BASE+0x46F930, 0x50))
for r in range(0, 0x50, 16):
    print(f"  0x{BASE+0x46F930+r:08x}: {d[r:r+16].hex()}")
EOF_MARKER = True
