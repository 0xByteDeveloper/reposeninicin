#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V371b — HEAVEN'S GATE TAM KÖPRÜ (çift yönlü, çoklu geçiş)
==========================================================================
ljmp 0x33 → 64-bit instance (bellek kopyası, sentetik TSC dahil) → koşu →
retf yakala → bellek+yazmaçları GERİ aktar → 32-bit koşu 0x1074e9be'den sürer.
Win7 yolunun tamamını koşmayı hedefler.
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
md64 = Cs(CS_ARCH_X86, CS_MODE_64)

BOLGELER_SABIT = [
    (0x0, 0x3000), (0x200000, 0x100000), (0x400000, 0x100000),
    (0x0F000000, 0x10000), (0x10000000, 0xC01000),
    (0x7FFDE000, 0x10000),
]

def gate_gecis(uc32, harness, ctx):
    g32 = {r: uc32.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
           for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP']}
    efl = uc32.reg_read(UC_X86_REG_EFLAGS)
    esp0 = g32['ESP']
    ctx['gecis'] += 1
    g = ctx['gecis']
    print(f"[HG{g}] geçiş: ESP=0x{esp0:08x} EAX=0x{g32['EAX']:08x} EBX=0x{g32['EBX']:08x}", flush=True)

    uc64 = Uc(UC_ARCH_X86, UC_MODE_64)
    blg = list(BOLGELER_SABIT) + [(b, 0x40000) for b in harness.mod_registry.values()]
    for base, size in blg:
        try:
            data = bytes(uc32.mem_read(base, size))
            uc64.mem_map(base, size)
            uc64.mem_write(base, data)
        except Exception:
            pass

    gz = dict(insn=0, retf_rip=None, retf_rsp=None, efl=None,
              regs={}, ring=[], invalid=[])
    def c64(uc, addr, size, ud):
        gz['insn'] += 1
        gz['ring'].append((gz['insn'], addr))
        if len(gz['ring']) > 40:
            gz['ring'].pop(0)
        # sentetik TSC (32-bit tarafla tutarlı: 4 cycle/insn)
        try:
            b = bytes(uc.mem_read(addr, 2))
        except Exception:
            return
        if b == b'\x0f\x31':
            tsc = 0x1000 + (harness.insn + gz['insn']) * 4
            uc.reg_write(UC_X86_REG_RAX, tsc & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RDX, (tsc >> 32) & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, addr + 2)
            return
        if b[0] == 0xCB or b[0] == 0xCA:   # retf
            sp = uc.reg_read(UC_X86_REG_RSP)
            try:
                fr = struct.unpack('<QQ', bytes(uc.mem_read(sp, 16)))
            except Exception:
                fr = (0, 0)
            gz['retf_rip'] = fr[0] & 0xFFFFFFFF
            gz['retf_rsp'] = sp + 16          # retf çerçevesi (16 bayt 64-bit modda)
            gz['efl'] = uc.reg_read(UC_X86_REG_EFLAGS)
            for r in ['RAX','RBX','RCX','RDX','RSI','RDI','RBP','RSP','R8','R9','R10','R11','R12','R13','R14','R15']:
                gz['regs'][r] = uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
            print(f"[HG{g}] RETF @0x{addr:08x} → rip=0x{fr[0]:x} ({gz['insn']:,} talimat)", flush=True)
            uc.emu_stop()
    uc64.hook_add(UC_HOOK_CODE, c64)
    def inv64(uc, access, address, size, value, ud):
        if len(gz['invalid']) < 10:
            gz['invalid'].append((access, address, uc.reg_read(UC_X86_REG_RIP)))
        return False
    uc64.hook_add(UC_HOOK_MEM_INVALID, inv64)

    m32_64 = dict(EAX='RAX', EBX='RBX', ECX='RCX', EDX='RDX', ESI='RSI', EDI='RDI', EBP='RBP', ESP='RSP')
    for k32, k64 in m32_64.items():
        uc64.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k64}'), g32[k32])
    uc64.reg_write(UC_X86_REG_EFLAGS, efl)

    t0 = time.time()
    # ljmp hedefi: talimatın kendi operandından oku (0F 33 yerine opcode EA/FF /5)
    try:
        lj = bytes(uc32.mem_read(LJMP_ADDR, 7))
        # ljmp ptr16:32 = EA xx xx xx xx xx xx → hedef = son 6 bayt
        if lj[0] == 0xEA:
            tgt = struct.unpack('<IH', lj[1:7])[0]   # EA + off32 + sel16
        else:
            tgt = 0x105617b0
    except Exception:
        tgt = 0x105617b0
    try:
        uc64.emu_start(tgt, 0, 0, 200_000_000)
    except UcError as e:
        print(f"[HG{g}] 64-bit hata: {e} @RIP 0x{uc64.reg_read(UC_X86_REG_RIP):x}", flush=True)
        # hata durumunda 32-bit tarafı da durdur — analiz için
        uc32.emu_stop()
        return

    if gz['retf_rip'] is None:
        print(f"[HG{g}] retf YOK — 64-bit taraf bitmedi ({gz['insn']:,} talimat, {time.time()-t0:.0f}s)", flush=True)
        uc32.emu_stop()
        return
    print(f"[HG{g}] 64-bit tamam: {gz['insn']:,} talimat, {time.time()-t0:.0f}s", flush=True)

    # ---- GERİ AKTARIM ----
    for base, size in blg:
        try:
            data = bytes(uc64.mem_read(base, size))
            uc32.mem_write(base, data)
        except Exception:
            pass
    # yazmaçlar (32-bit kes)
    for k64 in ['RAX','RBX','RCX','RDX','RSI','RDI','RBP']:
        k32 = {'RAX':'EAX','RBX':'EBX','RCX':'ECX','RDX':'EDX','RSI':'ESI','RDI':'EDI','RBP':'EBP'}[k64]
        uc32.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k32}'),
                       gz['regs'][k64] & 0xFFFFFFFF)
    uc32.reg_write(UC_X86_REG_ESP, gz['retf_rsp'] & 0xFFFFFFFF)
    uc32.reg_write(UC_X86_REG_EFLAGS, gz['efl'])
    # EIP = retf rip; talimat sayacı ilerletsin
    harness.insn += gz['insn']
    print(f"[HG{g}] geri dönüş: EIP=0x{gz['retf_rip']:08x} ESP=0x{gz['retf_rsp'] & 0xFFFFFFFF:08x} "
          f"EAX=0x{gz['regs']['RAX'] & 0xFFFFFFFF:08x}", flush=True)
    # 32-bit koşuyu retf hedefinden SÜRDÜR
    try:
        uc32.emu_start(gz['retf_rip'], 0x0F000010, 0, 200_000_000 - harness.insn)
    except UcError as e:
        print(f"[HG{g}] dönüş sonrası hata: {e} @EIP 0x{uc32.reg_read(UC_X86_REG_EIP):08x}", flush=True)

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.environ.setdefault('V370_BUILD', '7601')
    print(f"[HG] BUILD={os.environ.get('V370_BUILD')} — Win7 yolu", flush=True)
    h = KHarnessReal(DLL, verbose=False)
    ctx = dict(gecis=0)
    orig = h._on_code
    done = {'v': False}
    def cb(uc, addr, size, ud):
        if addr == LJMP_ADDR and h.insn > 119_000_000 and not done['v']:
            done['v'] = True
            print(f"[HG] ljmp 0x33 @insn {h.insn:,}", flush=True)
            gate_gecis(uc, h, ctx)
            # gate_gecis içte emu_start sürdürdü — dış emu_start'ı bitir
            uc.emu_stop()
            return
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=124_000_000)
    print(f"\n[HG] bitti: insn={h.insn:,} ({time.time()-t0:.0f}s) crash={h.crash}")
    print(f"[HG] son API'ler: {[f'{d}!{f}' for f,d,a,r in h.api_log[-15:]]}")
    print(f"[HG] EAX (DllMain dönüş) = 0x{h.uc.reg_read(UC_X86_REG_EAX):08x}")
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, 'tam_kopru_sonuc.json'), 'w') as f:
        json.dump(dict(insn=h.insn, crash=str(h.crash),
                       apis=[[f, d, [hex(a) for a in args], hex(r)] for f, d, args, r in h.api_log[-30:]],
                       eax=hex(h.uc.reg_read(UC_X86_REG_EAX))), f, indent=1)

if __name__ == '__main__':
    main()
