#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — CRC OKUMA HARİTASI: kapı neyin checksum'ını yapıyor?
================================================================
Soru: insn 122.3M → WTS arasındaki okumalar nereye?
  - imaj bölümleri (.text/.rdata/.retard*) → iç bütünlük (env'den bağımsız)
  - sahte modüller (0x75000000+) → API prologue/export kontrolü (ORTAM BAĞIMLI!)
  - PEB/TEB → ortam parmak izi
  - yığın/heap → runtime veri
Yöntem: UC_HOOK_MEM_READ → sayfa histogramı + bucket dağılımı.
Sahte modül okumaları: hangi API stub'ları okunuyor (mod_stubs ters haritasıyla).
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
PENCERE = 122_300_000
BASE = 0x10000000
SECS = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
        ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
        ('.retard1', 0x550000, 0xc01000)]

def bucket(addr):
    if BASE <= addr < BASE + 0xc01000:
        r = addr - BASE
        for n, lo, hi in SECS:
            if lo <= r < hi:
                return 'img:' + n
    if 0x00200000 <= addr < 0x00300000: return 'stack'
    if 0x00400000 <= addr < 0x00500000: return 'heap'
    if 0x75000000 <= addr < 0x78000000: return 'fake_mod'
    if addr >= 0x75000000: return 'yukari'
    if 0x7FFDE000 <= addr < 0x7FFF0000: return 'peb_teb'
    if 0x0F000000 <= addr < 0x0F100000: return 'shim'
    if addr < 0x10000: return 'null'
    return f'diger_{addr >> 24:02x}'

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(aktif=False, sayfa={}, bucket={}, fake_mod_ilk=[], okuma=0, yazma={},
              insn_basla=None)

    # API stub ters haritası
    stub_rev = {}
    for mn, stubs in getattr(h, 'mod_stubs', {}).items():
        for api, addr in stubs.items():
            stub_rev[addr] = (mn, api)

    def on_read(uc, access, address, size, value, ud):
        if not st['aktif']:
            return True
        st['okuma'] += 1
        pg = address & ~0xFFF
        st['sayfa'][pg] = st['sayfa'].get(pg, 0) + 1
        b = bucket(address)
        st['bucket'][b] = st['bucket'].get(b, 0) + 1
        if 0x75000000 <= address < 0x78000000 and len(st['fake_mod_ilk']) < 40:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, min(size, 8)), 'little')
                                   if size <= 8 else b'')
            except Exception:
                v = -1
            st['fake_mod_ilk'].append((h.insn, address, size, v))
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

    def on_write(uc, access, address, size, value, ud):
        if st['aktif']:
            b = bucket(address)
            st['yazma'][b] = st['yazma'].get(b, 0) + 1
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'wtssendmessage' in ent[0].lower():
            st['aktif'] = False
            uc.emu_stop()
            return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if not st['aktif'] and h.insn >= PENCERE:
            st['aktif'] = True
            st['insn_basla'] = h.insn
            print(f"[OKU] pencere açıldı @insn {h.insn:,}", flush=True)
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    print(f"\n[OKU] insn={h.insn:,} ({dt:.0f}s) toplam okuma={st['okuma']:,} yazma={st['yazma']}")
    print("[OKU] BUCKET DAĞILIMI (okuma):")
    for b, c in sorted(st['bucket'].items(), key=lambda kv: -kv[1]):
        print(f"    {b:<20} {c:>10,}")
    print("[OKU] EN SICAK 25 SAYFA:")
    for pg, c in sorted(st['sayfa'].items(), key=lambda kv: -kv[1])[:25]:
        apin = stub_rev.get(pg, '')
        print(f"    0x{pg:08x}  {c:>8,}  {bucket(pg)} {apin}")
    if st['fake_mod_ilk']:
        print("[OKU] SAHTE MODÜL OKUMALARI (ilk 40, adres + değer):")
        for n, a, s, v in st['fake_mod_ilk']:
            api = stub_rev.get(a & ~0xF, stub_rev.get(a, ('?', '?')))
            print(f"    #{n:,} 0x{a:08x} sz={s} val=0x{v:x} {api}")

    out = dict(insn=h.insn, okuma=st['okuma'], bucket=st['bucket'],
               sayfa={hex(k): v for k, v in st['sayfa'].items()},
               yazma=st['yazma'],
               fake_mod_ilk=[(n, hex(a), s, hex(v) if v >= 0 else '?') for n, a, s, v in st['fake_mod_ilk']])
    with open(os.path.join(OUTDIR, 'crc_okuma_haritasi.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(f"[OKU] → {OUTDIR}/crc_okuma_haritasi.json")

if __name__ == '__main__':
    main()
