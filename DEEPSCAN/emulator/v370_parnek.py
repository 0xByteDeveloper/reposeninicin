#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — MODÜL PARMAK İZİ ANALİZİ
================================================================
Bulgu: LoadLibraryA("user32.dll") sonrası loader user32 PE başlığından
32 değer okuyor, isim yürümüyor, sonra FreeLibrary + sessiz çıkış.
= başlık parmak izi / yapısal kontrol. Bu koşu:
  - TÜM sahte modül okumalarını (adres+değer+sıra) kaydeder
  - LoadLibraryA→FreeLibrary arası TÜM okumaların bucket haritası
  - FreeLibrary anında yazmaç dökümü + önceki 120 talimat (disasm)
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
MOD_LO, MOD_HI = 0x75000000, 0x78000000
md = Cs(CS_ARCH_X86, CS_MODE_32)

def str_oku(uc, p, n=80):
    try:
        b = bytes(uc.mem_read(p, n))
    except Exception:
        return None
    b = b.split(b'\0')[0]
    if not b:
        return ''
    if len(b) >= 2 and all(x == 0 for x in b[1::2]):
        return b.decode('utf-16-le', errors='replace')
    return b.decode('latin1', errors='replace')

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(mod_okuma=[], log=[], faz=0, faz_okuma={}, ring=[], fl_reg=None, apis=[])

    def on_read(uc, access, address, size, value, ud):
        if MOD_LO <= address < MOD_HI:
            try:
                val = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                val = -1
            st['mod_okuma'].append((h.insn, address, size, val))
            st['faz_okuma'][st['faz']] = st['faz_okuma'].get(st['faz'], 0) + 1
        else:
            b = ('stack' if 0x00200000 <= address < 0x00300000 else
                 'heap' if 0x00400000 <= address < 0x00500000 else
                 'retard1' if 0x10550000 <= address < 0x10c01000 else 'diger')
            st['faz_okuma'][st['faz']] = st['faz_okuma'].get(st['faz'], 0) + 1
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            argc = ent[1]
            args = [struct.unpack('<I', uc.mem_read(esp + 4 + i*4, 4))[0] for i in range(min(argc, 8))]
            e = dict(insn=h.insn, api=ent[0], dll=ent[3] if len(ent) > 3 else '?',
                     args=[hex(a) for a in args], ret=hex(ret))
            for idx, a in enumerate(args):
                if 0x00200000 <= a < 0x00500000:
                    s = str_oku(uc, a)
                    if s:
                        e[f'str{idx}'] = s
            st['log'].append(e)
            if ent[0].lower() == 'loadlibrarya':
                st['faz'] = 1          # LoadLibrary → karar penceresi
            elif ent[0].lower() == 'freelibrary':
                st['faz'] = 2
                st['fl_reg'] = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'],
                                          f'UC_X86_REG_{r}')) for r in
                                ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP','EFLAGS']}
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if st['faz'] == 1:
            st['ring'].append((h.insn, addr))
            if len(st['ring']) > 120:
                st['ring'].pop(0)
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=130_000_000)
    dt = time.time() - t0

    print(f"[PAR] {len(st['log'])} API, modül okuma={len(st['mod_okuma'])}, insn={h.insn:,} ({dt:.0f}s) crash={h.crash}")
    for i, e in enumerate(st['log']):
        ek = ' '.join(f"{k}={v!r}" for k, v in e.items() if k.startswith('str'))
        print(f"  #{i} #{e['insn']:,} {e['api']} {e['args']} {ek}")
    print(f"[PAR] faz okuma dağılımı: {st['faz_okuma']}")
    print(f"[PAR] MODÜL OKUMALARI (sıralı, ilk 80):")
    for n, a, s, v in st['mod_okuma'][:80]:
        rel = a & 0xFFFFF
        mod = f"{a >> 24:02x}"
        print(f"    #{n:>11,} 0x{a:08x} [mod{mod}+0x{rel:05x}] sz={s} val=0x{v & 0xFFFFFFFF:x}")
    if st['fl_reg']:
        print(f"[PAR] FreeLibrary anı yazmaçları: " +
              " ".join(f"{k}={v:08x}" for k, v in st['fl_reg'].items() if k != 'EFLAGS') +
              f" EFL={st['fl_reg']['EFLAGS']:08x}")
    print("[PAR] FreeLibrary öncesi son 40 talimat:")
    for n, a in st['ring'][-40:]:
        try:
            i = next(md.disasm(bytes(h.uc.mem_read(a, 12)), a))
            print(f"    #{n:,} {a:08x}: {i.mnemonic} {i.op_str}")
        except Exception:
            print(f"    #{n:,} {a:08x}: ?")

    out = dict(insn=h.insn, crash=str(h.crash), api=st['log'],
               faz_okuma=st['faz_okuma'],
               mod_okuma=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['mod_okuma']],
               fl_reg={k: hex(v) for k, v in (st['fl_reg'] or {}).items()},
               ring=[[n, hex(a)] for n, a in st['ring']])
    with open(os.path.join(OUTDIR, 'parmak_izi.json'), 'w') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"[PAR] → {OUTDIR}/parmak_izi.json")

if __name__ == '__main__':
    main()
