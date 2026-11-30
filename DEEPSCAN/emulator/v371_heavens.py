#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V371 — HEAVEN'S GATE KÖPRÜSÜ (WoW64 gerçek-dünya emülasyonu) — temiz sürüm
==========================================================================
Win7 yolu 0x10bb7f64'te `ljmp 0x33:0x105617b0` → 64-bit mod.
Köprü: 32-bit durum → 64-bit instance (bellek kopyası) → koşu → retf → geri.
Bu sürüm GÖZLEMSEL: 64-bit tarafın ne yaptığını raporlar.
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v371'
LJMP_ADDR = 0x10bb7f64
TARGET64 = 0x105617b0
md64 = Cs(CS_ARCH_X86, CS_MODE_64)

BOLGELER_SABIT = [
    (0x0, 0x3000), (0x200000, 0x100000), (0x400000, 0x100000),
    (0x0F000000, 0x10000), (0x10000000, 0xC01000),
    (0x7FFDE000, 0x10000), (0x7FFE0000, 0x1000),
]

def gate_gecis(uc32, harness):
    g32 = {r: uc32.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
           for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP']}
    efl = uc32.reg_read(UC_X86_REG_EFLAGS)
    esp = g32['ESP']
    frame = struct.unpack('<II', uc32.mem_read(esp, 8))
    print(f"[HG] 32-bit: ESP=0x{esp:08x} frame=(ret=0x{frame[0]:08x}, cs=0x{frame[1]:04x}) EAX=0x{g32['EAX']:08x}", flush=True)

    uc64 = Uc(UC_ARCH_X86, UC_MODE_64)
    blg = list(BOLGELER_SABIT) + [(b, 0x40000) for b in harness.mod_registry.values()]
    for base, size in blg:
        try:
            data = bytes(uc32.mem_read(base, size))
            uc64.mem_map(base, size)
            uc64.mem_write(base, data)
        except Exception as e:
            print(f"[HG] bölge 0x{base:08x}+0x{size:x} aktarılamadı: {e}")

    gz = dict(okuma={}, yazma={}, ring=[], insn=0, retf=None, invalid=[])
    def c64(uc, addr, size, ud):
        gz['insn'] += 1
        gz['ring'].append((gz['insn'], addr))
        if len(gz['ring']) > 60:
            gz['ring'].pop(0)
        try:
            b = bytes(uc.mem_read(addr, 2))
        except Exception:
            return
        if b[0] in (0xCA, 0xCB):
            gz['retf'] = (gz['insn'], addr)
            sp = uc.reg_read(UC_X86_REG_RSP)
            import struct as _s
            fr = _s.unpack('<QQ', uc.mem_read(sp, 16))
            print(f"[HG] FAR-RETURN @0x{addr:08x} → 0x{fr[0]:x} (cs=0x{fr[1]:x})", flush=True)
            uc.emu_stop()
    uc64.hook_add(UC_HOOK_CODE, c64)
    def r64(uc, access, address, size, value, ud):
        gz['okuma'][address & ~0xFFF] = gz['okuma'].get(address & ~0xFFF, 0) + 1
        return True
    uc64.hook_add(UC_HOOK_MEM_READ, r64)
    def w64(uc, access, address, size, value, ud):
        gz['yazma'][address & ~0xFFF] = gz['yazma'].get(address & ~0xFFF, 0) + 1
        return True
    uc64.hook_add(UC_HOOK_MEM_WRITE, w64)
    def inv64(uc, access, address, size, value, ud):
        if len(gz['invalid']) < 20:
            gz['invalid'].append((access, address, size, uc.reg_read(UC_X86_REG_RIP)))
        return False
    uc64.hook_add(UC_HOOK_MEM_INVALID, inv64)

    m32_64 = dict(EAX='RAX', EBX='RBX', ECX='RCX', EDX='RDX', ESI='RSI', EDI='RDI', EBP='RBP', ESP='RSP')
    for k32, k64 in m32_64.items():
        uc64.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k64}'), g32[k32])
    uc64.reg_write(UC_X86_REG_EFLAGS, efl)

    print(f"[HG] 64-bit koşu: RIP=0x{TARGET64:x}", flush=True)
    t0 = time.time()
    try:
        uc64.emu_start(TARGET64, 0, 0, 80_000_000)
    except UcError as e:
        print(f"[HG] 64-bit hata: {e} @RIP 0x{uc64.reg_read(UC_X86_REG_RIP):x}", flush=True)
    dt = time.time() - t0
    print(f"[HG] 64-bit bitti: {gz['insn']:,} talimat ({dt:.0f}s) RIP=0x{uc64.reg_read(UC_X86_REG_RIP):x} retf={gz['retf']}", flush=True)
    print(f"[HG] okunan sayfalar: {[(hex(k),v) for k,v in sorted(gz['okuma'].items(), key=lambda kv:-kv[1])[:15]]}", flush=True)
    print(f"[HG] yazılan sayfalar: {[(hex(k),v) for k,v in sorted(gz['yazma'].items(), key=lambda kv:-kv[1])[:10]]}", flush=True)
    print(f"[HG] invalid: {[(t,hex(a),s,hex(r)) for t,a,s,r in gz['invalid'][:8]]}", flush=True)
    print("[HG] 64-bit SON 25 talimat:")
    for n, a in gz['ring'][-25:]:
        try:
            i = next(md64.disasm(bytes(uc64.mem_read(a, 12)), a))
            print(f"    #{n:,} {a:08x}: {i.mnemonic} {i.op_str}")
        except Exception:
            print(f"    #{n:,} {a:08x}: ?")
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, 'heavens_iz.json'), 'w') as f:
        json.dump(dict(insn64=gz['insn'], retf=gz['retf'],
                       okuma={hex(k): v for k, v in gz['okuma'].items()},
                       yazma={hex(k): v for k, v in gz['yazma'].items()},
                       invalid=[(t, hex(a), s, hex(r)) for t, a, s, r in gz['invalid']],
                       ring=[[n, hex(a)] for n, a in gz['ring']],
                       frame=[hex(frame[0]), hex(frame[1])]), f, indent=1)
    # 32-bit tarafı da DURDUR (bu koşu gözlemsel — devam ettirmiyoruz)
    uc32.emu_stop()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.environ.setdefault('V370_BUILD', '7601')
    print(f"[HG] BUILD={os.environ.get('V370_BUILD')} — Win7 yolu", flush=True)
    h = KHarnessReal(DLL, verbose=False)
    orig = h._on_code
    def cb(uc, addr, size, ud):
        if addr == LJMP_ADDR and h.insn > 119_000_000:
            print(f"[HG] ljmp 0x33 @insn {h.insn:,}", flush=True)
            gate_gecis(uc, h)
            return
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    print(f"\n[HG] bitti: insn={h.insn:,} ({time.time()-t0:.0f}s) crash={h.crash}")

if __name__ == '__main__':
    main()
