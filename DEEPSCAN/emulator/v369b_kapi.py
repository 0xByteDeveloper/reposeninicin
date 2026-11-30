#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V369b — KAPI SALDIRISI v2: RESTORE'SUZ, KESİNTİSİZ KOŞU
========================================================
V369 deneyi: disk-snapshot'ı yeni Unicorn instance'ına yüklemek CPU durumunun
(FPU/SSE/gizli segmentler) bir kısmını kaybettirdiği için koşu saptı
(0x41d7/0x2f8f zıplamaları). Çözüm: restore YOK — her deneme taze kesintisli
tam koşu (0 → EP → ... → 120M → hedef dalda FLIP → WTS penceresi → sonuç).
Maliyet: ~145 sn/koşu; determinizm %100.

mod katalog        — tam koşu; 120M sonrası koşulan TÜM jcc'leri toplar; WTS anında durur
mod flip <addr>    — tam koşu; addr ilk geçildiğinde bayrak-ters-flip; WTS'ye ulaşır mı?
mod cift <a1> <a2> — iki dalı aynı koşuda çevir (çoklu doğrulama hipotezi)
Her flip koşusunda: bölüm yazmaları + yeni VirtualAlloc bölgeleri + OEP izlenir.
"""
import sys, os, json, struct, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v369'
PENCERE = 119_900_000          # bu insn'den SONRA jcc toplama/flip aktif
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

def kozu(flip_list=None, budget=150_000_000, katalog_mod=False):
    """Tek kesintisiz koşu. flip_list: [(addr, op), ...] — ilk geçişte bayrak ters çevrilir.
    Dönüş: (h, sonuc_dict)"""
    h = KHarnessReal(DLL, verbose=False)
    st = dict(flip_list=flip_list or [], flipped=set(), katalog={}, wts=None,
              sec_writes={}, insn0_regions=0, oep=None, durdu=False)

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
        if ent and 'wtssendmessage' in ent[0].lower():
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            stack = [struct.unpack('<I', uc.mem_read(esp + i * 4, 4))[0] for i in range(64)]
            st['wts'] = dict(insn=h.insn, ret=ret, stack=stack)
            if not katalog_mod:
                st['durdu'] = True
                uc.emu_stop()
                return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if h.insn > PENCERE:
            # jcc katalogu
            if (katalog_mod or flip_list) and addr not in st['katalog'] and size >= 2:
                try:
                    b0 = bytes(uc.mem_read(addr, 1))[0]
                    if 0x70 <= b0 <= 0x7F:
                        st['katalog'][addr] = dict(insn=h.insn, op=b0, uzun=False)
                    elif b0 == 0x0F and size >= 6:
                        b1 = bytes(uc.mem_read(addr + 1, 1))[0]
                        if 0x80 <= b1 <= 0x8F:
                            st['katalog'][addr] = dict(insn=h.insn, op=b1, uzun=True)
                except Exception:
                    pass
            # flip
            for fa, fop in st['flip_list']:
                if addr == fa and fa not in st['flipped']:
                    st['flipped'].add(fa)
                    efl = uc.reg_read(UC_X86_REG_EFLAGS)
                    uc.reg_write(UC_X86_REG_EFLAGS, efl ^ FLAGBIT[fop & 0xF])
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=budget)
    dt = time.time() - t0
    sonuc = dict(insn=h.insn, sure=int(dt), wts=st['wts'], sec_writes={k: v[0] for k, v in st['sec_writes'].items()},
                 sec_pages={k: len(v[1]) for k, v in st['sec_writes'].items()},
                 n_regions=len(h.regions), crash=h.crash, eax=h.uc.reg_read(UC_X86_REG_EAX),
                 flipped=[hex(a) for a in st['flipped']],
                 katalog={hex(a): k for a, k in st['katalog'].items()} if katalog_mod else None,
                 apis=[f"{d}!{f}" for f, d, a, r in h.api_log[-15:]])
    return h, st, sonuc

def mod_katalog():
    h, st, r = kozu(katalog_mod=True)
    wts = r['wts']
    kat = r['katalog']
    print(f"[KAT] insn={r['insn']:,} süre={r['sure']}s WTS={'VAR @'+str(wts['insn']) if wts else 'YOK'}")
    print(f"[KAT] pencerede koşulan jcc: {len(kat)} benzersiz")
    if wts:
        zincir = [hex(x) for x in wts['stack'] if BASE <= x < BASE + 0xc01000][:10]
        print(f"[KAT] WTS ret=0x{wts['ret']:08x} zincir={zincir}")
    out = dict(wts=r['wts'], katalog=kat, insn=r['insn'], sec_writes=r['sec_writes'])
    with open(os.path.join(OUTDIR, 'katalog.json'), 'w') as f:
        json.dump(out, f, indent=1, default=str)
    print(f"[KAT] → {OUTDIR}/katalog.json")

def mod_flip(addrs):
    flips = []
    for a in addrs:
        addr = int(a, 16)
        op = 0x75  # varsayılan jne
        flips.append((addr, op))
    h, st, r = kozu(flip_list=flips)
    wts = r['wts']
    asildi = not wts and (r['sec_writes'] or r['n_regions'] > 1)
    print(f"[FLIP] {addrs} → WTS={'VAR (kapı kapalı)' if wts else 'YOK!'} insn={r['insn']:,} "
          f"crash={r['crash']} sec_writes={r['sec_writes']} bölgeler={r['n_regions']} flipped={r['flipped']}")
    if asildi:
        print("[FLIP] *** KAPI AŞILDI — deşifre/alloc faaliyeti var! ***")
        h.dump_regions(os.path.join(OUTDIR, 'hasat_flip'))
    with open(os.path.join(OUTDIR, f'flip_{addrs[0][-6:]}.json'), 'w') as f:
        json.dump(r, f, indent=1, default=str)

def mod_iz(addr):
    """Flip + son 60 talimat ring izi + tüm API dökümü — çökme noktası analizi."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    fa = int(addr, 16)
    h = KHarnessReal(DLL, verbose=False)
    ring = []
    st = dict(flipped=False)
    orig_disp = h._dispatch_api
    def disp(uc, a):
        ent = h.shim_map.get(a)
        if ent:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            api_log_len = len(h.api_log)
            h.api_log.append((f"→{ent[0]}", ent[3] if len(ent) > 3 else '?', [], ret))
        return orig_disp(uc, a)
    h._dispatch_api = disp
    orig = h._on_code
    def cb(uc, addr, size, ud):
        ring.append((h.insn, addr))
        if len(ring) > 60:
            ring.pop(0)
        if addr == fa and not st['flipped'] and h.insn > PENCERE:
            st['flipped'] = True
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            uc.reg_write(UC_X86_REG_EFLAGS, efl ^ FLAGBIT[0x75 & 0xF])
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)
    h.run(h.pe.entry_rva, max_insn=150_000_000)
    print(f"[İZ] flip={addr} flipped={st['flipped']} insn={h.insn:,} crash={h.crash}")
    print(f"[İZ] WTS={'VAR' if any('WTSSend' in f for f,d,a,r in h.api_log) else 'YOK'}")
    print(f"[İZ] son 12 API: {[f'{d}!{f}' for f,d,a,r in h.api_log[-12:]]}")
    print("[İZ] çökme öncesi son 60 talimat:")
    for n, a in ring:
        try:
            i = next(md.disasm(bytes(h.uc.mem_read(a, 10)), a))
            print(f"  #{n:,} {a:08x}: {i.mnemonic} {i.op_str}")
        except Exception:
            print(f"  #{n:,} {a:08x}: ?")
    print(f"[İZ] yazmaçlar: EAX={h.uc.reg_read(UC_X86_REG_EAX):08x} EBX={h.uc.reg_read(UC_X86_REG_EBX):08x} "
          f"ECX={h.uc.reg_read(UC_X86_REG_ECX):08x} EDX={h.uc.reg_read(UC_X86_REG_EDX):08x} "
          f"ESI={h.uc.reg_read(UC_X86_REG_ESI):08x} EDI={h.uc.reg_read(UC_X86_REG_EDI):08x}")

if __name__ == '__main__':
    os.makedirs(OUTDIR, exist_ok=True)
    ap = argparse.ArgumentParser()
    ap.add_argument('mod', choices=['katalog', 'flip', 'cift', 'iz'])
    ap.add_argument('addr', nargs='*')
    a = ap.parse_args()
    if a.mod == 'katalog':
        mod_katalog()
    elif a.mod == 'iz':
        mod_iz(a.addr[0])
    else:
        mod_flip(a.addr)
