#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1e: BİRİKTİRİCİ ZİNCİRİ + LoadLibraryA modül adı + FİNAL KARŞILAŞTIRMA.
  (A) [0x2f7104]/[0x2f70f8] ADD-sonrası okumaları (birikmiş değer) → final cmp
  (B) [0x2f7100]/[0x2f70f4] (birikim girdisi) yazım/okuma geçmişi → zincirin kaynağı
  (C) LoadLibraryA dizesi 0x2F5EE4-0x2F5FE4 okumaları → modül adı rekonstrüksiyonu
  (D) #128,121,356-#128,141,565: 0x2f70f8/0x2f7104 okumaları (toplam değeriyle)
"""
import json

W = '/home/z/my-project/work/v393'
oku = json.load(open(f'{W}/v411k1_olay_okuma.json'))
yp = json.load(open(f'{W}/v411k1_yaz_pencere.json'))

# ---- (A) ADD-sonrası okumalar ----
print('== (A) [0x2f7104] okumaları #128,097,012 sonrası ==')
for r in oku:
    if r[1] == '0x2f7104' and r[0] > 128_097_012:
        print(f'  #{r[0]:,} = {r[2]}  EIP {r[3]}')

print('\n== [0x2f70f8] okumaları #128,121,358 sonrası ==')
for r in oku:
    if r[1] == '0x2f70f8' and r[0] > 128_121_358:
        print(f'  #{r[0]:,} = {r[2]}  EIP {r[3]}')

# ---- (B) birikim girdisi slotları ----
print('\n== (B) [0x2f7100] yazımları (yaz_pencere, son 20) ==')
for r in yp:
    if r[1] == '0x2f7100':
        print(f'  #{r[0]:,} = {r[3]}  EIP {r[4]}')
print('== [0x2f70f4] yazımları ==')
for r in yp:
    if r[1] == '0x2f70f4':
        print(f'  #{r[0]:,} = {r[3]}  EIP {r[4]}')

# ---- (C) LoadLibraryA modül adı rekonstrüksiyonu ----
print('\n== (C) 0x2F5EE4 dizesi okumaları (#128,097,870 civarı) ==')
adet = {}
for r in oku:
    a = int(r[1], 16)
    if 0x2f5ee4 <= a < 0x2f5fe4:
        adet[(r[0], a)] = (r[2], r[3])
if adet:
    print(f'  {len(adet)} okuma')
    for (n, a), (v, e) in sorted(adet.items())[:40]:
        print(f'  #{n:,} [0x{a:x}] = {v}  EIP {e}')
else:
    print('  okuma yakalanmadı — dize mini-host içinde okundu (kanal dışı)')

# api_insn'deki LoadLibraryA argümanına bak
ai = json.load(open(f'{W}/v411k1_api_insn.json'))
lla = [x for x in ai if x[1] == 'LoadLibraryA'][0]
print('\nLoadLibraryA api kaydı:', lla, '→ dize adresi 0x%x' % lla[2][0])

# ---- (D) karar penceresinde stack okuma özeti ----
print('\n== (D) #128,121,358-#128,141,565 0x2f70f0-0x2f7110 okumaları ==')
for r in oku:
    a = int(r[1], 16)
    if 128_121_358 <= r[0] <= 128_141_565 and 0x2f70f0 <= a <= 0x2f7110:
        print(f'  #{r[0]:,} [0x{a:x}] = {r[2]}  EIP {r[3]}')
