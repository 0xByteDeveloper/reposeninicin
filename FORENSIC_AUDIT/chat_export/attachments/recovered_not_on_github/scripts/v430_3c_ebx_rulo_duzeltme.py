#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-3 AŞAMA-3 (DÜZELTME): EBX DWORD-RULOSU — GÖVDE-İÇİ KANIT.
V429-3a'nın 'çapraz değişmezi' yanlış sütunla (ESP) hesaplanmıştı →
totoloji (add anında ESP değişmez, EBX de değişmez → EBX^0==EBX).
DOĞRU kanıt: her ateşlemede EBX@add == EBX_rulo-öncesi ^ ECX_final.
Test: EBX@add ^ ECX_final, gövde penceresindeki ESKİ EBX değerleri
arasında aranır (rulo öncesi değere eşit olmalı).
Ayrıca: gerçek ESI (r[4]) dağılımları — V429-3a'nın 'ESI' etiketi
aslında EDI'ydi (r[5]); işçi gövdelerin imleci EDI (baytkod) imiş.
Çıktı: v430_3c_ebx_rulo_duzeltme.json
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

print('iz yükleniyor (sütunlar: r4=ESI r5=EDI r6=ESP r7=EBP)...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
atesler = [i for i in range(len(satirlar) - 1) if satirlar[i][1] in ADD_SITELERI]
print(f'{len(satirlar):,} satır · {len(atesler)} ateşleme')

# ---- 1) EBX rulosu: EBX@add ^ ECX_final ∈ gövde-içi eski EBX değerleri ----
dogru = toplam = 0
site_dag = Counter()
for k, i_add in enumerate(atesler):
    n, eip, r = satirlar[i_add]
    ecx_final = r[2]
    ebx_add = r[1]
    hedef = ebx_add ^ ecx_final          # rulo öncesi EBX olmalı
    # gövde penceresi: önceki ateşlemeden bu ateşlemeye
    a = atesler[k - 1] + 1 if k else max(0, i_add - 700)
    eski_ebx = {satirlar[j][2][1] for j in range(a, i_add)}
    toplam += 1
    if hedef in eski_ebx:
        dogru += 1
        site_dag[hex(eip)] += 1
print(f'\nEBX-rulo kanıtı: {dogru}/{toplam} '
      f'({100*dogru/toplam:.2f}%) — EBX@add ^ ECX_final gövde-içi eski EBX')
print('site dağılımı:', dict(site_dag))

# ---- 2) gerçek ESI (r[4]) dağılımı — işaretçi-akışı imleci ----
esi_d = Counter()
for i in range(len(satirlar) - 1):
    d = satirlar[i+1][2][4] - satirlar[i][2][4]
    esi_d[d] += 1
print('\nGERÇEK ESI delta (ilk 6):',
      dict(list(sorted(esi_d.items(), key=lambda x: -x[1]))[:6]))
edi_d = Counter()
for i in range(len(satirlar) - 1):
    d = satirlar[i+1][2][5] - satirlar[i][2][5]
    edi_d[d] += 1
print('GERÇEK EDI delta (ilk 6):',
      dict(list(sorted(edi_d.items(), key=lambda x: -x[1]))[:6]))

# ---- 3) dispatch hedef doğrulaması: EDI@add + ECX = ret hedefi ----
# gövde başındaki 3. satır eip'i (push+ret sonrası) ile karşılaştır
uyum = toplam2 = 0
for k, i_add in enumerate(atesler[:-1]):
    n, eip, r = satirlar[i_add]
    hedef = (r[5] + r[2]) & M32         # EDI + ECX
    # sonraki gövdenin ilk satırları: push(+1), ret(+2), handler(+3)
    j = i_add + 3
    if j < len(satirlar):
        toplam2 += 1
        if satirlar[j][1] == hedef:
            uyum += 1
print(f'\ndispatch hedefi (EDI+ECX = 3-satır-sonraki eip): {uyum}/{toplam2} '
      f'({100*uyum/max(1,toplam2):.1f}%)')

json.dump({
 'duzeltme': 'V429-3a çapraz-değişmez HATALI sütunla (r[6]=ESP) hesaplanmıştı — totoloji; gerçek değişmez ΔEDI==ECX (680/680) idi zaten biliniyordu',
 'ebx_rulo_kaniti': {'uyum': dogru, 'toplam': toplam,
                     'oransal': round(100*dogru/toplam, 2)},
 'esi_delta_gercek': {str(k): v for k, v in
                      sorted(esi_d.items(), key=lambda x: -x[1])[:8]},
 'edi_delta_gercek': {str(k): v for k, v in
                      sorted(edi_d.items(), key=lambda x: -x[1])[:8]},
 'dispatch_hedef': {'uyum': uyum, 'toplam': toplam2},
}, open(f'{W}/v430_3c_ebx_rulo_duzeltme.json', 'w'), indent=1)
print('→ v430_3c_ebx_rulo_duzeltme.json')
