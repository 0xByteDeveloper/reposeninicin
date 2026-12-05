#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1d: İki tüketim noktasının iz analizi + karar penceresi yazımları (düzeltilmiş).
  (A) #128,097,006 @0x10789f6f — M3 sonucu okunması → LoadLibraryA bağlantısı
  (B) #128,121,354 @0x10553fc3 — M2 sonucu okunması → KARAR NOKTASI
  (C) karar penceresi #128,120,730-#128,141,566: TÜM yazımlar (938) adres-analizli
"""
import json, re

W = '/home/z/my-project/work/v393'
ring = []
for ln in open(f'{W}/v411k1_olay_ring.txt'):
    if ln.startswith('# OLAY') or ln.startswith('# regs'):
        continue
    m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
    if m:
        ring.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))

def iz(bas, son, etiket, baglam=28):
    print(f'\n== {etiket} #{bas:,}-#{son:,} ==')
    for i, e, t in ring:
        if bas <= i <= son:
            print(f'  #{i:,} 0x{e:08x}: {t}')

# (A) M3 sonucu tüketimi
iz(128_096_980, 128_097_060, 'A1: M3-sonucu okunması öncesi', 0)
iz(128_097_006, 128_097_100, 'A2: M3-sonucu okunması sonrası → LoadLibraryA yolu', 0)

# (B) M2 sonucu tüketimi = KARAR NOKTASI
iz(128_121, 320, 128_121, 500, 'B1') if False else iz(128_121_320, 128_121_500, 'B1: M2-sonucu okunması çevresi', 0)
iz(128_121_500, 128_121_700, 'B2: karar sonrası', 0)

# (C) karar penceresi yazımları — TÜM 938, alan bazında sınıflandır
yp = json.load(open(f'{W}/v411k1_yaz_pencere.json'))
kpn = [r for r in yp if 128_120_730 <= r[0] <= 128_141_566]
print(f'\n== (C) karar penceresi yazımları: {len(kpn)} ==')
def sinif(a):
    a = int(a, 16)
    if 0x2f6000 <= a < 0x2f8000: return 'STACK-2f7'
    if 0x10000000 <= a < 0x10c03000: return 'IMAJ'
    if 0x77a00000 <= a < 0x77b00000: return 'SAHTE-user32'
    if 0x77800000 <= a < 0x77900000: return 'SAHTE-k32'
    if 0x30000000 <= a < 0x31000000: return 'SANAL'
    return hex(a)
from collections import Counter
print('  sınıf dağılımı:', dict(Counter(sinif(r[1]) for r in kpn)))
# imaj-içi yazımlar (bellek yaması mı?) — ilk 30
img = [r for r in kpn if sinif(r[1]) == 'IMAJ']
print(f'  imaj yazımları: {len(img)}')
for r in img[:30]:
    print(f'   #{r[0]:,} [{r[1]}] = {r[3]}  EIP {r[4]}')
# stack yazımları
st = [r for r in kpn if sinif(r[1]) == 'STACK-2f7']
print(f'  stack yazımları: {len(st)}')
for r in st[:50]:
    print(f'   #{r[0]:,} [{r[1]}] = {r[3]}  EIP {r[4]}')
