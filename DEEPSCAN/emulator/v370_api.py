#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — API İZİ: "Initialization error 3" öncesi TAM çağrı zinciri (argümanlarla)
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'

def rc(uc, p, n=64):
    try:
        b = bytes(uc.mem_read(p, n))
        s = b.split(b'\0')[0]
        return s.decode('utf-16-le', errors='replace') if b[:1] != b'\0' and any(x == 0 for x in b[1::2]) else s.decode('latin1', errors='replace')
    except Exception:
        return '?'

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    log = []

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            argc = ent[1]
            args = [struct.unpack('<I', uc.mem_read(esp + 4 + i*4, 4))[0] for i in range(min(argc, 8))]
            log.append(dict(insn=h.insn, api=ent[0], dll=ent[3] if len(ent) > 3 else '?',
                            args=[hex(a) for a in args], ret=hex(ret)))
            # isim-benzeri argümanları çöz (yığın/heap işaretçileri)
            for idx, a in enumerate(args):
                if 0x00200000 <= a < 0x00500000:
                    try:
                        log[-1][f'str{idx}'] = rc(uc, a)
                    except Exception:
                        pass
            if 'wtssendmessage' in ent[0].lower():
                # string arg'ları da çöz
                for idx, a in enumerate(args):
                    if 0x00200000 <= a < 0x00300000:
                        try:
                            log[-1][f'str{idx}'] = rc(uc, a)
                        except Exception:
                            pass
                uc.emu_stop()
                return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0
    print(f"[API] {len(log)} çağrı, {dt:.0f}s, insn={h.insn:,}")
    for i, e in enumerate(log):
        ek = ' '.join(f"{k}={v!r}" for k, v in e.items() if k.startswith('str'))
        print(f"  #{i:3d} insn#{e['insn']:>11,} {e['dll']:<18} {e['api']:<28} args={e['args']} {ek}")
    with open(os.path.join(OUTDIR, 'api_izi.json'), 'w') as f:
        json.dump(log, f, indent=1)
    print(f"[API] → {OUTDIR}/api_izi.json")

if __name__ == '__main__':
    main()
