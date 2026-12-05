#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-3b: SING TAM BÖLGE LİSTESİ — kapı-okuyucu 0x106ff6a6 (999,476 bayt-okuma).
Kesintisiz adres yürüyüşleri = bölgeler. İki kapı-okuyucunun kesişimi = motor geçişleri.
"""
import json

W = '/home/z/my-project/work/v393'
cf = json.load(open(f'{W}/v412s1_crc_fetch.json'))
kapi = [r for r in cf if r[1] == '0x106ff6a6']
kapi.sort(key=lambda r: r[0])  # insn sırasına (zaten sıralı)
print(f'kapı-okuyucu: {len(kapi):,} okuma')

# kesintisiz yürüyüş grupları
bolgeler = []
cur = None
for r in kapi:
    a = int(r[2], 16)
    sz = r[3]
    if cur and a == cur['son'] and sz == 1:
        cur['son'] = a + 1
        cur['n'] += 1
        cur['insn_son'] = r[0]
    else:
        if cur and cur['n'] >= 4:
            bolgeler.append(cur)
        cur = {'bas': a, 'son': a + sz, 'n': 1, 'insn_bas': r[0], 'insn_son': r[0]}
if cur and cur['n'] >= 4:
    bolgeler.append(cur)

print(f'bölge adayları (>=4 bayt): {len(bolgeler)}')
top = 0
for i, b in enumerate(bolgeler, 1):
    boyut = b['son'] - b['bas']
    top += boyut
    print(f"  {i:3d}. [0x{b['bas']:08x}, 0x{b['son']:08x}) = {boyut:,} B  #{b['insn_bas']:,}-#{b['insn_son']:,}")
print(f'\nTOPLAM: {top:,} bayt')

json.dump([{'sira': i, 'bas': hex(b['bas']), 'son': hex(b['son']),
            'boyut': b['son'] - b['bas'], 'insn_bas': b['insn_bas'], 'insn_son': b['insn_son']}
           for i, b in enumerate(bolgeler, 1)],
          open(f'{W}/v412_3b_sing_bolge_listesi_kapi.json', 'w'), indent=1)
print('yazıldı: v412_3b_sing_bolge_listesi_kapi.json')
