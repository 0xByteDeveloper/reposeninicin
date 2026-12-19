#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-4: t-GİRİŞ BÖLGESİ ÇÖZÜMLEMESİ — offset +200..+300 arası 3 tur.

İlk sapmalar: ECX@+222 (0x106c0000+t), EAX@+282. Bu betik tur 0/1/2'nin
[+200,+300] satırlarını izden çeker, capstone ile çözümler, yazmaç
akışını karşılaştırır — t'nin ECX'e ve EAX'a nasıl girdiğini talimat
seviyesinde gösterir. Çıktı: v453_4_t_giris.json
"""
import gzip
import json
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
TUR, ADIM = 123231316, 33488
t0 = time.time()
BAS, SON = 200, 305
hedef = {}
for t in (0, 1, 2, 50):
    hedef[t] = TUR + t * ADIM + BAS

satirlar = {t: [] for t in hedef}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < min(hedef.values()):
            continue
        for t, b in hedef.items():
            if b <= n < b + (SON - BAS):
                satirlar[t].append(line.split())
        if n > max(hedef.values()) + (SON - BAS):
            break

kod = open(f'{W}/v450s1_imgdump_123253345.bin', 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
BASE, DUMP_LO = 0x10000000, 0x154000


def coz(va, uz):
    off = va - BASE - DUMP_LO
    if not (0 <= off < len(kod)):
        return '?'
    try:
        i = next(md.disasm(kod[off:off + uz + 6], va, count=1))
        return f'{i.mnemonic} {i.op_str}'
    except StopIteration:
        return '?'


print(f'satırlar çekildi ({time.time()-t0:.0f} sn): '
      f'{ {t: len(v) for t, v in satirlar.items()} }')
print('\n=== TUR-0 [+200,+305) — sapma noktaları işaretli ===')
s0 = satirlar[0]
for i, r in enumerate(s0):
    off = BAS + i
    n, eip = int(r[0]), int(r[1], 16)
    sonraki = int(s0[i + 1][1], 16) if i + 1 < len(s0) else eip + 2
    uz = max(1, min(15, sonraki - eip))
    tal = coz(eip, uz)
    fark = ''
    for t in (1, 2, 50):
        if t in satirlar and i < len(satirlar[t]):
            rt = satirlar[t][i]
            for j, reg in enumerate(('eax', 'ebx', 'ecx', 'edx', 'esi',
                                     'edi', 'esp', 'ebp')):
                if rt[2 + j] != r[2 + j]:
                    fark += f' t{t}:{reg}={rt[2+j][-6:]}'
    isaret = ' <<< ECX-SAPMA' if off == 222 else (' <<< EAX-SAPMA' if off == 282 else '')
    print(f'  +{off} {hex(eip)}: {tal:36s}{isaret}{fark}')

json.dump({'tur0': s0, 'tur1': satirlar.get(1, []), 'tur2': satirlar.get(2, []),
           'tur50': satirlar.get(50, [])},
          open(f'{W}/v453_4_t_giris.json', 'w'), indent=0)
print(f'\nv453_4_t_giris.json yazıldı ({time.time()-t0:.0f} sn)')
