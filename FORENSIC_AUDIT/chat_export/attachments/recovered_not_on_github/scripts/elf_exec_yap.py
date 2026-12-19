#!/usr/bin/env python3
"""wine ELF'ini ET_DYN(PIE) → ET_EXEC@sabit yüksek tabana dönüştür.
Gerekli adımlar:
 1. e_type: ET_EXEC; e_entry += BASE
 2. LOAD phdr vaddr/p_paddr += BASE (p_offset aynen — dosya içi konumlar değişmez)
 3. PT_PHDR p_vaddr += BASE
 4. DYNAMIC bölümdeki ADRES-değerli tag'ler += BASE (DT_NEEDED gibi string-offset'ler HAYIR)
 5. .rel.dyn R_386_RELATIVE girdileri: r_offset ve addend += BASE
"""
import struct, sys

BASE = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x7e000000
path = sys.argv[1]
d = bytearray(open(path, 'rb').read())
assert d[:4] == b'\x7fELF' and d[4] == 1  # ELF32

phoff = struct.unpack_from('<I', d, 28)[0]
phentsize = struct.unpack_from('<H', d, 42)[0]
phnum = struct.unpack_from('<H', d, 44)[0]
e_entry = struct.unpack_from('<I', d, 24)[0]

# 1) e_type -> ET_EXEC (offset 16)
assert struct.unpack_from('<H', d, 16)[0] == 3, "zaten ET_EXEC?"
struct.pack_into('<H', d, 16, 2)
struct.pack_into('<I', d, 24, e_entry + BASE)

ADDR_TAGS = {3,4,5,6,7,12,13,17,23,25,26, 0x6ffffef5, 0x6ffffff0, 0x6ffffffe, 0x6ffffffd}
interp_off = 0; interp_sz = 0
dyn_off = 0; dyn_count = 0
loads = []
for i in range(phnum):
    o = phoff + phentsize * i
    t = struct.unpack_from('<I', d, o)[0]
    if t == 1:  # PT_LOAD
        va = struct.unpack_from('<I', d, o+8)[0]
        pa = struct.unpack_from('<I', d, o+12)[0]
        fs = struct.unpack_from('<I', d, o+16)[0]
        loads.append((o, va, fs))
        struct.pack_into('<I', d, o+8, va + BASE)
        struct.pack_into('<I', d, o+12, pa + BASE)
    elif t == 2:  # PT_DYNAMIC
        va = struct.unpack_from('<I', d, o+8)[0]
        dyn_off = struct.unpack_from('<I', d, o+4)[0]
        fs = struct.unpack_from('<I', d, o+16)[0]
        dyn_count = fs // 8
        struct.pack_into('<I', d, o+8, va + BASE)
        struct.pack_into('<I', d, o+12, va + BASE)
    elif t == 3:  # PT_INTERP
        interp_off = struct.unpack_from('<I', d, o+4)[0]
        interp_sz = struct.unpack_from('<I', d, o+16)[0]
        va = struct.unpack_from('<I', d, o+8)[0]
        struct.pack_into('<I', d, o+8, va + BASE)
        struct.pack_into('<I', d, o+12, va + BASE)
    elif t != 0:  # PHDR, NOTE, GNU_* — hepsi kaydır
        va = struct.unpack_from('<I', d, o+8)[0]
        pa = struct.unpack_from('<I', d, o+12)[0]
        if va or pa:
            struct.pack_into('<I', d, o+8, va + BASE)
            struct.pack_into('<I', d, o+12, pa + BASE)

# 4) DYNAMIC adres tag'leri
if dyn_off:
    for i in range(dyn_count):
        eo = dyn_off + 8*i
        tag, val = struct.unpack_from('<II', d, eo)
        if tag == 0: break
        if tag in ADDR_TAGS:
            struct.pack_into('<II', d, eo, tag, val + BASE)

