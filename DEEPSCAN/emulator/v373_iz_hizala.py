#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — İZ HİZALAMA (geriye doğru): baseline vs flip izlerinin sondan
ortak son eki (common suffix) = ortak hata yolu; ayrıldıkları yer = KARAR DALI.
"""
import sys, json
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
D = '/home/z/my-project/work/v373'

def iz_yukle(yol, insn_min=0):
    out = []
    with open(yol) as f:
        for line in f:
            p = line.split()
            if len(p) == 2:
                n = int(p[0])
                if n >= insn_min:
                    out.append((n, int(p[1], 16)))
    return out

def hizala_sondan(a, b, pencere=400000):
    """Sondan geriye ortak EIP dizisi bul (insn farkını tolere et: sadece EIP dizisi)."""
    ea = [e for _, e in a][-pencere:]
    eb = [e for _, e in b][-pencere:]
    i = 0
    while i < len(ea) and i < len(eb) and ea[len(ea) - 1 - i] == eb[len(eb) - 1 - i]:
        i += 1
    return i, ea, eb

def disasm_bolge(kayitlar, dll_secs, dll, etiket, adet=140):
    print(f'\n=== {etiket} (son {adet} talimat, sondan) ===')
    for n, a in kayitlar[-adet:]:
        rva = a - 0x10000000
        off = None
        for lo, hi, fo in dll_secs:
            if lo <= rva < hi:
                off = fo + (rva - lo)
                break
        if off is None:
            print(f'  #{n:,} 0x{a:08x}: (imaj dışı)')
            continue
        try:
            insn = next(md.disasm(dll[off:off + 16], a))
            print(f'  #{n:,} 0x{a:08x}: {insn.mnemonic} {insn.op_str}')
        except StopIteration:
            print(f'  #{n:,} 0x{a:08x}: ?')

def main():
    dll_yol = sys.argv[1]
    base_iz = sys.argv[2]
    flip_iz = sys.argv[3]
    base_min = int(sys.argv[4], 0)
    flip_min = int(sys.argv[5], 0)
    pe = pefile.PE(dll_yol)
    secs = [(s.VirtualAddress, s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData),
             s.PointerToRawData) for s in pe.sections if s.SizeOfRawData]
    dll = open(dll_yol, 'rb').read()

    a = iz_yukle(f'{D}/{base_iz}', base_min)
    b = iz_yukle(f'{D}/{flip_iz}', flip_min)
    print(f'baseline iz: {len(a):,} kayıt (#{a[0][0]:,}..#{a[-1][0]:,})')
    print(f'flip     iz: {len(b):,} kayıt (#{b[0][0]:,}..#{b[-1][0]:,})')

    ort, ea, eb = hizala_sondan(a, b)
    print(f'\nSONDAN ORTAK DİZİ: {ort:,} talimat (ortak hata yolu)')
    if ort == 0:
        print('ortak son ek YOK — sondan EIP\'ler bile farklı!')
        return
    # ayrılma noktaları
    a_idx_ayrisma = len(a) - ort - 1
    b_idx_ayrisma = len(b) - ort - 1
    print(f'baseline ayrılma: kayıt {a_idx_ayrisma:,} @insn#{a[a_idx_ayrisma][0]:,} EIP=0x{a[a_idx_ayrisma][1]:08x}')
    print(f'flip      ayrılma: kayıt {b_idx_ayrisma:,} @insn#{b[b_idx_ayrisma][0]:,} EIP=0x{b[b_idx_ayrisma][1]:08x}')
    print(f'baseline ortak ilk: @insn#{a[a_idx_ayrisma + 1][0]:,} EIP=0x{a[a_idx_ayrisma + 1][1]:08x}')
    print(f'flip      ortak ilk: @insn#{b[b_idx_ayrisma + 1][0]:,} EIP=0x{b[b_idx_ayrisma + 1][1]:08x}')
    # ayrılma ÖNCESİ (her iki izden) — karar bölgesi
    disasm_bolge(a[max(0, a_idx_ayrisma - 120):a_idx_ayrisma + 3], secs, dll, 'BASELINE ayrılma öncesi')
    disasm_bolge(b[max(0, b_idx_ayrisma - 120):b_idx_ayrisma + 3], secs, dll, 'FLIP ayrılma öncesi')

if __name__ == '__main__':
    main()
