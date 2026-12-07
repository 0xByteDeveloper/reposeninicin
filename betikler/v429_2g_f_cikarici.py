#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2g (DÜZELTİLMİŞ): F-ÖRNEK ÇIKARICI — SİTE-ÇAPALI.
DERS (katalogluk): sabit-dizin çıkarımı program akışı saparsa yanlış
yazmayı okur (f2/f3 olgusu: 1733≠1736 yazma). Doğru yöntem: malzeme
SİTELERİNE (EIP) göre çapala:
  0x1059f407 → boyut yazıcı · 0x106db47f → crc yazıcı
  0x105da89a → taban kökeni (|0x10000000)
Son yazma (yuva 0x2f7b58) = malzemeleşen değer; site hiç yazmıyorsa
'malzemeleşmedi' raporlanır.
Çıktı: v429_2g_f_ornekler.json
"""
import json
import os

W = '/home/z/my-project/work/v393'
GAP_LO, GAP_HI = 100248576, 100288070
SITELER = {'0x1059f407': 'boyut', '0x106db47f': 'crc', '0x105da89a': 'taban'}

ORNEKLER = [
    {'tag': 'GAP0 (doğal)', 'eax': 0x10ba5fbb, 'ecx': 0x2b4aa0bb,
     'taban': 0x1061a31c, 'boyut': 44255, 'crc': 0xc47251fc,
     'kaynak': 'v427u1 GAP-0 (b116→b117)'},
    {'tag': 'GAP1 (doğal)', 'eax': 0x10624ffb, 'ecx': 0xc47251fc,
     'taban': 0x107763e3, 'boyut': 13626, 'crc': 0x66daaff7,
     'kaynak': 'v428u1 GAP-1 (b117→b118)'},
    {'tag': 'GAP2 (doğal)', 'eax': 0x1077991d, 'ecx': 0x66daaff7,
     'taban': 0x105bf081, 'boyut': 31040, 'crc': 0x1de9e7e4,
     'kaynak': 'v428u1 GAP-2 (b118→b119)'},
    {'tag': 'GAP3 (doğal)', 'eax': 0x105c69c1, 'ecx': 0x1de9e7e4,
     'taban': 0x10595fb2, 'boyut': 42737, 'crc': 0x13668c46,
     'kaynak': 'v429u1 GAP-3 (b119→b120)'},
]

for tag in ('v429f1', 'v429f2', 'v429f3', 'v429f4', 'v429f5', 'v429f6'):
    dosya = f'{W}/{tag}_son_yazma.json'
    if not os.path.exists(dosya):
        continue
    y = json.load(open(dosya))
    gap = [r for r in y if GAP_LO <= r[0] < GAP_HI]
    kayit = {'tag': tag, 'kaynak': 'REGPIN koşusu', 'yazma_sayisi': len(gap),
             'eax': None, 'ecx': None, 'malzeme': {}}
    try:
        for line in open(f'{W}/log/{tag}.log'):
            if 'EAX←0x' in line:
                kayit['eax'] = int(line.split('EAX←0x')[1][:8], 16)
            if 'ECX←0x' in line:
                kayit['ecx'] = int(line.split('ECX←0x')[1][:8], 16)
    except Exception:
        pass
    for r in gap:
        site = r[4]
        if site in SITELER:
            ad = SITELER[site]
            # her sitedeki SON yazma (yuva 0x2f7b58 tercihli)
            onceki = kayit['malzeme'].get(ad)
            if onceki is None or r[1] == '0x2f7b58':
                kayit['malzeme'][ad] = {'deger': r[3], 'yuva': r[1],
                                        'insn': r[0]}
    ORNEKLER.append(kayit)

print(f'{"tag":16} {"EAX":>10} {"ECX":>10} | {"boyut":>10} {"crc":>10} {"taban":>10} {"#yazma":>7}')
for o in ORNEKLER:
    m = o.get('malzeme', {})
    if isinstance(o.get('boyut'), int):        # doğal örnekler
        print(f'{o["tag"]:16} {o["eax"]:>10x} {o["ecx"]:>10x} | '
              f'{o["boyut"]:>10x} {o["crc"]:>10x} {o["taban"]:>10x} {"-":>7}')
    else:
        b = m.get('boyut', {}).get('deger', 'YOK')
        c = m.get('crc', {}).get('deger', 'YOK')
        t = m.get('taban', {}).get('deger', 'YOK')
        eax = f'{o["eax"]:x}' if o['eax'] is not None else '?'
        ecx = f'{o["ecx"]:x}' if o['ecx'] is not None else '?'
        print(f'{o["tag"]:16} {eax:>10} {ecx:>10} | {b:>10} {c:>10} {t:>10} {o["yazma_sayisi"]:>7}')

json.dump(ORNEKLER, open(f'{W}/v429_2g_f_ornekler.json', 'w'), indent=1)
print('→ v429_2g_f_ornekler.json (site-çapalı)')