# 5) .rel.dyn — DT_REL(17) işaretli bölge: her girdi 8 bayt (r_offset, r_info)
#    R_386_RELATIVE(8) girdilerinde addend yok (REL'de addend = *r_offset'da)
#    i386 REL biçimi: r_offset(4), r_info(4) — reloc tipi 8 (RELATIVE) ise
#    hedefteki değer = bias + mevcut değer → dosyada yazılı değerler yok; sadece r_offset += BASE
if dyn_off:
    rel_off = relsz = 0
    for i in range(dyn_count):
        eo = dyn_off + 8*i
        tag, val = struct.unpack_from('<II', d, eo)
        if tag == 0: break
        if tag == 17: rel_off = val
        if tag == 18: relsz = val
    # rel_off şu an BASE eklenmiş halde — dosya ofsetine çevir
    def va2off(va):
        for o, v, fs in loads:      # v = ORİJİNAL vaddr
            if v <= va - BASE < v + fs:
                return struct.unpack_from('<I', d, o+4)[0] + (va - BASE - v)
        return None
    ro = va2off(rel_off) if rel_off else None
    if ro and relsz:
        nrel = 0
        for i in range(relsz // 8):
            eo = ro + 8*i
            r_offset, r_info = struct.unpack_from('<II', d, eo)
            typ = r_info & 0xff
            struct.pack_into('<I', d, eo, r_offset + BASE)   # TÜM r_offset'ler kayar
            nrel += 1
            if typ == 8:  # R_386_RELATIVE — addend'i (bellekteki değer) de kaydır
                doff = va2off(r_offset + BASE)
                if doff is not None and doff + 4 <= len(d):
                    val = struct.unpack_from('<I', d, doff)[0]
                    struct.pack_into('<I', d, doff, val + BASE)
        print(f".rel.dyn: {nrel} girdinin r_offset'i kaydırıldı")

    # ---- DT_JMPREL (.rel.plt): JUMP_SLOT r_offset'lerini de kaydır!
    jmp_off = pltrelsz = 0
    for i in range(dyn_count):
        eo = dyn_off + 8*i
        tag, val = struct.unpack_from('<II', d, eo)
        if tag == 0: break
        if tag == 23: jmp_off = val
        if tag == 2:  pltrelsz = val
    jo = va2off(jmp_off) if jmp_off else None
    if jo and pltrelsz:
        for i in range(pltrelsz // 8):
            eo = jo + 8*i
            r_offset, r_info = struct.unpack_from('<II', d, eo)
            struct.pack_into('<I', d, eo, r_offset + BASE)
            # LAZY başlangıç değeri: GOT slotu 0-tabanlı PLT stub adresi tutar → kaydır
            doff = va2off(r_offset + BASE)
            if doff is not None and doff + 4 <= len(d):
                val = struct.unpack_from('<I', d, doff)[0]
                # sadece 0-tabanlı imaj-içi adresler (PLT stubları) kaydır
                if 0 < val < 0x100000:
                    struct.pack_into('<I', d, doff, val + BASE)
        print(f"JMPREL r_offset'ler + lazy GOT değerleri kaydırıldı ({pltrelsz//8} girdi)")

# 6) .dynsym'de TANIMLI sembollerin st_value'ları da kaydır
#    (GLOB_DAT/JUMP_SLOT çözümü bias=0 iken ham st_value kullanır)
if dyn_off:
    symtab_va = 0; strtab_va = 0
    for i in range(dyn_count):
        eo = dyn_off + 8*i
        tag, val = struct.unpack_from('<II', d, eo)
        if tag == 0: break
        if tag == 6: symtab_va = val
        if tag == 5: strtab_va = val
    if symtab_va and strtab_va > symtab_va:
        so = va2off(symtab_va)
        nent = (strtab_va - symtab_va) // 16
        if so and 0 < nent < 8192:
            n = 0
            for k in range(nent):
                off = so + 16*k
                nm, val, sz, inf, oth, shn = struct.unpack_from('<IIIBBH', d, off)
                if shn != 0 and val:
                    struct.pack_into('<IIIBBH', d, off, nm, val + BASE, sz, inf, oth, shn)
                    n += 1
            print(f"dynsym: {n}/{nent} sembol st_value kaydırıldı")

out = path + '.exec'
open(out, 'wb').write(bytes(d))
print(f"OK: {out} ET_EXEC@0x{BASE:08x} entry=0x{e_entry+BASE:08x}")
# interp stringini göster
print("interp:", bytes(d[interp_off:interp_off+interp_sz]).split(b'\x00')[0].decode())
