#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2d: BORU VARYANT UZAYI — sistematik kapalı-form taraması.
Her add-ateşlemesi için (ECX_final, EBX_pre, iz-ECX-kümesi) verisiyle
aday formlar:
  A1: final = −f + K          (not,add,neg,dec,neg — pencere kanıtı)
  A2: final = −f + K − 1
  A3: final = f − K
  A4: final = f + K
  A5: final = −f − 1
  A6: final = f
  X1: final = −(f ^ ebx) + K
  X2: final = −(f ^ ebx) + K − 1
  X3: final = (f ^ ebx) − K
  X4: final = −(f ^ ebx) − 1
  X5: final = f ^ ebx
Eşleşme: ters çözülen f iz-ECX-kümesinde görünmeli.
Çıktı: v429_3b_boru_cebiri.json (genişletilmiş)
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
SABIT = 0x4fea55aa
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

print('iz yükleniyor...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır')
atesler = [i for i in range(len(satirlar) - 1) if satirlar[i][1] in ADD_SITELERI]
print(f'ateşleme: {len(atesler)}')

K = SABIT
FORMlar = {
    'A1_-f+K': lambda f, e: (-f + K) & M32,
    'A2_-f+K-1': lambda f, e: (-f + K - 1) & M32,
    'A3_f-K': lambda f, e: (f - K) & M32,
    'A4_f+K': lambda f, e: (f + K) & M32,
    'A5_-f-1(not)': lambda f, e: (-f - 1) & M32,
    'A6_f': lambda f, e: f,
    'X1_-fxe+K': lambda f, e: (-(f ^ e) + K) & M32,
    'X2_-fxe+K-1': lambda f, e: (-(f ^ e) + K - 1) & M32,
    'X3_fxe-K': lambda f, e: ((f ^ e) - K) & M32,
    'X4_-fxe-1': lambda f, e: (-(f ^ e) - 1) & M32,
    'X5_fxe': lambda f, e: (f ^ e) & M32,
}

dagilim = Counter()
cozumlenemeyen = []
for i_add in atesler:
    n, eip, r = satirlar[i_add]
    ecx_final = r[2]
    ebx_pre = None
    i_f = None
    for j in range(i_add - 1, max(0, i_add - 90), -1):
        if satirlar[j+1][2][7] - satirlar[j][2][7] == 4:
            i_f = j
            break
    if i_f is None:
        dagilim['fetch_satiri_yok'] += 1
        continue
    ebx_pre = satirlar[i_f][2][1]
    ecx_kumesi = {satirlar[j][2][2] for j in range(i_f, i_add + 1)}
    # ECX_final'ı üreten formu bul: her aday f için ters çöz
    eslesen = []
    for ad, fn in FORMlar.items():
        # ters çözüm: formdan f'yi çıkar — tüm olası f'leri kümede ara:
        # f bilinmiyor; kümeyi ileri yönde dene
        for f_aday in ecx_kumesi:
            if f_aday != ecx_final and fn(f_aday, ebx_pre) == ecx_final:
                eslesen.append((ad, f_aday))
                break
    if eslesen:
        dagilim[eslesen[0][0]] += 1
    else:
        dagilim['cozumlenemedi'] += 1
        if len(cozumlenemeyen) < 8:
            cozumlenemeyen.append({'insn': n, 'site': hex(eip),
                                   'ecx_final': hex(ecx_final),
                                   'ebx_pre': hex(ebx_pre)})

toplam_coz = sum(v for k, v in dagilim.items() if k != 'fetch_satiri_yok')
print('\nVARYANT DAĞILIMI:')
for k, v in dagilim.most_common():
    print(f'  {k}: {v} ({100*v/max(1,toplam_coz):.1f}%)')
print(f'çözülen: {toplam_coz}/{len(atesler)}')
for c in cozumlenemeyen[:5]:
    print('  çözülemeyen:', c)

json.dump({'dagilim': dict(dagilim), 'toplam_atesleme': len(atesler),
           'cozulmeyen_ornek': cozumlenemeyen},
          open(f'{W}/v429_3c_varyant_uzayi.json', 'w'), indent=1)
print('→ v429_3c_varyant_uzayi.json')
