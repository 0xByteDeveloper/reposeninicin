#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-3 AŞAMA-1: İÇ-ÇEVRİM HANDLER ENVANTERİ — dispatch'ler arası gövdeler.
v427u2 (SING, 1,65M satır): 680 add edi,ecx ateşlemesi. Her ateşleme
çifti ARASINDAKİ EIP dizisi = bir handler gövdesi (iç-çevrim).
Bu betik:
  1) tüm dispatch anlarını sıralar,
  2) aradaki EIP dizilerini imza olarak çıkarır (tuple),
  3) imza frekans tablosu: kaç özgün handler gövdesi var?
  4) her imzanın: uzunluğu · BL değişim sayısı · EBP tüketimi ·
     ilk/son EIP — handler sınıfları.
Çıktı: v430_3a_iccevrim_envanter.json
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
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

atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]
print(f'{len(atesler)} ateşleme')

# dispatch'ler arası gövdeler (i_add[k-1]+1 .. i_add[k])
imzalar = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1      # gövde: ateşleme-sonrası
    govde = satirlar[a:b]
    if not govde:
        continue
    imza = tuple(e for _, e, _ in govde)
    ebp_tuketim = govde[-1][2][7] - govde[0][2][7] if len(govde) > 1 else 0
    bl_degisim = sum(1 for j in range(len(govde) - 1)
                     if (govde[j][2][1] & 0xFF) != (govde[j+1][2][1] & 0xFF))
    esi_degisim = govde[-1][2][5] - govde[0][2][5] if len(govde) > 1 else 0
    imzalar.append({'imza': imza, 'uzunluk': len(govde),
                    'ebp': ebp_tuketim, 'bl': bl_degisim,
                    'esi': esi_degisim,
                    'ilk_eip': hex(imza[0]), 'son_eip': hex(imza[-1]),
                    'insn': govde[0][0]})

frekans = Counter((s['imza']) for s in imzalar)
print(f'\nörgün gövde imzası: {len(frekans)}')
print('\nEN SIK 12 İMZA:')
envanter = []
for imza, say in frekans.most_common(12):
    ornek = next(s for s in imzalar if s['imza'] == imza)
    envanter.append({'uzunluk': ornek['uzunluk'], 'say': say,
                     'ebp': ornek['ebp'], 'bl': ornek['bl'],
                     'esi': ornek['esi'],
                     'eip_dizisi': [hex(e) for e in imza[:24]],
                     'ilk_eip': ornek['ilk_eip'], 'son_eip': ornek['son_eip']})
    print(f"  {say:3}× uzunluk {ornek['uzunluk']:3} · EBP {ornek['ebp']:+d} · "
          f"BL-roll {ornek['bl']} · ESI {ornek['esi']:+d} · "
          f"giriş {ornek['ilk_eip']} → çıkış {ornek['son_eip']}")

# genel istatistik
uzunluklar = Counter(s['uzunluk'] for s in imzalar)
print(f'\ngövde uzunluk dağılımı (ilk 10): '
      f'{dict(sorted(uzunluklar.items())[:10])}')
ebp_dag = Counter(s['ebp'] for s in imzalar)
print(f'EBP tüketim dağılımı (ilk 10): {dict(sorted(ebp_dag.items())[:10])}')

json.dump({'toplam_govde': len(imzalar), 'ozgun_imza': len(frekans),
           'envanter': envanter,
           'uzunluk_dagilimi': {str(k): v for k, v in sorted(uzunluklar.items())},
           'ebp_dagilimi': {str(k): v for k, v in sorted(ebp_dag.items())}},
          open(f'{W}/v430_3a_iccevrim_envanter.json', 'w'), indent=1)
print('→ v430_3a_iccevrim_envanter.json')
