#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — TAM OKUMA HARİTASI + WTS STRING DÖKÜMÜ
=============================================
1) 0 → WTS arası TÜM bellek okumalarının sayfa histogramı:
   - imaj süpürmesi var mı? (.text CRC'si hangi aralık?)
   - PEB/TEB/sahte-modül okumaları ne zaman?
2) WTS anında (insn 122,813,241): 10 argümanlı WTSSendMessageW yığından
   okunur, pTitle (len 44) ve pMessage (len 46) tamponları DÖKÜLÜR.
   → string'ler gerçekten 0xFFFF mi? Kısmi deşifre mi? Hiç yazılmamış mı?
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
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
    if 0x7FFDE000 <= addr < 0x7FFF0000: return 'peb_teb'
    if 0x0F000000 <= addr < 0x0F100000: return 'shim'
    if addr < 0x10000: return 'null'
    return f'diger_{addr >> 24:02x}'

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(sayfa={}, bucket={}, img_text_pages=set(), img_rdata_pages=set(),
              peb_teb_ilk=[], okuma=0, wts=None)

    def on_read(uc, access, address, size, value, ud):
        st['okuma'] += 1
        pg = address & ~0xFFF
        st['sayfa'][pg] = st['sayfa'].get(pg, 0) + 1
        b = bucket(address)
        st['bucket'][b] = st['bucket'].get(b, 0) + 1
        if b == 'img:.text':
            st['img_text_pages'].add(pg)
        elif b == 'img:.rdata':
            st['img_rdata_pages'].add(pg)
        elif b == 'peb_teb' and len(st['peb_teb_ilk']) < 30:
            st['peb_teb_ilk'].append((h.insn, address, size))
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'wtssendmessage' in ent[0].lower():
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            args = [struct.unpack('<I', uc.mem_read(esp + 4 + i*4, 4))[0] for i in range(10)]
            st['wts'] = dict(insn=h.insn, ret=ret, args=args)
            # string tamponlarını dök (pTitle=args[2], pMessage=args[4])
            d = {}
            for isim, ptr, ln in [('title', args[2], args[3]), ('mesaj', args[4], args[5])]:
                try:
                    raw = bytes(uc.mem_read(ptr, min(ln, 128)))
                    d[isim] = dict(ptr=hex(ptr), len=ln, hex=raw.hex(),
                                   utf16=raw.decode('utf-16-le', errors='replace'))
                except Exception as e:
                    d[isim] = dict(ptr=hex(ptr), len=ln, hata=str(e))
            # stack etrafı da dök
            try:
                d['stack_cevre'] = bytes(uc.mem_read(args[4]-64, 256)).hex()
            except Exception:
                d['stack_cevre'] = ''
            st['wts']['stringler'] = d
            print(f"[WTS] insn={h.insn:,} args={[hex(a) for a in args]}", flush=True)
            for k, v in d.items():
                if k == 'stack_cevre':
                    continue
                print(f"[WTS] {k}: ptr={v.get('ptr')} len={v.get('len')} utf16={v.get('utf16')!r}", flush=True)
            uc.emu_stop()
            return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    tp = sorted(st['img_text_pages'])
    rp = sorted(st['img_rdata_pages'])
    print(f"\n[TAM] insn={h.insn:,} ({dt:.0f}s) okuma={st['okuma']:,}")
    print(f"[TAM] .text'te okunan sayfa: {len(tp)}/{(0x10b000-0x1000)//0x1000}")
    if tp:
        print(f"[TAM] .text aralığı: 0x{tp[0]:08x} - 0x{tp[-1]:08x}")
    print(f"[TAM] .rdata'da okunan sayfa: {len(rp)}/{(0x133000-0x10b000)//0x1000}")
    if rp:
        print(f"[TAM] .rdata aralığı: 0x{rp[0]:08x} - 0x{rp[-1]:08x}")
    print("[TAM] BUCKET (okuma):")
    for b, c in sorted(st['bucket'].items(), key=lambda kv: -kv[1]):
        print(f"    {b:<20} {c:>12,}")
    print("[TAM] PEB/TEB ilk okumalar:", [(n, hex(a), s) for n, a, s in st['peb_teb_ilk'][:12]])
    print("[TAM] EN SICAK 15 SAYFA:")
    for pg, c in sorted(st['sayfa'].items(), key=lambda kv: -kv[1])[:15]:
        print(f"    0x{pg:08x}  {c:>10,}  {bucket(pg)}")

    out = dict(insn=h.insn, okuma=st['okuma'], bucket=st['bucket'],
               img_text_pages=[hex(x) for x in tp], img_rdata_pages=[hex(x) for x in rp],
               peb_teb_ilk=[(n, hex(a), s) for n, a, s in st['peb_teb_ilk']],
               wts=st['wts'])
    with open(os.path.join(OUTDIR, 'tam_okuma_haritasi.json'), 'w') as f:
        json.dump(out, f, indent=1, default=str)
    print(f"[TAM] → {OUTDIR}/tam_okuma_haritasi.json")

if __name__ == '__main__':
    main()
