#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — İZDEKİ DÖNGÜ DESENLERİ: verilen insn penceresinde tekrarlanan
kısa EIP dizileri (döngüler) bul; her döngü için kod şekli + giriş anı.
Amaç: string-şifre-çözücü döngüyü ve ondan önceki KARAR dalını bulmak.
"""
import sys
from collections import Counter, defaultdict
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
D = '/home/z/my-project/work/v373'

def main():
    dll_yol = sys.argv[1]
    iz_yol = sys.argv[2]
    lo = int(sys.argv[3], 0)
    hi = int(sys.argv[4], 0)
    pe = pefile.PE(dll_yol)
    secs = [(s.VirtualAddress, s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData),
             s.PointerToRawData) for s in pe.sections if s.SizeOfRawData]
    dll = open(dll_yol, 'rb').read()

    def disasm(a, n=1):
        rva = a - 0x10000000
        for l, h, fo in secs:
            if l <= rva < h:
                off = fo + (rva - l)
                try:
                    return [f'{i.mnemonic} {i.op_str}' for i in md.disasm(dll[off:off + 64], a)][:n]
                except StopIteration:
                    return ['?']
        return ['(imaj-dışı)']

    # pencereyi yükle
    iz = []
    with open(f'{D}/{iz_yol}') as f:
        for line in f:
            p = line.split()
            if len(p) == 2:
                n = int(p[0])
                if n > hi:
                    break
                if n >= lo:
                    iz.append((n, int(p[1], 16)))
    print(f'pencere: {len(iz):,} talimat (#{iz[0][0]:,}..#{iz[-1][0]:,})')

    # 2'li geri-dönüş çiftleri: (eip[i] -> eip[i+1]) geriye sıçrama = döngü gövdesi
    # döngü gövdesi = geri sıçrama hedefi..kaynak arası EIP kümesi
    geri = Counter()
    konum = {}
    for i in range(1, len(iz)):
        a, b = iz[i - 1][1], iz[i][1]
        if b < a and a - b < 0x400:      # yakın geriye sıçrama
            geri[(b, a)] += 1
            konum.setdefault((b, a), []).append(iz[i][0])
    print(f'geri-sıçrama çiftleri: {len(geri)} — en sık 12:')
    for (b, a), c in geri.most_common(12):
        print(f'  döngü 0x{b:08x}..0x{a:08x}: {c} iterasyon — ilk @#{konum[(b, a)][0]:,}')

    # her sık döngünün kodunu göster (en sık 5)
    print()
    for (b, a), c in geri.most_common(5):
        print(f'=== DÖNGÜ 0x{b:08x}..0x{a:08x} ({c} iterasyon, ilk @#{konum[(b, a)][0]:,}) ===')
        ad = a - b
        eip = b
        while eip <= a:
            d = disasm(eip)[0]
            # store komutu mu?
            print(f'   0x{eip:08x}: {d}')
            try:
                insn_len = len(list(md.disasm(dll[off_of(secs, eip):off_of(secs, eip) + 16], eip)))
            except Exception:
                insn_len = 1
            eip += max(insn_len, 1) if insn_len else 1
        print()

def off_of(secs, a):
    rva = a - 0x10000000
    for l, h, fo in secs:
        if l <= rva < h:
            return fo + (rva - l)
    return None

if __name__ == '__main__':
    main()
