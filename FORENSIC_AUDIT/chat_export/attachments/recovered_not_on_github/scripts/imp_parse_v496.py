#!/usr/bin/env python3
"""Tam import tablosu parse (VMP raw-section uyumlu)"""
import struct, sys

def parse(path):
    with open(path,'rb') as f: data = f.read()
    e_lfanew = struct.unpack_from('<I', data, 0x3c)[0]
    machine, nsec = struct.unpack_from('<HH', data, e_lfanew+4)
    opt = e_lfanew+24
    magic = struct.unpack_from('<H', data, opt)[0]
    sec_off = opt + struct.unpack_from('<H', data, e_lfanew+20)[0]
    secs = []
    for i in range(nsec):
        o = sec_off+40*i
        name = data[o:o+8].rstrip(b'\x00').decode('latin1')
        vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
        secs.append((name, va, vs, rp, rs))
    def rva2off(rva):
        for name, va, vs, rp, rs in secs:
            if va <= rva < va + max(vs, rs) and rs > 0:
                return rp + (rva-va)
        return None
    dd = opt + (96 if magic==0x10b else 112)
    imp_rva = struct.unpack_from('<I', data, dd+8)[0]
    o = rva2off(imp_rva)
    print(f"### {path}")
    while o and o < len(data)-20:
        ent = data[o:o+20]
        if ent == b'\x00'*20: break
        oft, ts, fwd, name_rva, fthunk = struct.unpack_from('<IIIII', ent)
        no = rva2off(name_rva) if name_rva else None
        if not no: break
        dll = data[no:no+48].split(b'\x00')[0].decode('latin1','replace')
        funcs = []
        t_off = rva2off(oft if oft else fthunk)
        if t_off:
            while True:
                val = struct.unpack_from('<I', data, t_off)[0]
                if val == 0: break
                if val & 0x80000000:
                    funcs.append(f"ord#{val & 0xffff}")
                else:
                    fo = rva2off(val & 0x7fffffff)
                    if fo:
                        fn = data[fo+2:fo+2+64].split(b'\x00')[0].decode('latin1','replace')
                        funcs.append(fn)
                t_off += 4
                if len(funcs) > 200: break
        print(f"  {dll} ({len(funcs)}): {', '.join(funcs[:40])}")
        o += 20
    print()

for p in sys.argv[1:]:
    try: parse(p)
    except Exception as e: print(f"### {p}: HATA {e}\n")
