#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-3 AŞAMA-2: BASİT GÖVDE TAM ÇÖZÜMLEME — 41-talimat imzasının cebiri.
En sık imza (35×, giriş 0x1077542e → çıkış 0x105ebafc): tam yazmaç dökümü
+ BL-roll anları + EBP+1/+4 fetchleri + bayt borusu cebiri testi.
Çıktı: v430_3b_basit_govde.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}
HEDEF_GIRIS = 0x1077542e     # en sık imza girişi

print('iz yükleniyor...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))

atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]
# hedef imza gövdeleri
govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k-1] + 1, atesler[k] + 1
    if a < len(satirlar) and satirlar[a][1] == HEDEF_GIRIS:
        govde = satirlar[a:b]
        if len(govde) == 41:
            govdeler.append(govde)
print(f'hedef imza gövdeleri: {len(govdeler)}')

ornek = govdeler[0]
print('\n=== TAM GÖVDE DÖKÜMÜ (ilk örnek, 41 satır):')
print(f'{"#":>10} {"EIP":>8} {"EAX":>8} {"EBX":>8} {"ECX":>8} '
      f'{"EDX":>8} {"ESI":>8} {"EDI":>8} {"EBP":>8}')
for n, eip, r in ornek:
    print(f'{n:>10} {eip:08x} {r[0]:08x} {r[1]:08x} {r[2]:08x} '
          f'{r[3]:08x} {r[5]:08x} {r[6]:08x} {r[7]:08x}')

# ---- bayt borusu cebiri: BL-roll anları ----
print('\n=== BL-ROLL ANLARI VE CEBİR:')
bulgular = []
for govde in govdeler[:35]:
    for j in range(len(govde) - 1):
        n1, e1, r1 = govde[j]
        n2, e2, r2 = govde[j+1]
        bl1, bl2 = r1[1] & 0xFF, r2[1] & 0xFF
        if bl1 != bl2:
            al_degisimi = r2[0] & 0xFF
            # EBP+1 fetch mi? (önceki satırda EBP artışı)
            ebp_art = r2[7] - r1[7]
            bulgular.append({'insn': n2, 'eip': hex(e2),
                             'BL_eski': hex(bl1), 'BL_yeni': hex(bl2),
                             'AL_yeni': hex(r2[0] & 0xFF),
                             'EAX_tam': hex(r2[0]), 'ebp_art': ebp_art,
                             'xor_key': hex(bl1 ^ bl2)})
# frekans: BL-roll hangi EIP'lerde
from collections import Counter
eip_say = Counter(b['eip'] for b in bulgular)
print('BL-roll EIP dağılımı:', dict(eip_say))
# AL ^ BL ilişkisi: BL_yeni == BL_eski ^ AL? (AL hangi satırda?)
uyum_say = Counter()
for b in bulgular:
    anahtar = (b['eip'], b['ebp_art'])
    uyum_say[anahtar] += 1
print('EIP×EBP-art dağılımı (ilk 10):', dict(list(uyum_say.items())[:10]))

# ---- EBP tüketim jeometrisi: +1 ve +4 satırları ----
print('\n=== EBP ARTIŞLARI (ilk örnek):')
for j in range(len(ornek) - 1):
    d = ornek[j+1][2][7] - ornek[j][2][7]
    if d:
        print(f'  +{d} @insn {ornek[j+1][0]} eip {hex(ornek[j+1][1])} '
              f'(EAX={hex(ornek[j+1][2][0])} ECX={hex(ornek[j+1][2][2])})')

json.dump({'govde_sayisi': len(govdeler),
           'ornek_satirlar': [
               {'insn': n, 'eip': hex(e), 'regs': [hex(x) for x in r]}
               for n, e, r in ornek],
           'bl_roll': bulgular[:80]},
          open(f'{W}/v430_3b_basit_govde.json', 'w'), indent=1)
print('\n→ v430_3b_basit_govde.json')
