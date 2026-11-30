#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V371c — HEAVEN'S GATE v2: hook-içi yönlendirme + segment-yazma atlama
==========================================================================
Mimari:
  - ljmp 0x33:t  (EA .. .. 33 00)  → 64-bit instance koş → retf → EIP=t (dış koşu sürer)
  - mov sreg, r/m (8E /r)          → ATLA (flat model, semantik no-op)
  - çoklu geçiş destekli
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_MODE_64
from v369_gercek_dunya import KHarnessReal

DLL    = os.environ.get('V371_DLL', '/home/z/my-project/work/binaries/metin2-mobware-v3.dll')
OUTDIR = '/home/z/my-project/work/v371'
md32 = Cs(CS_ARCH_X86, CS_MODE_32)
md64 = Cs(CS_ARCH_X86, CS_MODE_64)

def bolgeler_sabit(harness):
    return [
        (0x0, 0x3000), (0x200000, 0x100000), (0x400000, 0x100000),
        (0x0F000000, 0x10000), (0x10000000, (harness.pe.size_image + 0xFFF) & ~0xFFF),
        (0x7FFDE000, 0x10000),
    ]

def str_oku(uc, p, n=160):
    try:
        b = bytes(uc.mem_read(p, n))
    except Exception:
        return None
    if len(b) >= 4 and b[1] == 0 and b[3] == 0:
        out = []
        for i in range(0, len(b) - 1, 2):
            w = b[i] | (b[i+1] << 8)
            if w == 0:
                break
            out.append(chr(w))
        return ''.join(out)
    return b.split(b'\0')[0].decode('latin1', errors='replace')

