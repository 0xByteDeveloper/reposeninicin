#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — KARAR PENCERESİ TAM İZİ
=================================================================
120,655,000 → 120,860,000 arası (205k talimat):
  GetModuleFileNameW#1 (yol alındı) → KONTROL → HATA KARARI →
  "Initialization error 3" çözümü BAŞLAR.
Bu pencerede:
  - TÜM talimatlar (insn, addr, boy, baytlar) kaydedilir
  - her jcc anında GPR dökümü
  - VIP göstergeleri (EBP/EBX) izlenir
Çıktı: karartay.json + insan-okurur döküm (jcc'ler + karar zinciri)
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
W_LO, W_HI = 120_655_000, 120_860_000
md = Cs(CS_ARCH_X86, CS_MODE_32)

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(iz=[], jcc=[], aktif=False)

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
            try:
                b = bytes(uc.mem_read(addr, min(size, 8)))
            except Exception:
                b = b''
            st['iz'].append((h.insn, addr, size, b.hex()))
            if 0x70 <= b[0] <= 0x7F if len(b) else False:
                pass
            if len(b) and (0x70 <= b[0] <= 0x7F or (b[0] == 0x0F and len(b) > 1 and 0x80 <= b[1] <= 0x8F)):
                g = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'],
                        f'UC_X86_REG_{r}')) for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP']}
                g['EFL'] = uc.reg_read(UC_X86_REG_EFLAGS)
                st['jcc'].append((h.insn, addr, b.hex(), g))
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    print(f"[KAR] insn={h.insn:,} ({dt:.0f}s) iz={len(st['iz']):,} jcc={len(st['jcc']):,}")
    # jcc'leri disasm et, tekrarlayan VM dispatch döngülerini ayıkla
    from collections import Counter
    jcc_say = Counter(a for _, a, _, _ in st['jcc'])
    print(f"[KAR] benzersiz jcc adresi: {len(jcc_say)}")
    print("[KAR] EN SIK 15 jcc (VM dispatch döngüleri):")
    for a, c in jcc_say.most_common(15):
        print(f"    0x{a:08x} ×{c}")
    # SON 40 jcc — karar anına en yakın dallanmalar
    print("[KAR] SON 40 jcc (karar zinciri):")
    for n, a, b, g in st['jcc'][-40:]:
        try:
            i = next(md.disasm(bytes.fromhex(b), a))
            ds = f"{i.mnemonic} {i.op_str}"
        except Exception:
            ds = '?'
        print(f"    #{n:,} 0x{a:08x} {ds:<36} EAX={g['EAX']:08x} EBX={g['EBX']:08x} "
              f"ECX={g['ECX']:08x} EDX={g['EDX']:08x} EBP={g['EBP']:08x} EFL={g['EFL']:08x}")

    with open(os.path.join(OUTDIR, 'karar_iz.json'), 'w') as f:
        json.dump(dict(iz=[(n, hex(a), s, b) for n, a, s, b in st['iz']],
                       jcc=[(n, hex(a), bh, {k: hex(v) for k, v in g.items()}) for n, a, bh, g in st['jcc']]), f)
    print(f"[KAR] → {OUTDIR}/karar_iz.json")

if __name__ == '__main__':
    main()
