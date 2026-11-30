#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — HASH TURU + NTDLL YÜRÜYÜŞÜ OKUMA İZİ (120.69M → 120.79M)
=================================================================
Bilinen: bu pencerede .retard1 hash turları (331/170/269/595/14 eleman)
+ ntdll export yürüyüşleri ×2 (0x77C00000, RVA 0x1150-0x1524).
Sorular:
  1. hash turlarının .retard1 kaynak aralıkları IAT sayfasını (0x105cd000) kapsıyor mu?
  2. ntdll yürüyüşleri ne okuyor (isimler? işaretçiler? ordinal)?
  3. hash akümülatörleri döngü sonunda neyle karşılaştırılıyor?
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
W_LO, W_HI = 120_690_000, 120_790_000
BASE = 0x10000000
IAT_LO, IAT_HI = 0x105cd000, 0x105cd0c0
md = Cs(CS_ARCH_X86, CS_MODE_32)

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(okuma=[], yazma=[], aktif=False, iat_okuma=0, ntdll_okuma=[],
              retard1_pages=set())

    def on_read(uc, access, address, size, value, ud):
        if st['aktif']:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                v = -1
            st['okuma'].append((h.insn, address, size, v))
            if IAT_LO <= address < IAT_HI:
                st['iat_okuma'] += 1
            if 0x77C00000 <= address < 0x77C40000:
                st['ntdll_okuma'].append((h.insn, address, size, v))
            if BASE + 0x550000 <= address < BASE + 0xc01000:
                st['retard1_pages'].add(address & ~0xFFF)
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

    def on_write(uc, access, address, size, value, ud):
        if st['aktif']:
            st['yazma'].append((h.insn, address, size, value))
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'messagebox' in ent[0].lower():
            uc.emu_stop()
            return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    orig = h._on_code
    def cb(uc, addr, size, ud):
        st['aktif'] = W_LO <= h.insn <= W_HI
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    print(f"[HW] insn={h.insn:,} ({dt:.0f}s) okuma={len(st['okuma']):,} yazma={len(st['yazma']):,}")
    print(f"[HW] IAT bölgesi (0x105cd000-0xc0) okuma: {st['iat_okuma']}")
    print(f"[HW] .retard1 okunan sayfa sayısı: {len(st['retard1_pages'])}")
    pg = sorted(st['retard1_pages'])
    if pg:
        print(f"[HW] .retard1 sayfa aralığı: 0x{pg[0]:08x}-0x{pg[-1]:08x} (IAT sayfası 0x105cd000 içinde mi: {0x105cd000 in st['retard1_pages']})")
    print(f"[HW] ntdll okuma: {len(st['ntdll_okuma'])}")
    for n, a, s, v in st['ntdll_okuma'][:60]:
        rel = a - 0x77C00000
        print(f"    #{n:,} ntdll+0x{rel:05x} sz={s} val=0x{v & 0xFFFFFFFF:x}")

    with open(os.path.join(OUTDIR, 'hash_okuma.json'), 'w') as f:
        json.dump(dict(okuma=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['okuma']],
                       yazma=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['yazma']],
                       ntdll=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['ntdll_okuma']],
                       retard1_pages=[hex(p) for p in sorted(st['retard1_pages'])],
                       iat_okuma=st['iat_okuma']), f)
    print(f"[HW] → {OUTDIR}/hash_okuma.json")

if __name__ == '__main__':
    main()
