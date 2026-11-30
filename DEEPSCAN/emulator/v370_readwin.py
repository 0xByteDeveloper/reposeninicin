#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — DOĞRULAMA DÖNGÜSÜ OKUMA İZİ (120.78M → 120.86M)
=================================================================
0x106c34b5 döngüsü (151 iter, ~156 insn/iter) + 37k çizgisel blok ne okuyor?
  - path string (0x2f7b74)? → yol kontrolü
  - .retard1 blob? → bytecode doğrulama
  - yığın (A fazı çıktısı)? → zincir doğrulama
TÜM okuma+yazma (adres, boy, değer) kaydedilir → analiz.
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
W_LO, W_HI = 120_780_000, 120_860_000
BASE = 0x10000000
SECS = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
        ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
        ('.retard1', 0x550000, 0xc01000)]

def bucket(addr):
    if BASE <= addr < BASE + 0xc01000:
        r = addr - BASE
        for n, lo, hi in SECS:
            if lo <= r < hi:
                return f'img:{n}+0x{r-lo:x}'
    if 0x00200000 <= addr < 0x00300000: return f'stack+0x{addr-0x200000:x}'
    if 0x00400000 <= addr < 0x00500000: return 'heap'
    if 0x75000000 <= addr < 0x78000000: return f'fake_mod_{addr>>24:02x}+0x{addr & 0xFFFFFF:x}'
    if 0x7FFDE000 <= addr < 0x7FFF0000: return f'peb_teb+0x{addr-0x7FFDE000:x}'
    if 0x0F000000 <= addr < 0x0F100000: return 'shim'
    return f'diger_{addr:08x}'

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(okuma=[], yazma=[], aktif=False)

    def on_read(uc, access, address, size, value, ud):
        if st['aktif']:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                v = -1
            st['okuma'].append((h.insn, address, size, v))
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
        if W_LO <= h.insn <= W_HI:
            st['aktif'] = True
        else:
            st['aktif'] = False
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    print(f"[OKW] insn={h.insn:,} ({dt:.0f}s) okuma={len(st['okuma']):,} yazma={len(st['yazma']):,}")
    from collections import Counter, defaultdict
    bk = Counter(bucket(a) for _, a, s, v in st['okuma'])
    print("[OKW] OKUMA bucket dağılımı:")
    for b, c in bk.most_common(30):
        print(f"    {b:<28} {c:>8,}")
    # yığın dışı, imaj-dışı, path tamponuna (0x2f7b74) okuma var mı?
    path_okuma = [(n, a, s, v) for n, a, s, v in st['okuma'] if 0x2f7b60 <= a <= 0x2f7b95]
    print(f"[OKW] path tamponu (0x2f7b60-95) okuma: {len(path_okuma)}")
    for n, a, s, v in path_okuma[:30]:
        print(f"    #{n:,} 0x{a:08x} sz={s} val=0x{v&0xFFFFFFFF:x} '{chr(v&0xFF) if 32<=(v&0xFF)<127 else '.'}'")
    # imaj okumaları (.retard1 bytecode fetch dışı — tekrar eden sayfalar)
    img_okuma = [(n, a, s, v) for n, a, s, v in st['okuma'] if BASE <= a < BASE + 0xc01000]
    img_pages = Counter(a & ~0xFFF for _, a, s, v in img_okuma)
    print(f"[OKW] imaj okuma: {len(img_okuma):,}, sayfalar: {[(hex(p), c) for p, c in img_pages.most_common(10)]}")

    with open(os.path.join(OUTDIR, 'dogrulama_okuma.json'), 'w') as f:
        json.dump(dict(okuma=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['okuma']],
                       yazma=[(n, hex(a), s, hex(v & 0xFFFFFFFF)) for n, a, s, v in st['yazma']]), f)
    print(f"[OKW] → {OUTDIR}/dogrulama_okuma.json")

if __name__ == '__main__':
    main()
