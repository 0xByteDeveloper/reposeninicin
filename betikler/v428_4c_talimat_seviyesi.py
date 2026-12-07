#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-4c: TALİMAT-SEVİYESİ DISPATCH KANITI.
Yöntem: izde ardışık satır çiftlerinde EDI değişince ΔEDI == ECX(mi)?
→ eip bazında grupla: 'add edi, ecx' siteleri + uyum oranı.
Ek: EDI değişmeyen ama ECX ≠ 0 olan satırlar = add edi,ecx'in olmadığı yerler
(yanlış pozitif eleme). Ayrıca push edi;ret (0x1053b70b) sonrası eip == EDI.
Çıktı: work/v393/v428_4c_talimat_seviyesi.json
"""
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
DISPATCH = 0x1053b70b
M32 = 0xFFFFFFFF

satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16), int(p[3], 16),
                             int(p[4], 16), int(p[7], 16)))
print(f'iz: {len(satirlar):,} satır ({time.time()-t0:.0f} sn)')

edi_degisimi = defaultdict(lambda: [0, 0])   # eip → [uyum, toplam]
push_edi_ret = [0, 0]                         # [eip==EDI, toplam]
for k in range(len(satirlar) - 1):
    insn, eip, ebx, ecx, edi = satirlar[k]
    edi_sonraki = satirlar[k + 1][4]
    if eip == DISPATCH:
        push_edi_ret[1] += 1
        if satirlar[k + 1][1] == edi:
            push_edi_ret[0] += 1
        continue
    if edi != edi_sonraki:
        edi_degisimi[eip][1] += 1
        if ((edi_sonraki - edi) & M32) == ecx:
            edi_degisimi[eip][0] += 1

# özet: en sık EDI değiştiren eip'ler
sirali = sorted(edi_degisimi.items(), key=lambda kv: -kv[1][1])
print('\nEDI değişim siteleri (eip → uyum/toplam):')
for eip, (ok, top) in sirali[:15]:
    print(f'  0x{eip:08x}: {ok}/{top} ({100.0*ok/max(top,1):.0f}%)')
print(f'\npush edi;ret (0x{DISPATCH:08x}): eip==EDI {push_edi_ret[0]}/{push_edi_ret[1]}')

toplam_degisim = sum(v[1] for v in edi_degisimi.values())
toplam_uyum = sum(v[0] for v in edi_degisimi.values())
print(f'TOPLAM EDI değişimi: {toplam_degisim:,} · ΔEDI==ECX uyumu: '
      f'{toplam_uyum:,} ({100.0*toplam_uyum/max(toplam_degisim,1):.1f}%)')

SONUC = {
    'edi_degisim_siteleri': {f'0x{e:08x}': {'uyum': ok, 'toplam': top}
                             for e, (ok, top) in sirali[:25]},
    'push_edi_ret': {'eip_edi_uyum': push_edi_ret[0], 'toplam': push_edi_ret[1]},
    'genel': {'edi_degisimi': toplam_degisim, 'delta_ecx_uyum': toplam_uyum,
              'oransal': round(100.0 * toplam_uyum / max(toplam_degisim, 1), 2)},
}
json.dump(SONUC, open(f'{W}/v428_4c_talimat_seviyesi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'kaydedildi ({time.time()-t0:.0f} sn)')
