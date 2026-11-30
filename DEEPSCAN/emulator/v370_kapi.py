#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — KAPI KARŞILAŞTIRMASI YAKALAMA (flip YOK)
==============================================
V369 sonu: 0x1078bc56 flip → WTS gider ama 0x1078bc6e'de SONSUZ DÖNGÜ (ceza);
flip yok → WTS mesajı. İki dal da kötü → kapı CRC-değer-zinciri: bayrak-flip
stratejisi bu kapıda TÜKENDİ. Gerçek saldırı: karşılaştırmanın DEĞERLERİNİ
yakala → beklenen değeri hesaplanan değere YAMA (değer düzeyinde eşitlik).

Bu koşu (flip'siz):
  - 0x1078bc56 (je) anında: tüm GPR + EFLAGS + son 60 talimat (disasm) + kodDump
  - 0x10be9676 (CRC döngü-sonu) anında: GPR dökümü
  - 0x10572d65 / 0x10b74d4c (WTS öncesi son dallar) anında: GPR
  - WTS'te dur.
Çıkarılan kod runtime'da deşifre edilmiş .retard1 içeriğinden okunur → GERÇEK.
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
PENCERE = 119_900_000
YAKALA = {0x1078bc56: 'kapı_je', 0x10be9676: 'crc_dongu_sonu', 0x10b8b808: 'crc_ici',
          0x105a855b: 'crc_ici2', 0x10572d65: 'wts_oncesi_je', 0x10b74d4c: 'wts_oncesi_jne',
          0x1078bc6e: 'ceza_dongu'}
BASE = 0x10000000

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(yakalandi={}, ring=[], gpr={}, insn0=None)

    def gpr_dump(uc, tag):
        regs = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
                for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP']}
        regs['EFLAGS'] = uc.reg_read(UC_X86_REG_EFLAGS)
        esp = regs['ESP']
        try:
            regs['stack'] = [struct.unpack('<I', uc.mem_read(esp+i*4,4))[0] for i in range(16)]
        except Exception:
            regs['stack'] = []
        st['gpr'][tag] = regs
        return regs

    def kod_dump(uc, addr, n_once=0x40, n_sonra=0x40):
        try:
            once = bytes(uc.mem_read(addr-n_once, n_once))
            sonra = bytes(uc.mem_read(addr, n_sonra))
        except Exception:
            return None
        satirlar = []
        for i in md.disasm(sonra, addr):
            satirlar.append(f"{i.address:08x}: {i.mnemonic} {i.op_str}")
        return dict(once_hex=once.hex(), sonra_disasm=satirlar)

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if h.insn > PENCERE:
            st['ring'].append((h.insn, addr))
            if len(st['ring']) > 80:
                st['ring'].pop(0)
            if addr in YAKALA and addr not in st['yakalandi']:
                tag = YAKALA[addr]
                st['yakalandi'][addr] = h.insn
                g = gpr_dump(uc, tag)
                st[f'kod_{tag}'] = kod_dump(uc, addr)
                print(f"[YAK] {tag} @0x{addr:08x} insn#{h.insn:,} EAX={g['EAX']:08x} EBX={g['EBX']:08x} "
                      f"ECX={g['ECX']:08x} EDX={g['EDX']:08x} ESI={g['ESI']:08x} EDI={g['EDI']:08x} "
                      f"EBP={g['EBP']:08x} EFL={g['EFLAGS']:08x}", flush=True)
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'wtssendmessage' in ent[0].lower():
            st['wts_insn'] = h.insn
            uc.emu_stop()
            return
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    dt = time.time() - t0

    # ring'i disasm et (kapı öncesi gerçek talimat akışı)
    ring_dis = []
    for n, a in st['ring']:
        try:
            i = next(md.disasm(bytes(h.uc.mem_read(a, 12)), a))
            ring_dis.append([n, f"{a:08x}", i.mnemonic, i.op_str])
        except Exception:
            ring_dis.append([n, f"{a:08x}", '?', ''])

    print(f"\n[KAP] insn={h.insn:,} ({dt:.0f}s) WTS={st.get('wts_insn')} yakalanan={list(st['yakalandi'].values())}")
    for tag in ['crc_dongu_sonu', 'crc_ici', 'crc_ici2', 'kapı_je', 'wts_oncesi_je', 'wts_oncesi_jne']:
        g = st['gpr'].get(tag)
        if g:
            print(f"[KAP] {tag}: " + " ".join(f"{k}={v:08x}" for k,v in g.items() if k in
                  ('EAX','EBX','ECX','EDX','ESI','EDI','EBP')) + f" EFL={g['EFLAGS']:08x}")
    kd = st.get('kod_kapı_je')
    if kd:
        print("[KAP] 0x1078bc56 çevresi (runtime deşifre):")
        for s in kd['sonra_disasm'][:16]:
            print("   ", s)
    kd2 = st.get('kod_ceza_dongu')
    if kd2:
        print("[KAP] 0x1078bc6e (ceza döngüsü) kodu:")
        for s in kd2['sonra_disasm'][:8]:
            print("   ", s)

    out = dict(insn=h.insn, wts=st.get('wts_insn'), yakalanan={hex(k): v for k,v in st['yakalandi'].items()},
               gpr={k: {kk: (hex(vv) if isinstance(vv,int) else vv) for kk,vv in g.items()} for k,g in st['gpr'].items()},
               kod={t[4:]: st[f'kod_{t}'] for t in st if t.startswith('kod_')},
               ring_dis=ring_dis[-60:])
    with open(os.path.join(OUTDIR, 'kapi_yakalama.json'), 'w') as f:
        json.dump(out, f, indent=1, default=str)
    print(f"[KAP] → {OUTDIR}/kapi_yakalama.json")

if __name__ == '__main__':
    main()
