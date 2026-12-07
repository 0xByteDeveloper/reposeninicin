#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2 AŞAMA-5: 323 AYRIŞMA NOKTASININ CEBİRSEL SINIFLANDIRMASI.
Hipotezler (yuva-başına, iki örnek üzerinden):
  H1: v2 = v1 ^ K  (sabit XOR anahtarı — yuva-başına)
  H2: v2 = v1 + K  (sabit ADD)
  H3: v2 = (v1 rol/ror K) — dönüş
  H4: hiçbiri (karma/arithmetic avalanche)
İki örnekle H1-H3 ancak TUTARLILIK testi geçer (kanıt değil); GAP-3
(v429u1, b119→b120) üçüncü örnek olarak kesinleştirir.
Çıktı: v429_2e_ayrisma_cebiri.json
"""
import json

W = '/home/z/my-project/work/v393'
GAP1 = (100248576, 100288070)
GAP2 = (100506091, 100545585)

yazma = json.load(open(f'{W}/v428u1_olay_yazma.json'))

def ayikla(lo, hi):
    return [r for r in yazma if lo <= r[0] < hi]

y1, y2 = ayikla(*GAP1), ayikla(*GAP2)

M32 = 0xFFFFFFFF
def rol(v, k):
    k &= 31
    return ((v << k) | (v >> (32 - k))) & M32

farkli = [(i, a, b) for i, (a, b) in enumerate(zip(y1, y2))
          if a[3] != b[3]]
print(f'{len(farkli)} değeri farklı yazma')

sinif = {'xor_sabit': 0, 'add_sabit': 0, 'rol_sabit': 0, 'diger': 0}
detay = []
girdi1, girdi2 = 0xc47251fc, 0x66daaff7
dx = girdi1 ^ girdi2          # girdi-xor farkı
da = (girdi1 - girdi2) & M32  # girdi-add farkı

for i, a, b in farkli:
    v1, v2 = int(a[3], 16), int(b[3], 16)
    kx = v1 ^ v2
    ka = (v1 - v2) & M32
    # rol testi: v2 == rol(v1, k)? tek k taraması
    rol_k = None
    for k in range(32):
        if rol(v1, k) == v2:
            rol_k = k
            break
    if kx == dx:
        sinif['xor_sabit_girdi'] = sinif.get('xor_sabit_girdi', 0) + 1
        tur = 'XOR=girdi-xor'
    elif kx == 0:
        sinif['xor_sabit'] += 1
        tur = 'XOR=0(aynı?)'
    elif ka == da:
        sinif['add_sabit_girdi'] = sinif.get('add_sabit_girdi', 0) + 1
        tur = 'ADD=girdi-add'
    elif rol_k is not None:
        sinif['rol_sabit'] += 1
        tur = f'ROL={rol_k}'
    else:
        sinif['diger'] += 1
        tur = 'diger'
    detay.append({'idx': i, 'insn': a[0], 'adres': a[1], 'eip': a[4],
                  'v1': hex(v1), 'v2': hex(v2), 'xor': hex(kx),
                  'tur': tur})

print('sınıf dağılımı:', sinif)
# adres tekrarları: aynı yuva birden çok kez mi yazılıyor?
from collections import Counter
adres_say = Counter(d['adres'] for d in detay)
print('ayırt edici yuva sayısı:', len(adres_say))
print('en çok yazılan yuvalar:', adres_say.most_common(8))

# girdi-xor (dx=0xa2b8fb0b?) ile xor farkı eşit olanlar
dx_hex = hex(dx)
print(f'girdi-xor {dx_hex} · girdi-add {hex(da)}')
eslesen = [d for d in detay if d['tur'] == 'XOR=girdi-xor']
print(f'girdi-xor ile özdeş XOR farkı: {len(eslesen)} yazma')
for d in eslenen[:10] if False else eslesen[:10]:
    print(' ', d['insn'], d['adres'], d['eip'], d['v1'], '→', d['v2'])

json.dump({'sinif': sinif, 'detay': detay, 'girdi_xor': hex(dx),
           'girdi_add': hex(da), 'yuva_sayisi': len(adres_say)},
          open(f'{W}/v429_2e_ayrisma_cebiri.json', 'w'), indent=1)
print('→ v429_2e_ayrisma_cebiri.json')
