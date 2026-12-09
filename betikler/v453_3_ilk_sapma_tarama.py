#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-3: AKAN İLK-SAPMA TARAMASI — t-kanalının hesaplama düzlemine girişi.

+5901 penceresi EIP-özdeş ama EDX satır-0'da bile 126 tekil değer taşıyor
→ t-kanalı TUR BAŞI ile +5820 arasında bir yerde giriyor. Bu betik izi tek
geçişle tarar: her tur-içi OFFSET için referans (tur-0) satırı tutar,
sonraki turların satırlarını karşılaştırır — İLK EIP sapması ve İLK yazmaç
sapmaları (hangisi, hangi offset, hangi değerler).
Bellek: offset → satır (≤5.901 girdi). Çıktı: v453_3_ilk_sapma.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
TUR, ADIM, N = 123231316, 33488, 126
PENCERE_SON = 5901
t0 = time.time()

ref = {}                 # offset → tur-0 satırı (10 alan)
eip_ilk = None           # (offset, tur, ref_eip, yeni_eip)
reg_ilk = {}             # yazmaç → (offset, tur, ref, yeni)
REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']

with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < TUR:
            continue
        rel = n - TUR
        t, off = rel // ADIM, rel % ADIM
        if t >= N or off >= PENCERE_SON:
            if t >= N:
                break
            continue
        alan = line.split()
        if t == 0:
            ref[off] = alan
        else:
            r = ref.get(off)
            if r is None:
                continue
            if eip_ilk is None and alan[1] != r[1]:
                eip_ilk = (off, t, r[1], alan[1])
            for j in range(8):
                if alan[2 + j] != r[2 + j] and REG[j] not in reg_ilk:
                    reg_ilk[REG[j]] = (off, t, r[2 + j], alan[2 + j])

print(f'tarama tamam ({time.time()-t0:.0f} sn) · referans satır: {len(ref)}')
print(f'\n=== İLK EİP SAPMASI (tur-0 referans) ===')
if eip_ilk is None:
    print('  YOK — [0,+5901) bölgesinde 126 turun EİP dizisi tamamen özdeş!')
else:
    print(f'  offset +{eip_ilk[0]} (tur {eip_ilk[1]}): 0x{eip_ilk[2]} → 0x{eip_ilk[3]}')
print(f'\n=== İLK YAZMAÇ SAPMALARI ===')
for reg in REG:
    if reg in reg_ilk:
        off, t, a, b = reg_ilk[reg]
        print(f'  {reg}: offset +{off} (tur {t}) {a} → {b}')
    else:
        print(f'  {reg}: SAPMA YOK (tüm turlar tur-0 ile özdeş)')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'pencere': [0, PENCERE_SON],
    'ilk_eip_sapmasi': (None if eip_ilk is None else
                        {'offset': eip_ilk[0], 'tur': eip_ilk[1],
                         'ref_eip': eip_ilk[2], 'yeni_eip': eip_ilk[3]}),
    'eip_sapmasi_yok': eip_ilk is None,
    'ilk_yazmac_sapmalari': {k: {'offset': v[0], 'tur': v[1],
                                 'ref': v[2], 'yeni': v[3]}
                             for k, v in reg_ilk.items()},
}, open(f'{W}/v453_3_ilk_sapma.json', 'w'), indent=1)
print(f'\nv453_3_ilk_sapma.json yazıldı')
