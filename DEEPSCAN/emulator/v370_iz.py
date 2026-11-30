#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — ALTIN YOL İZİ: 0x1078bc56 flip sonrası 28M+ talimat ne yapıyor?
=====================================================================
V369 bulgusu: 0x1078bc56 (je) çevrilince WTS atlanıyor ve koşu 150M bütçeyi
crash'siz tüketiyor. Bu script:
  - EIP histogramı (16K'da bir örnekleme): sıkı döngü mü, yayılan hesap mı?
  - bölüm dağılımı: .text mi VM bölümleri (.retard*) mı?
  - rdtsc sayacı (spin-wait tespiti)
  - tüm API çağrıları + bölge/section yazma muhasebesi
  - son 100 talimat ring'i
Kullanım: python3 v370_iz.py [hex_flip_adres] [bütçe_M]
"""
import sys, os, json, struct, time
from collections import deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
PENCERE = 119_900_000
FLIP_DEF = 0x1078bc56
SECS = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
        ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
        ('.retard1', 0x550000, 0xc01000)]
BASE = 0x10000000
FLAGBIT = {0: 0x800, 1: 0x800, 2: 0x1, 3: 0x1, 4: 0x40, 5: 0x40, 6: 0x1, 7: 0x1,
           8: 0x80, 9: 0x80, 10: 0x4, 11: 0x4, 12: 0x800, 13: 0x800, 14: 0x40, 15: 0x40}

def sec_of(addr):
    if BASE <= addr < BASE + 0xc01000:
        r = addr - BASE
        for n, lo, hi in SECS:
            if lo <= r < hi:
                return n
    return None

def main():
    flip = int(sys.argv[1], 16) if len(sys.argv) > 1 else FLIP_DEF
    budget = (int(sys.argv[2]) if len(sys.argv) > 2 else 300) * 1_000_000
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(flipped=False, flip_insn=0, hist={}, rdtsc_sayi=0, ring=deque(maxlen=100),
              sec_writes={}, api_after=[], son_eip=None)

    def on_write(uc, access, address, size, value, ud):
        s = sec_of(address)
        if s:
            st['sec_writes'].setdefault(s, [0, set()])
            st['sec_writes'][s][0] += size
            st['sec_writes'][s][1].add(address & ~0xFFF)
        for b, r in h.regions.items():
            if b <= address < b + r['size']:
                r['writes'] += size; r['last_write_insn'] = h.insn
                break
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and st['flipped']:
            st['api_after'].append((h.insn, ent[0], ent[3] if len(ent) > 3 else '?'))
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    orig = h._on_code
    t0 = time.time()
    def cb(uc, addr, size, ud):
        if st['flipped']:
            # histogram: 16K'da bir
            if h.insn & 0x3FFF == 0:
                st['hist'][addr] = st['hist'].get(addr, 0) + 1
            # ring: son 100 (deque — O(1))
            st['ring'].append((h.insn, addr))
            st['son_eip'] = addr
            if h.insn % 10_000_000 == 0:
                print(f"[..] insn={h.insn:,} eip={addr:08x} t={time.time()-t0:.0f}s", flush=True)
        elif addr == flip and h.insn > PENCERE:
            st['flipped'] = True
            st['flip_insn'] = h.insn
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            uc.reg_write(UC_X86_REG_EFLAGS, efl ^ FLAGBIT[0x74 & 0xF])  # je → ZF
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    h.run(h.pe.entry_rva, max_insn=budget)
    dt = time.time() - t0

    # analiz
    hist = st['hist']
    toplam = sum(hist.values())
    benzersiz = len(hist)
    sec_dagilim = {}
    for a, c in hist.items():
        s = sec_of(a) or ('diger' if not (0x0F000000 <= a < 0x0F100000) else 'shim')
        sec_dagilim[s] = sec_dagilim.get(s, 0) + c
    top = sorted(hist.items(), key=lambda kv: -kv[1])[:20]

    print(f"[İZ] flip=0x{flip:x} @insn {st['flip_insn']:,} → son insn {h.insn:,} ({dt:.0f}s, {h.insn/max(dt,1):,.0f} insn/s)")
    print(f"[İZ] crash={h.crash}")
    print(f"[İZ] örneklem={toplam:,} benzersiz EIP={benzersiz} rdtsc={st['rdtsc_sayi']:,}")
    print(f"[İZ] bölüm dağılımı: {sec_dagilim}")
    print(f"[İZ] sec_writes={ {k:v[0] for k,v in st['sec_writes'].items()} } sayfa={ {k:len(v[1]) for k,v in st['sec_writes'].items()} }")
    print(f"[İZ] flip-sonrası API ({len(st['api_after'])}): {[f'{a}!{b}' for _,a,b in st['api_after'][-20:]]}")
    print(f"[İZ] bölgeler: {[(hex(b), r['size'], r['writes']) for b,r in h.regions.items()]}")
    print("[İZ] EN SICAK 20 EIP:")
    for a, c in top:
        print(f"    {a:08x}  {c:5d} örnekleme  ({sec_of(a) or '?'})")
    print("[İZ] SON 15 TALİMAT:")
    for n, a in st['ring'][-15:]:
        print(f"    #{n:,} {a:08x} ({sec_of(a) or '?'})")

    out = dict(flip=hex(flip), flip_insn=st['flip_insn'], son_insn=h.insn, crash=str(h.crash),
               benzersiz_eip=benzersiz, rdtsc=st['rdtsc_sayi'], sec_dagilim=sec_dagilim,
               sec_writes={k: v[0] for k, v in st['sec_writes'].items()},
               api_after=[(n, f, d) for n, f, d in st['api_after']],
               top20=[[hex(a), c] for a, c in top],
               ring=[[n, hex(a)] for n, a in st['ring']])
    with open(os.path.join(OUTDIR, f'iz_{flip:08x}.json'), 'w') as f:
        json.dump(out, f, indent=1, default=str)
    print(f"[İZ] → {OUTDIR}/")

if __name__ == '__main__':
    main()
