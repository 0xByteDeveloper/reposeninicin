#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-4d: PARAM TABLOSU YAPISI — keylog ESI/EBP işaretçileriyle.
Kaynak: v413k2_keylog.json — 276,093 EBX değişimi (süpürme fazı).
Param tablosu [0x10741180, 0x10741310) — byte-fetch'ler bulundu;
  dword-fetch'ler IMGSZ=1'de yok → keylog ESI/EBP işaretçilerinden çıkar.
"""
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
kl = json.load(open(f'{W}/v413k2_keylog.json'))
print(f'keylog: {len(kl):,}')

# ESI/EBP param tablosuna işaret eden kayıtlar
T_LO, T_HI = 0x10741000, 0x10742000
esi_taban = [r for r in kl if T_LO <= r[3] < T_HI]
ebp_taban = [r for r in kl if T_LO <= r[4] < T_HI]
print(f'ESI→0x10741xxx: {len(esi_taban):,} · EBP→0x10741xxx: {len(ebp_taban):,}')

# ESI işaretçilerinin kesim dağılımı
for ad, kay in [('ESI', esi_taban), ('EBP', ebp_taban)]:
    if not kay:
        continue
    kolon = 3 if ad == 'ESI' else 4
    kes = Counter((r[kolon] >> 4) << 4 for r in kay)
    print(f'\n{ad} kesimleri (top 12):')
    for b, c in kes.most_common(12):
        print(f'  [0x{b:08x}, 0x{b+16:08x}): {c:,}')

# ESI işaretçi ZAMAN dizisi — tablo nasıl tüketiliyor?
if esi_taban:
    esi_taban.sort()
    print(f'\nESI ilk 30 (insn, esi, ebp):')
    for r in esi_taban[:30]:
        print(f'  #{r[0]:,} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x} EBX→0x{r[2]:08x} @yazan 0x{r[1]:08x}')

# yürüyüş yönü: ESI artan mı azalan mı?
if len(esi_taban) > 10:
    diz = [r[3] for r in esi_taban[:200]]
    artan = sum(1 for i in range(1, len(diz)) if diz[i] > diz[i-1])
    azalan = sum(1 for i in range(1, len(diz)) if diz[i] < diz[i-1])
    print(f'\nİLK 200 ESI hareketi: artan {artan} · azalan {azalan}')
    # ESI delta dağılımı
    from collections import Counter
    dl = Counter((diz[i] - diz[i-1]) for i in range(1, min(len(diz), 100)))
    print('delta dağılımı (ilk 100):', dl.most_common(8))
