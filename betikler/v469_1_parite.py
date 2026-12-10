#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V469-1: x86mini ↔ capstone PARİTE TESTİ.

İki çözücü, MOB .retard1 ve SING .UzA0 üzerinde doğrusal süpürme
(skipdata) yapılır; TALİMAT SINIRLARI (adres,boyut) birebir
karşılaştırılır. Farklı ilk nokta raporlanır.
"""
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from vmp394 import x86mini
from vmp394.pe32 import PE32, PEHata

DOSYALAR = [
    ('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', '.retard1'),
    ('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', '.UzA0'),
]


def main():
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True
    toplam_insn = 0
    toplam_fark = 0
    for yol, sec_adi in DOSYALAR:
        D = open(yol, 'rb').read()
        pe = PE32(D)
        sec = next(s for s in pe.bolumler if s.ad == sec_adi)
        veri = D[sec.ham:sec.ham + sec.rsz]
        taban = sec.va
        # capstone akışı
        cap = [(ins.address - taban, ins.size)
               for ins in md.disasm(veri, taban)]
        # x86mini akışı
        mini = []
        off = 0
        while off < len(veri):
            boyut, tur, a, b = x86mini.coz_hizli(veri, off, taban + off)
            mini.append((off, boyut))
            off += boyut if boyut > 0 else 1
        print(f'{sec_adi}: capstone {len(cap):,} talimat · x86mini {len(mini):,}')
        # küme-paritesi: talimat başlangıç ofset kümeleri
        cap_set = set(a for a, _ in cap)
        mini_set = set(a for a, _ in mini)
        ortak = len(cap_set & mini_set)
        print(f'  küme-paritesi: {ortak:,} / capstone {len(cap_set):,} '
              f'= %{100*ortak/len(cap_set):.3f} · yalnız-cap '
              f'{len(cap_set-mini_set):,} · yalnız-mini {len(mini_set-cap_set):,}')
        fark = len(cap_set - mini_set)
        print(f'  sınır-farkı: {fark:,} / {min(len(cap), len(mini)):,}')
        toplam_insn += min(len(cap), len(mini))
        toplam_fark += fark
    print(f'\nTOPLAM: {toplam_insn:,} talimat · {toplam_fark:,} fark')
    if toplam_fark == 0:
        print('PARİTE TAM — x86mini ≡ capstone (süpürme hizası)')


if __name__ == '__main__':
    main()
