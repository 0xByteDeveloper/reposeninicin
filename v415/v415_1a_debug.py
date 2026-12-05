#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1a debug: adım-adım EBX yörüngesi vs keylog; ilk sapmada dur ve detayla."""
import json
import sys
sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import (borulari_kur, walk_kl, iz, talimat,
                                 RESET_EBX, TAMIZ, REG32)

borular = borulari_kur()
kl_ebx = [RESET_EBX] + [r[2] for r in walk_kl[1:]]

ebx = RESET_EBX
for k, a in enumerate(borular):
    delta, yeni, hatalar, stale, R_son = a.replay(ebx, iz_dogrula=True)
    if yeni != kl_ebx[k + 1] or hatalar:
        print(f'İLK SAPMA: adım {k} (adimlar[{k+1}]) insn=#{a.insn:,}')
        print(f'  fetch: {a.fetch}')
        print(f'  yazar: {a.yazar_mn} {a.yazar_op} @0x{a.yazar_eip:08x}')
        print(f'  ebx_giris model=0x{ebx:08x} iz=0x{kl_ebx[k]:08x} '
              f'{"OK" if ebx == kl_ebx[k] else "FARKLI!"}')
        print(f'  delta model=0x{delta:08x} keylog=0x{kl_ebx[k+1] ^ kl_ebx[k]:08x}')
        print(f'  hatalar ({len(hatalar)}): {hatalar[:4]}')
        print(f'  pencere #{a.pencere[0]:,}→#{a.insn:,}:')
        for n in a.pencere:
            t = talimat(iz[n][0])
            izn = iz[n]
            print(f'    #{n:,} @0x{izn[0]:08x} {t.mnemonic} {t.op_str:34s} '
                  f'eax={izn[1]:08x} ebx={izn[2]:08x} ecx={izn[3]:08x} '
                  f'edx={izn[4]:08x} esi={izn[5]:08x} edi={izn[6]:08x}')
        break
    ebx = yeni
else:
    print('SAPMA YOK — tüm yürüyüş birebir')
