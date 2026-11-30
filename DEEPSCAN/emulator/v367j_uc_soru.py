#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367j — ÜÇ SORU:
 1) .reloc kapsamı: [0x4BF94C] reloc'ta mı?
 2) .text çağrı sonrası baytlar: VM bytecode mı? (0x2475+ disasm denemesi)
 3) EP zincirinin okuduğu tablo adresleri (çalışan zincir = doğruluk örneği)
"""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)
h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

# ---- 1) reloc analizi ----
print("="*90)
print("1) .reloc ANALİZİ")
reloc_rva, reloc_sz = 0xbf7000, 0x658
off = pe.rva2off(reloc_rva)
reloc_targets = []
while off < pe.rva2off(reloc_rva) + reloc_sz:
    page_rva, block_sz = struct.unpack_from('<II', pe.data, off)
    if block_sz == 0: break
    n = (block_sz - 8) // 2
    for i in range(n):
        e = struct.unpack_from('<H', pe.data, off+8+i*2)[0]
        if e:
            typ = e >> 12; rva = page_rva + (e & 0xFFF)
            reloc_targets.append((rva, typ))
    off += block_sz
print(f"   Reloc girdisi: {len(reloc_targets)} (tipler: {set(t for _,t in reloc_targets)})")
print(f"   Reloc RVA aralığı: 0x{min(r for r,_ in reloc_targets):x} - 0x{max(r for r,_ in reloc_targets):x}")
hit = [r for r, t in reloc_targets if r == 0x4BF94C]
print(f"   [0x4BF94C] reloc'ta mı: {'EVET' if hit else 'HAYIR'}")
# .UzA0 içindeki reloc'lar
uza0_relocs = [r for r, t in reloc_targets if 0x1b6000 <= r < 0x504883]
print(f"   .UzA0 içindeki reloc: {len(uza0_relocs)}")
# reloc olmayan ama değeri 0x10xxxxxx olan dword'lar .UzA0'da → reloc eksikse ASLR yok zaten

# ---- 2) .text çağrı sonrası baytlar ----
print("\n2) .TEXT ÇAĞRI SONRASI BAYTLAR (VIP bölgesi)")
for site_rva in [0x2470, 0x2492, 0x2547]:
    off = pe.rva2off(site_rva)
    print(f"\n   Çağrı @0x{site_rva:x}: sonrası 48 bayt:")
    b = bytes(pe.data[off+5:off+5+48])
    print(f"     hex: {b[:32].hex()}")
    # x86 olarak disasm dene
    ins_list = list(md.disasm(b, BASE+site_rva+5))
    print(f"     x86 disasm ({len(ins_list)} talimat):")
    for i, ins in enumerate(ins_list[:8]):
        print(f"       0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")

# ---- 3) EP zincirinin tablo okumaları ----
print("\n3) EP ZİNCİRİNİN BELLEK OKUMALARI (.UzA0 veri tabloları)")
reads = []
n = [0]
orig = h._on_code
def tracing(uc, addr, size, ud):
    n[0] = h.insn
    return orig(uc, addr, size, ud)
def on_read(uc, access, address, size, value, ud):
    if n[0] < 3_000_000 and 0x101B6000 <= address < 0x10504883:  # .UzA0 içindeki okumalar
        # sadece KOD olmayan bölgeler (0x4B0000+ = tablo alanı)
        if 0x104B0000 <= address < 0x10504883:
            v = struct.unpack('<I', uc.mem_read(address & ~3, 4))[0]
            reads.append((n[0], address, v))
    return True
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)
h.uc.hook_add(UC_HOOK_MEM_READ, on_read)
h.run(pe.entry_rva, max_insn=20_000_000)

# tablo okuma özetü
print(f"   Toplam tablo okuması (0x104B0000-0x10504883): {len(reads)}")
uniq = {}
for insn_no, a, v in reads:
    uniq.setdefault(a, (insn_no, v))
print(f"   Benzersiz tablo adresi: {len(uniq)}")
for a, (insn_no, v) in sorted(uniq.items())[:30]:
    print(f"     0x{a:08x} = 0x{v:08x}  (ilk okuma insn #{insn_no:,})")
