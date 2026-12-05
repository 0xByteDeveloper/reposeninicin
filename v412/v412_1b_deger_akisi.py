#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1b: Sonuç-yuvası değer-akışı + sahte-modül erişimi analizi.
olay_okuma.json 200k kayıt [121.37M, 128.14M] — format [insn, addr, reader_eip, next?].
Sorular:
  (1) 0x2f7104 (M3 sonucu) ve 0x2f70f8 (M2 sonucu) OKUNDUĞU anlar → karşılaştırma EIP'leri
  (2) 0x2f7a80 / 0x2f7b58 (beklenen/prep) okumaları — süpürme sonrası da okunuyor mu?
  (3) sahte-modül 0x77a00000+ okumaları (LoadLibraryA sonrası PE ihracat yürüyüşü?)
  (4) karar penceresi #128,120,720-#128,141,565: hangi adresler okunup ne karşılaştırılıyor
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
oku = json.load(open(f'{W}/v411k1_olay_okuma.json'))
print(f'olay_okuma: {len(oku):,} kayıt [{oku[0][0]:,} .. {oku[-1][0]:,}]')
print('örnek kayıt:', oku[0])

# --- (1) sonuç yuvaları ---
for ad, adı in ((0x2f7104, 'M3-sonucu'), (0x2f70f8, 'M2-sonucu'),
                (0x2f7a80, 'beklenen'), (0x2f7b58, 'prep')):
    hits = [r for r in oku if int(r[1], 16) == ad] if isinstance(r_ := oku[0][1], str) else []
    if not hits:  # sayısal biçim dene
        hits = [r for r in oku if r[1] == ad]
    print(f'\n[{adı}] 0x{ad:08x} okumaları: {len(hits)}')
    for r in hits[:40]:
        print('   ', r)
