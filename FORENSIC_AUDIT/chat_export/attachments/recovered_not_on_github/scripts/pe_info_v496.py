#!/usr/bin/env python3
"""PE header analizi: loader + DLL'ler"""
import struct, sys

def pe_info(path):
    with open(path, 'rb') as f:
        data = f.read()
    print(f"\n{'='*70}\n{path}  ({len(data):,} bytes)")
    if data[:2] != b'MZ':
        print("  !! MZ yok"); return
    e_lfanew = struct.unpack_from('<I', data, 0x3c)[0]
    sig = data[e_lfanew:e_lfanew+4]
    print(f"  PE sig: {sig}")
    machine, nsec, ts, symptr, nsyms, opthdrsz, chars = struct.unpack_from('<HHIIIHH', data, e_lfanew+4)
    print(f"  Machine: 0x{machine:04x}  Sections: {nsec}  TimeDate: {ts} (0x{ts:x})")
    print(f"  Characteristics: 0x{chars:04x}  (DYNAMIC_BASE={'EVET' if chars & 0x40 else 'HAYIR'})")
    opt = e_lfanew + 24
    magic = struct.unpack_from('<H', data, opt)[0]
    print(f"  OptMagic: 0x{magic:04x} ({'PE32' if magic==0x10b else 'PE32+' if magic==0x20b else '?'})")
    if magic == 0x10b:
        base = struct.unpack_from('<I', data, opt+28)[0]
        align = struct.unpack_from('<I', data, opt+32)[0]
        falign = struct.unpack_from('<I', data, opt+36)[0]
        imgsiz = struct.unpack_from('<I', data, opt+56)[0]
        subsys = struct.unpack_from('<H', data, opt+68)[0]
        ep = struct.unpack_from('<I', data, opt+16)[0]
        print(f"  ImageBase: 0x{base:08x}  EntryPoint RVA: 0x{ep:08x}  ImageSize: 0x{imgsiz:x}")
        print(f"  Subsystem: {subsys} ({'GUI' if subsys==2 else 'CUI' if subsys==3 else subsys})")
    # sections
    sec_off = opt + struct.unpack_from('<H', data, e_lfanew+20)[0]
    print(f"  {'Name':<10} {'VirtAddr':>10} {'VirtSize':>10} {'RawPtr':>10} {'RawSize':>10} {'Chars':>10}")
    for i in range(nsec):
        o = sec_off + 40*i
        name = data[o:o+8].rstrip(b'\x00').decode('latin1')
        vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
        ch = struct.unpack_from('<I', data, o+36)[0]
        print(f"  {name:<10} 0x{va:08x} 0x{vs:08x} 0x{rp:08x} 0x{rs:08x} 0x{ch:08x}")
    # imports özeti
    dd_off = opt + 96 if magic == 0x10b else opt + 112
    imp_rva = struct.unpack_from('<I', data, dd_off+8)[0]
    print(f"  ImportDir RVA: 0x{imp_rva:x}", end='')
    if imp_rva:
        # ilk birkaç dll adını çöz (RVA->file)
        def rva2off(rva):
            for i in range(nsec):
                o = sec_off + 40*i
                vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
                if va <= rva < va + max(vs, rs):
                    return rp + (rva - va)
            return None
        o = rva2off(imp_rva)
        if o:
            dlls = []
            while True:
                ent = data[o:o+20]
                if len(ent) < 20 or ent == b'\x00'*20: break
                name_rva = struct.unpack_from('<I', ent, 12)[0]
                no = rva2off(name_rva) if name_rva else None
                if no:
                    nm = data[no:no+32].split(b'\x00')[0].decode('latin1', 'replace')
                    if nm: dlls.append(nm)
                o += 20
            print(f"  -> {len(dlls)} DLL: {', '.join(dlls[:18])}")
        else:
            print()

for p in sys.argv[1:]:
    try: pe_info(p)
    except Exception as ex:
        print(f"\n{p}: HATA {ex}")
