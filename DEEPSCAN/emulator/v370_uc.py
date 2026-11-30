#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — HATA STRING MATERYALİZASYON İZİ
======================================================================
"Initialization error 3" string'i yığına (0x2f711c) yazıldığı ANI yakala:
  - 0x2f7000 sayfasına yazmaları insn>120M'de kaydet
  - '3' karakteri (0x2f7148'e 0x33 yazımı) anında: GPR dökümü + son 80 talimat
  - başlık (0x2f792c) yazımı da izlenir
Amaç: hatayı ÜRETEN sanal dalın bytecode konumunu (VIP/EBP) bulmak.
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
PAGE_LO, PAGE_HI = 0x002f7000, 0x002f8000
md = Cs(CS_ARCH_X86, CS_MODE_32)

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(yazmalar=[], uc_an = None, ring=[], son=[])

    def on_write(uc, access, address, size, value, ud):
        if PAGE_LO <= address < PAGE_HI:
            st['yazmalar'].append((h.insn, address, size, value))
            # tampon tamamlandı mı? (0x2f711c'den itibaren "Initialization error 3")
            if 0x2f7100 <= address <= 0x2f7160 and st.get('uc_an') is None:
                try:
                    buf = bytes(uc.mem_read(0x2f711c, 46)).decode('utf-16-le', errors='replace')
                    if 'Initialization error' in buf and buf.strip().endswith('3'):
                        st['uc_an'] = h.insn
                        st['son'] = list(st['ring'])
                        g = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'],
                                f'UC_X86_REG_{r}')) for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP']}
                        st['gpr'] = g
                        print(f"[UC] STRING TAMAM: {buf!r} insn={h.insn:,} GPR={ {k:hex(v) for k,v in g.items()} }", flush=True)
                except Exception:
                    pass
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if h.insn > 50_000:
            st['ring'].append((h.insn, addr))
            if len(st['ring']) > 80:
                st['ring'].pop(0)
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'messagebox' in ent[0].lower():
            print(f"[UC] MessageBox çağrıldı @{h.insn:,} — duruyorum", flush=True)
            uc.emu_stop()
            return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    print(f"\n[UC] insn={h.insn:,} ({dt:.0f}s) '3'-yazımı={st['uc_an']} toplam yazma={len(st['yazmalar'])}")
    # yazmaları bölgeye göre özetle
    bolge = {}
    for n, a, s, v in st['yazmalar']:
        bolge.setdefault(a & ~0xF, []).append((n, a, s, v))
    print(f"[UC] 16'lık bloklar: {len(bolge)}")
    for blk in sorted(bolge):
        ys = bolge[blk]
        print(f"    0x{blk:08x}: {len(ys)} yazma, ilk #{ys[0][0]:,} son #{ys[-1][0]:,}")
    if st['uc_an']:
        print(f"\n[UC] '3' yazımı anındaki son 60 talimat:")
        for n, a in st['son'][-60:]:
            try:
                i = next(md.disasm(bytes(h.uc.mem_read(a, 12)), a))
                print(f"    #{n:,} {a:08x}: {i.mnemonic} {i.op_str}")
            except Exception:
                print(f"    #{n:,} {a:08x}: ?")

    out = dict(insn=h.insn, uc_an=st['uc_an'],
               gpr={k: hex(v) for k, v in (st.get('gpr') or {}).items()},
               yazmalar=[(n, hex(a), s, hex(v)) for n, a, s, v in st['yazmalar'] if 0x2f70f0 <= a <= 0x2f7170 or 0x2f7920 <= a <= 0x2f7950],
               son=[[n, hex(a)] for n, a in st['son']])
    with open(os.path.join(OUTDIR, 'uc_iz.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(f"[UC] → {OUTDIR}/uc_iz.json")

if __name__ == '__main__':
    main()
