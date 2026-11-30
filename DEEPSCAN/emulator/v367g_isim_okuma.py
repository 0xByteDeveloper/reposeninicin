#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367g — Loader'ın export isim OKUMALARINI izle:
hangi isimleri okudu, hangisinde durdu, hangisini BULAMADI?
Bootstrapping: eksik API'yi bul → listeye ekle → tekrar koş."""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from v367b_fake_modules import make_module_image, K32_EXPORTS, NT_EXPORTS, U32_EXPORTS
import importlib

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

# fake modüllerin isim bölgeleri haritası: adres → isim
name_at = {}
for mname, stubs in h.mod_stubs.items():
    base = h.mod_registry[mname]
    # export dir'den isim stringlerinin RVA'larını çöz
    d = bytes(h.uc.mem_read(base, 0x4000))
    n = struct.unpack_from('<I', d, 0x1000+24)[0]
    names_rva = struct.unpack_from('<I', d, 0x1000+32)[0]
    for i in range(n):
        ptr = struct.unpack_from('<I', d, names_rva+i*4)[0]
        end = d.index(b'\0', ptr)
        name_at[base+ptr] = d[ptr:end].decode()
print(f"{len(name_at)} export ismi adres haritası hazır")

# okuma izleyici
reads = []
seq = [0]
def on_read(uc, access, address, size, value, ud):
    if any(b <= address < b+0x40000 for b in h.mod_registry.values()):
        reads.append((seq[0], address))
    return True
hr = h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

# talimat sayacı (seq için on_code'u sarmala)
orig = h._on_code
def counted(uc, addr, size, ud):
    seq[0] = h.insn
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, counted)

print("DllMain koşuluyor (okuma izleme)...")
h.run(pe.entry_rva, max_insn=20_000_000)
h.uc.hook_del(hr)

# analiz: hangi isimler, hangi sırada okundu
mod_bases = {b: n for n, b in h.mod_registry.items()}
def mod_of(a):
    for b, n in mod_bases.items():
        if b <= a < b+0x40000: return n
    return None

print(f"\nToplam modül-içi okuma: {len(reads)}")
# isim okuma sırası (aynı isim arka arkaya = hash döngüsü)
seen_order = []
last = None
for s, a in reads:
    nm = name_at.get(a & ~0)  # tam adres eşleşmesi
    if nm and nm != last:
        seen_order.append((s, mod_of(a), nm))
        last = nm
    elif nm is None and last is not None:
        last = None
print(f"İsim okuma olayları (sıralı, tekrarsız geçişler): {len(seen_order)}")
print("\nİLK 40 isim okuması (insn#, modül, isim):")
for s, m, nm in seen_order[:40]:
    print(f"  #{s:>9,}  {m:<16} {nm}")
print("\nSON 25 isim okuması:")
for s, m, nm in seen_order[-25:]:
    print(f"  #{s:>9,}  {m:<16} {nm}")