def kopru(uc32, harness, target64, g):
    """ljmp 0x33:target64 — 64-bit koş, retf ile geri, EIP'yi yönlendir."""
    g32 = {r: uc32.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
           for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP','ESP']}
    efl = uc32.reg_read(UC_X86_REG_EFLAGS)
    print(f"[HG{g}] geçiş: ESP=0x{g32['ESP']:08x} EAX=0x{g32['EAX']:08x} → 0x{target64:08x}", flush=True)

    uc64 = Uc(UC_ARCH_X86, UC_MODE_64)
    blg = bolgeler_sabit(harness) + [(b, 0x40000) for b in harness.mod_registry.values()]
    for base, size in blg:
        try:
            data = bytes(uc32.mem_read(base, size))
            uc64.mem_map(base, size)
            uc64.mem_write(base, data)
        except Exception:
            pass

    gz = dict(insn=0, retf_rip=None, retf_rsp=None, efl=None, regs={}, ring=[], invalid=[],
              ctx={})
    def c64(uc, addr, size, ud):
        gz['insn'] += 1
        gz['ring'].append((gz['insn'], addr))
        if len(gz['ring']) > 40:
            gz['ring'].pop(0)
        try:
            b = bytes(uc.mem_read(addr, 2))
        except Exception:
            return
        if b == b'\x0f\x31':   # rdtsc — sentetik, 32-bit tarafla tutarlı
            _carpan = 0.75 if os.environ.get('V370_TSC') == 'fast' else 4
            tsc = 0x1000 + int((harness.insn + gz['insn']) * _carpan)
            uc.reg_write(UC_X86_REG_RAX, tsc & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RDX, (tsc >> 32) & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, addr + 2)
            return
        if b[0] == 0xCB or b[0] == 0xCA:
            sp = uc.reg_read(UC_X86_REG_RSP)
            try:
                fr = struct.unpack('<QQ', bytes(uc.mem_read(sp, 16)))
            except Exception:
                fr = (0, 0)
            gz['retf_rip'] = fr[0] & 0xFFFFFFFF
            gz['retf_rsp'] = sp + 16
            gz['efl'] = uc.reg_read(UC_X86_REG_EFLAGS)
            for r in ['RAX','RBX','RCX','RDX','RSI','RDI','RBP']:
                gz['regs'][r] = uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
            print(f"[HG{g}] RETF @0x{addr:08x} → 0x{gz['retf_rip']:08x} ({gz['insn']:,} talimat)", flush=True)
            uc.emu_stop()
    uc64.hook_add(UC_HOOK_CODE, c64)
    def r64(uc, access, address, size, value, ud):
        if 0x2f6f00 <= address <= 0x2f7fff and address not in gz['ctx']:
            try:
                gz['ctx'][address] = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                pass
        return True
    uc64.hook_add(UC_HOOK_MEM_READ, r64)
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
    try:
        uc64.emu_start(target64, 0, 0, 200_000_000)
    except UcError as e:
        print(f"[HG{g}] 64-bit HATA: {e} @RIP 0x{uc64.reg_read(UC_X86_REG_RIP):x} ({gz['insn']:,} talimat)", flush=True)
        for n, a in gz['ring'][-12:]:
            try:
                i = next(md64.disasm(bytes(uc64.mem_read(a, 12)), a))
                print(f"    #{n:,} {a:08x}: {i.mnemonic} {i.op_str}")
            except Exception:
                print(f"    #{n:,} {a:08x}: ?")
        harness.log.append(f"[HG{g}] 64-bit hata: {e}")
        return False

    if gz['retf_rip'] is None:
        print(f"[HG{g}] retf YOK ({gz['insn']:,} talimat, {time.time()-t0:.0f}s)", flush=True)
        return False

    # geri aktar
    for base, size in blg:
        try:
            uc32.mem_write(base, bytes(uc64.mem_read(base, size)))
        except Exception:
            pass
    for k64, k32 in [('RAX','EAX'),('RBX','EBX'),('RCX','ECX'),('RDX','EDX'),
                     ('RSI','ESI'),('RDI','EDI'),('RBP','EBP')]:
        uc32.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k32}'),
                       gz['regs'][k64] & 0xFFFFFFFF)
    _adj = int(os.environ.get('HG_ESP_ADJ', '0'), 0)
    uc32.reg_write(UC_X86_REG_ESP, (gz['retf_rsp'] + _adj) & 0xFFFFFFFF)
    if gz['efl'] is not None:
        uc32.reg_write(UC_X86_REG_EFLAGS, gz['efl'])
    uc32.reg_write(UC_X86_REG_EIP, gz['retf_rip'])
    harness.insn += gz['insn']
    # bağlam yorumlaması
    ctx_int = {}
    for a, v in gz['ctx'].items():
        if 0x77C00000 <= v < 0x77C40000: t = f'ntdll+0x{v-0x77C00000:x}'
        elif 0x77800000 <= v < 0x77840000: t = f'kernel32+0x{v-0x77800000:x}'
        elif 0x77A00000 <= v < 0x77A40000: t = f'user32+0x{v-0x77A00000:x}'
        elif 0x75200000 <= v < 0x77E40000: t = f'modül({v>>24:02x})+0x{v & 0xFFFFFF:x}'
        elif 0x10000000 <= v < 0x10C01000: t = f'img+0x{v-0x10000000:x}'
        elif 0x200000 <= v < 0x300000: t = f'stack0x{v:x}'
        elif 0x400000 <= v < 0x500000: t = 'heap'
        elif v < 0x10000: t = f'sayı({v})'
        else: t = '?'
        ctx_int[a] = (v, t)
    öz = {a: (v, t) for a, (v, t) in ctx_int.items() if t != '?'}
    print(f"[HG{g}] bağlam slotları: {len(gz['ctx'])} (özdeşleşen {len(öz)}):", flush=True)
    for a, (v, t) in sorted(öz.items())[:40]:
        print(f"    [0x{a:08x}] = 0x{v:08x}  {t}", flush=True)
    import json as _j2
    _j2.dump({hex(a): [hex(v), t] for a, (v, t) in ctx_int.items()},
             open(f'/home/z/my-project/work/v371/hg{g}_baglam.json', 'w'), indent=1)
    print(f"[HG{g}] geri: EIP=0x{gz['retf_rip']:08x} ESP=0x{(gz['retf_rsp'] + _adj) & 0xFFFFFFFF:08x} "
          f"EAX=0x{gz['regs']['RAX'] & 0xFFFFFFFF:08x} ({time.time()-t0:.1f}s)", flush=True)
    return True

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.environ.setdefault('V370_BUILD', '7601')
    print(f"[HG] BUILD={os.environ.get('V370_BUILD')} — Win7 yolu", flush=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(gecis=0, atlanan_seg=0, sec_writes={})
    orig_disp = h._dispatch_api
    iz = dict(aktif=False, okuma={}, yazma={}, ilk=[], karar=[], ring=[], iat_okuma=[], halka=[],
              nt_son=[], nt_aktif=False)
    def on_rd(uc, access, address, size, value, ud):
        if h.insn > 140_290_000 and 0x77C00000 <= address < 0x77C40000 and len(iz['nt_son']) < 600:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                v = -1
            iz['nt_son'].append((h.insn, address, size, v))
        if 0x105cd000 <= address < 0x105cd0c0 and len(iz['iat_okuma']) < 40:
            iz['iat_okuma'].append((h.insn, address))
        if iz['aktif']:
            iz['okuma'][address & ~0xFFF] = iz['okuma'].get(address & ~0xFFF, 0) + 1
            if len(iz['ilk']) < 400:
                iz['ilk'].append((h.insn, address, size))
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_rd)
    # V371 karar-penceresi: cmp-sabit + nadir jcc yakala
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32 as _M32
    _md = Cs(CS_ARCH_X86, _M32)
    def karar_cb(uc, addr, size, ud):
        if 123_150_000 <= h.insn <= 125_600_000:
            try:
                b = bytes(uc.mem_read(addr, min(size, 8)))
            except Exception:
                return
            if len(b) >= 2 and (0x70 <= b[0] <= 0x7F or (b[0] == 0x0F and 0x80 <= b[1] <= 0x8F)):
                g = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
                     for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP']}
                g['EFL'] = uc.reg_read(UC_X86_REG_EFLAGS)
                iz['karar'].append((h.insn, addr, b.hex(), g))
            elif len(b) >= 2 and b[0] == 0x3D or (b[0] in (0x81, 0x83)):
                try:
                    i2 = next(_md.disasm(bytes(uc.mem_read(addr, 12)), addr))
                    if i2.mnemonic in ('cmp', 'test') and (',' in i2.op_str and '0x' in i2.op_str.split(', ')[-1]):
                        g = {r: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
                             for r in ['EAX','EBX','ECX','EDX','ESI','EDI','EBP']}
                        g['EFL'] = uc.reg_read(UC_X86_REG_EFLAGS)
                        iz['karar'].append((h.insn, addr, bytes(uc.mem_read(addr, 12)).hex(), g))
                except Exception:
                    pass
    h.uc.hook_add(UC_HOOK_CODE, karar_cb)
    def on_wr(uc, access, address, size, value, ud):
        if iz['aktif']:
            iz['yazma'][address & ~0xFFF] = iz['yazma'].get(address & ~0xFFF, 0) + 1
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_wr)
    def disp_log(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and ent[0].lower() in ('getmodulehandlea', 'loadlibrarya', 'getprocaddress', 'getmodulefilenamew'):
            import struct as _s3
            esp = uc.reg_read(UC_X86_REG_ESP)
            argc = ent[1]
            a = [_s3.unpack('<I', uc.mem_read(esp+4+i*4, 4))[0] for i in range(min(argc, 4))]
            ad = a[0] if ent[0].lower() != 'getprocaddress' else (a[1] if len(a) > 1 else 0)
            nm = str_oku(uc, ad) if ad else ''
            print(f"[API] {ent[0]}({nm!r}) @{h.insn:,}", flush=True)
        if ent and 'messagebox' in ent[0].lower():
            esp = uc.reg_read(UC_X86_REG_ESP)
            import struct as _s2
            a = [_s2.unpack('<I', uc.mem_read(esp+4+i*4, 4))[0] for i in range(4)]
            print(f"[HG] *** MessageBoxW: text={str_oku(uc, a[1])!r} caption={str_oku(uc, a[2])!r} ***", flush=True)
        return orig_disp(uc, addr)
    h._dispatch_api = disp_log
    BASE_ = 0x10000000
    SECS_ = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
             ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
             ('.retard1', 0x550000, 0xc01000)]
    def on_w(uc, access, address, size, value, ud):
        if BASE_ <= address < BASE_ + 0xc01000:
            r = address - BASE_
            for n, lo, hi in SECS_:
                if lo <= r < hi:
                    d = st['sec_writes'].setdefault(n, [0, set()])
                    d[0] += size
                    d[1].add(address & ~0xFFF)
                    break
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
    orig = h._on_code
    def cb(uc, addr, size, ud):
        iz['halka'].append((h.insn, addr))
        if len(iz['halka']) > 50:
            iz['halka'].pop(0)
        if h.insn > 100_000_000:
            try:
                b = uc.mem_read(addr, 7)
            except Exception:
                return orig(uc, addr, size, ud)
            # ljmp 0x33:imm32 (EA xx xx xx xx 33 00)
            if b[0] == 0xEA and b[5] == 0x33 and b[6] == 0x00:
                tgt = struct.unpack('<I', bytes(b[1:5]))[0]
                st['gecis'] += 1
                if not kopru(uc, h, tgt, st['gecis']):
                    uc.emu_stop()
                if st['gecis'] >= 6:
                    iz['aktif'] = True
                    print(f"[İZ] kapı-6 sonrası izleme AÇIK @insn {h.insn:,}", flush=True)
                return
            # mov sreg, r/m (8E /r) — flat modelde no-op, ATLA (66/67/F0 önekli dahil)
            if b[0] == 0x8E or (len(b) > 1 and b[0] in (0x66, 0x67, 0xF0) and b[1] == 0x8E):
                try:
                    insn = next(md32.disasm(bytes(uc.mem_read(addr, 15)), addr))
                    uc.reg_write(UC_X86_REG_EIP, addr + insn.size)
                    st['atlanan_seg'] += 1
                    return
                except Exception:
                    pass
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=300_000_000)
    print(f"\n[HG] bitti: insn={h.insn:,} ({time.time()-t0:.0f}s) crash={h.crash} "
          f"geçiş={st['gecis']} atlanan-seg={st['atlanan_seg']}")
    # çökme anındaki RUNTIME baytları
    if h.crash and 'EIP' in str(h.crash):
        try:
            ceip = int(str(h.crash).split('EIP ')[1].split(' ')[0], 16)
            rb = bytes(h.uc.mem_read(ceip - 16, 48))
            print(f"[HG] çökme çevresi RUNTIME baytlar (0x{ceip-16:08x}):")
            for i in md32.disasm(rb, ceip - 16):
                mk = " <<< ÇÖKME" if i.address == ceip else ""
                print(f"    {i.address:08x}: {i.mnemonic} {i.op_str}{mk}")
        except Exception as e:
            print(f"[HG] bayt okunamadı: {e}")
    print(f"[HG] son API'ler: {[f'{d}!{f}' for f,d,a,r in h.api_log[-15:]]}")
    print(f"[HG] EAX (DllMain dönüş) = 0x{h.uc.reg_read(UC_X86_REG_EAX):08x}")
    print(f"[HG] BÖLÜM YAZMALARI: { {k: (v[0], len(v[1])) for k, v in st['sec_writes'].items()} }")
    if True:
        print(f"[İZ] kapı-sonrası okuma sayfa (en sık 25):")
        for pg, c in sorted(iz['okuma'].items(), key=lambda kv: -kv[1])[:25]:
            sec = ('img' if 0x10000000 <= pg < 0x10c01000 else
                   'stack' if 0x200000 <= pg < 0x300000 else 'heap' if 0x400000 <= pg < 0x500000 else
                   'mod' if 0x75000000 <= pg < 0x78000000 else 'diger')
            print(f"    0x{pg:08x} {c:>9,} {sec}")
        print(f"[İZ] kapı-sonrası YAZMA sayfa: {[(hex(k), v) for k, v in sorted(iz['yazma'].items(), key=lambda kv: -kv[1])[:12]]}")
        print(f"[KARAR] pencerede {len(iz['karar'])} cmp/jcc kaydı")
        if iz['nt_son']:
            # ntdll yürüyüşünü isimlere dönüştür
            isimler, cur = [], []
            for n, a, sz, v in iz['nt_son']:
                if sz == 1 and 32 <= (v & 0xFF) < 127:
                    cur.append(chr(v & 0xFF))
                else:
                    if cur:
                        isimler.append(''.join(cur)); cur = []
                    rel = a - 0x77C00000
                    if sz == 4 and 0x1100 <= rel < 0x2000:
                        pass  # tablo girdisi
            if cur: isimler.append(''.join(cur))
            print(f"[NT-SON] ntdll okuma: {len(iz['nt_son'])}, okunan isimler: {isimler}")
            tablo = [(n, hex(a), v) for n, a, sz, v in iz['nt_son'] if sz == 4 and 0x1000 <= a - 0x77C00000 < 0x2100]
            print(f"[NT-SON] tablo okumaları (ilk 25): {tablo[:25]}")
        print(f"[İAT] IAT sayfası okumaları ({len(iz['iat_okuma'])}): {[(f'#{n:,}', hex(a)) for n, a in iz['iat_okuma'][:20]]}")
        if len(iz['halka']) > 10:
            print(f"[SON-TALİMAT] son 16 (çökme olmasa da):")
            from capstone import Cs as _C2, CS_ARCH_X86 as _A2, CS_MODE_32 as _M2
            _m2 = _C2(_A2, _M2)
            for n, a in iz['halka'][-16:]:
                try:
                    i4 = next(_m2.disasm(bytes(h.uc.mem_read(a, 12)), a))
                    print(f"    #{n:,} {a:08x}: {i4.mnemonic} {i4.op_str}")
                except Exception:
                    print(f"    #{n:,} {a:08x}: ?")
        if False:
            print(f"[ÇÖKME] son 20 talimat:")
            from capstone import Cs as _C2, CS_ARCH_X86 as _A2, CS_MODE_32 as _M2
            _m2 = _C2(_A2, _M2)
            for n, a in iz['halka'][-20:]:
                try:
                    i4 = next(_m2.disasm(bytes(h.uc.mem_read(a, 12)), a))
                    print(f"    #{n:,} {a:08x}: {i4.mnemonic} {i4.op_str}")
                except Exception:
                    print(f"    #{n:,} {a:08x}: ?")
        from collections import Counter as _C
        jc = _C(x[1] for x in iz['karar'])
        nadir = [x for x in iz['karar'] if jc[x[1]] <= 3]
        print(f"[KARAR] nadir (<=3) dal sayısı: {len(nadir)} — SON 25:")
        for n, a, bh, g in nadir[-25:]:
            try:
                i3 = next(_md.disasm(bytes.fromhex(bh), a))
                ds = f"{i3.mnemonic} {i3.op_str}"
            except Exception:
                ds = '?'
            print(f"    #{n:,} 0x{a:08x} {ds:<34} EAX={g['EAX']:08x} EBX={g['EBX']:08x} ECX={g['ECX']:08x} EFL={g['EFL']:08x}")
        import json as _j
        _j.dump(dict(karar=[(n, hex(a), bh, {k: hex(v) for k, v in g.items()}) for n, a, bh, g in iz['karar'][-3000:]],
                     okuma={hex(k): v for k, v in iz['okuma'].items()},
                     yazma={hex(k): v for k, v in iz['yazma'].items()},
                     ilk=[(n, hex(a), s2) for n, a, s2 in iz['ilk']]),
                open('/home/z/my-project/work/v371/kapi_sonrasi_okuma.json', 'w'), indent=1)
    # RET-MAGIC kontrolü
    rm = [l for l in h.log if 'RET-MAGIC' in l]
    print(f"[HG] DllMain dönüşü (MAGIC_RET): {'EVET — ' + rm[0] if rm else 'HAYIR'}")
    # imaj farkı: runtime .retard* vs dosya içeriği
    import struct as _st2
    dll = open(DLL.replace('cozulen/',''), 'rb').read()
    try:
        unpacked = open(os.environ.get('V371_UNPACKED', '/home/z/my-project/work/binaries/cozulen/metin2-mobware-v3.UNPACKED.dll'),'rb').read()
    except Exception:
        unpacked = None
    pe = _st2.unpack_from('<I', unpacked, 0x3c)[0]
    nsec = _st2.unpack_from('<H', unpacked, pe+6)[0]
    opt = _st2.unpack_from('<H', unpacked, pe+20)[0]
    stb = pe + 24 + opt
    print("[HG] İMAJ FARKI (runtime vs dosya):")
    for i in range(nsec):
        o = stb + i*40
        name = unpacked[o:o+8].rstrip(b'\0').decode(errors='replace')
        vsz, va, rsz, raw = _st2.unpack_from('<IIII', unpacked, o+8)
        try:
            rt = bytes(h.uc.mem_read(BASE_+va, min(vsz, 0x400000)))
            dos = unpacked[raw:raw+len(rt)]
            fark = sum(1 for a, b in zip(rt, dos) if a != b)
            print(f"    {name:<10} fark={fark:,} / {len(rt):,} bayt ({'DEĞİŞTİ!' if fark else 'aynı'})")
        except Exception as e:
            print(f"    {name:<10} okunamadı: {e}")
    # alloc bölgelerini hasat et
    try:
        man = h.dump_regions('/home/z/my-project/work/v371/hasat_win7')
        print(f"[HG] hasat: {len(man)} bölge → work/v371/hasat_win7/")
    except Exception as e:
        print(f"[HG] hasat hatası: {e}")
    with open(os.path.join(OUTDIR, 'v371c_sonuc.json'), 'w') as f:
        json.dump(dict(insn=h.insn, crash=str(h.crash), gecis=st['gecis'],
                       atlanan_seg=st['atlanan_seg'],
                       apis=[[f, d, [hex(a) for a in args], hex(r)] for f, d, args, r in h.api_log[-40:]],
                       eax=hex(h.uc.reg_read(UC_X86_REG_EAX))), f, indent=1)

if __name__ == '__main__':
    main()
