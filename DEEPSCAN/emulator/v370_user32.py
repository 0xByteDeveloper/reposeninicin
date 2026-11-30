#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V370 — USER32 EXPORT YÜRÜYÜŞÜ: loader hangi API'yi arıyor?
================================================================
V370 bulgusu: UOI_FLAGS düzeltmesiyle "error 3" aşıldı; loader artık
LoadLibraryA("user32.dll") → export hash-yürüyüşü → bulamayınca FreeLibrary
+ sessiz çıkış yapıyor. Bu koşu:
  - user32 fake modülündeki (0x77A00000+) OKUMALARI kaydeder
  - export İSİM baytlarını biriktirip okunan isim sırasını çıkarır
  - yürüyüş nerede DURDU? (buldu mu, tabloyu mu bitirdi?)
  - tüm API çağrıları + argümanlar + bitiş durumu
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v370'
U32_LO, U32_HI = 0x77A00000, 0x77A40000

def str_oku(uc, p, n=160):
    """UTF-16 ve ANSI: önce UTF-16 tespiti, sonra \0\a göre kes."""
    try:
        b = bytes(uc.mem_read(p, n))
    except Exception:
        return None
    if len(b) >= 4 and b[1] == 0 and b[3] == 0:
        # geniş string: \0\0 (wchar 0) sonuna kadar tara
        out = []
        for i in range(0, len(b) - 1, 2):
            w = b[i] | (b[i+1] << 8)
            if w == 0:
                break
            out.append(chr(w))
        return ''.join(out)
    return b.split(b'\0')[0].decode('latin1', errors='replace')

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    st = dict(log=[], u32_okuma=0, name_bytes={}, sirali=[], aktif_isim=[], son_isim_adimi=0)

    def on_read(uc, access, address, size, value, ud):
        if U32_LO <= address < U32_HI:
            st['u32_okuma'] += 1
            try:
                val = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                val = -1
            st['name_bytes'][address] = val
            if size == 1:
                st['aktif_isim'].append((address, val))
                if val == 0:
                    s = bytes(v for _, v in st['aktif_isim'][:-1])
                    if s:
                        st['sirali'].append((h.insn, s.decode('latin1', errors='replace')))
                    st['aktif_isim'] = []
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_read)

    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            argc = ent[1]
            args = [struct.unpack('<I', uc.mem_read(esp + 4 + i*4, 4))[0] for i in range(min(argc, 8))]
            e = dict(insn=h.insn, api=ent[0], dll=ent[3] if len(ent) > 3 else '?',
                     args=[hex(a) for a in args], ret=hex(ret))
            for idx, a in enumerate(args):
                if 0x00200000 <= a < 0x00500000:
                    s = str_oku(uc, a)
                    if s:
                        e[f'str{idx}'] = s
            st['log'].append(e)
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=130_000_000)
    dt = time.time() - t0

    print(f"[U32] {len(st['log'])} API çağrısı, u32 okuma={st['u32_okuma']:,}, insn={h.insn:,} ({dt:.0f}s)")
    print(f"[U32] crash={h.crash}")
    for i, e in enumerate(st['log']):
        ek = ' '.join(f"{k}={v!r}" for k, v in e.items() if k.startswith('str'))
        print(f"  #{i:3d} insn#{e['insn']:>11,} {e['dll']:<16} {e['api']:<26} {e['args']} {ek}")
    print(f"\n[U32] OKUNAN EXPORT İSİMLERİ ({len(st['sirali'])}):")
    for n, s in st['sirali'][:120]:
        print(f"    #{n:>11,}  {s}")

    out = dict(insn=h.insn, crash=str(h.crash), api=st['log'],
               u32_okuma=st['u32_okuma'], isimler=[(n, s) for n, s in st['sirali']])
    with open(os.path.join(OUTDIR, 'user32_yuruyus.json'), 'w') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"[U32] → {OUTDIR}/user32_yuruyus.json")

if __name__ == '__main__':
    main()
