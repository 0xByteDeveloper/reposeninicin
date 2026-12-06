#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-1b-tam: TÜM pencere-bayt cephelerinin ampirik 256-değer testi.
Statik analizör 'her cep canlı' dedi — bunu TAM numuneyle doğrula/çürüt:
her (j,d) için 3 örnek ebeveyn ebx'de 256 bayt değeri değerlendir;
TÜM çıkışlar özdeşse gerçek-ölü cep (optimize edilebilir).
Ses-sızıklık: örnek ebx'ler arasında fark varsa 'canlı' doğrulanmış olur;
ölü kararı yalnız 3 örnekten gelir → optimizasyon için yeterli değil ama
'canlı cep oranı' ölçümü için kesin alt sınır sağlar."""
import importlib.util
import json
import time

import numpy as np

t0 = time.time()
spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)

U32 = v2a.U32
N = v2a.N
vadimlar = v2a.vadimlar
FETCH_BZ = v2a.FETCH_BZ
FETCH_B4 = v2a.FETCH_B4
EBX_ORIG = v2a.EBX_ORIG

GOLDEN = 0x9E3779B1

gercek_olu = []
canli_teyit = 0
toplam = 0
for j in range(N):
    v = vadimlar[j]
    bz = FETCH_BZ[j]
    temel = np.tile(FETCH_B4[j].astype(np.uint8), (256, 1))
    for d in range(bz):
        degerler = np.arange(256, dtype=np.uint8)
        ayrisma = False
        for ornek_ebx in (EBX_ORIG[j],
                          (EBX_ORIG[j] * GOLDEN + 0xB7F) & 0xFFFFFFFF,
                          (EBX_ORIG[j] ^ 0xDEADBEEF) * 3 & 0xFFFFFFFF):
            bz4 = temel.copy()
            bz4[:, d] = degerler
            ebx = np.full(256, ornek_ebx, dtype=U32)
            dl, yeni = v.calistir(bz4, ebx)
            if not (np.all(yeni == yeni[0]) and np.all(dl == dl[0])):
                ayrisma = True
                break
        toplam += 1
        if ayrisma:
            canli_teyit += 1
        else:
            gercek_olu.append({'j': j, 'd': d})

print(f'cep: {toplam} · ampirik canlı (≥1 örnek ebeveynde ayrışma): '
      f'{canli_teyit} ({100*canli_teyit/toplam:.2f}%)')
print(f'3-örnek-ölü cep: {len(gercek_olu)}')
for r in gercek_olu[:20]:
    print('   ', r)

json.dump({'toplam_cep': toplam, 'ampirik_canli': canli_teyit,
           'uc_ornek_olu': gercek_olu, 'sure_sn': round(time.time()-t0, 1)},
          open('/home/z/my-project/work/v393/v419_1b_koni_tam.json', 'w'))
print('→ v419_1b_koni_tam.json')
