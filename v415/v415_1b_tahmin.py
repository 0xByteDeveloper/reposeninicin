#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1b/0: YAMA-ÖNGÖRÜ — verilen bayt yaması için replay-motorundan k tahmini.
MEMPATCH emülatör koşularıyla çapraz doğrulama için kullanılır.
Kullanım: python3 v415_1b_tahmin.py 0x10615fdc:0x11 0x10615fdb:0x99 ...
"""
import json
import sys

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import borulari_kur, RESET_EBX

W = '/home/z/my-project/work/v393'

yamalar = {}
for arg in sys.argv[1:]:
    poz, deger = arg.split(':')
    yamalar[int(poz, 16)] = int(deger, 16)
print('yama:', {hex(p): hex(v) for p, v in yamalar.items()})

borular = borulari_kur()
ebx = RESET_EBX
for a in borular:
    delta, yeni, _, _, _ = a.replay(ebx, yama=yamalar)
    ebx = yeni
print(f'k_tahmin = 0x{ebx:08x}')
print(f'Dk       = 0x{ebx ^ 0xf3faa6e0:08x}')
json.dump({'yama': {hex(p): hex(v) for p, v in yamalar.items()},
           'k_tahmin': hex(ebx), 'dk': hex(ebx ^ 0xf3faa6e0)},
          open(f'{W}/v415_1b_tahmin.json', 'w'), indent=1)
