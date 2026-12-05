#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1b/1: ETKİ HARİTASI — hangi adım baytları k'yı etkiler?
Her adım j için: fetch'in 4 baytını da tersle (0xFF) → tam yürüyüş → Δk.
Çıktı: etkili adım kümesi + rekey (flush) adımları + etkilenen bayt uzayı.
"""
import json
import sys

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import borulari_kur, RESET_EBX, IMG, va2off

W = '/home/z/my-project/work/v393'
K_ORIG = 0xf3faa6e0

borular = borulari_kur()


def tam_yuruyus(yama):
    ebx = RESET_EBX
    for a in borular:
        _, yeni, _, _, _ = a.replay(ebx, yama=yama)
        ebx = yeni
    return ebx


# 1) adım-bazlı etki: adım j fetch'in tüm baytlarını ^= 0xFF
etkili = []
etkisiz = []
for j, a in enumerate(borular):
    if not a.fetch:
        continue
    ea, boyut = a.fetch['ea'], a.fetch['boyut']
    off = va2off(ea)
    yama = {ea + i: IMG[off + i] ^ 0xFF for i in range(boyut)}
    k = tam_yuruyus(yama)
    if k != K_ORIG:
        etkili.append(j)
    else:
        etkisiz.append(j)

print(f'etkili adım: {len(etkili)} / {len(borular)}')
print(f'etkisiz adım: {len(etkisiz)}')
if etkili:
    print(f'ilk etkili: {min(etkili)} · son etkili: {max(etkili)}')
    # ardışık blok yapısı
    bloklar = []
    bas = etkili[0]
    onceki = etkili[0]
    for j in etkili[1:]:
        if j != onceki + 1:
            bloklar.append((bas, onceki))
            bas = j
        onceki = j
    bloklar.append((bas, onceki))
    print('etkili bloklar:', bloklar)

# 2) rekey tespiti: adım j'de delta = G(D) ⊕ EBX (tam-XOR) mu?
#    test: EBX'i rastgele maskeyle değiştir → delta farkı == maske?
import random
random.seed(41415)
rekeyler = []
for j, a in enumerate(borular):
    tamam = True
    for deneme in range(3):
        maske = random.getrandbits(32)
        d0, e0, _, _, _ = a.replay(RESET_EBX)
        d1, e1, _, _, _ = a.replay(RESET_EBX ^ maske)
        if (d0 ^ d1) != maske:
            tamam = False
            break
    if tamam:
        rekeyler.append(j)
print(f'\nREKEY (delta=G(D)⊕EBX, tam-XOR) adımları: {rekeyler}')

# 3) etkili adımların fetch bayt kapsaması
kapsam = {}
for j in etkili:
    a = borular[j]
    ea, boyut = a.fetch['ea'], a.fetch['boyut']
    for i in range(boyut):
        kapsam.setdefault(ea + i, []).append(j)
print(f'\netkili bayt konumu: {len(kapsam)}')
print(f'aralık: [{hex(min(kapsam))}, {hex(max(kapsam))}]')

json.dump({
    'etkili_adim': etkili, 'etkisiz_adim_sayisi': len(etkisiz),
    'rekey_adimlar': rekeyler,
    'etkili_bayt_konum': {hex(p): js for p, js in sorted(kapsam.items())},
    'etkili_bayt_sayisi': len(kapsam),
}, open(f'{W}/v415_1b_etki_haritasi.json', 'w'), indent=1)
print('→ v415_1b_etki_haritasi.json')
