#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1d: AKIŞ A'NIN OKUMA DİZİSİ — adres yürüyüş modeli + EBX korelasyonu.
Soru: akış nasıl tüketiliyor? (ilerleyen / geri-geri / döngüsel tablo)
Yöntem: A=[0x10702d40, 0x10703350) okumalarını insn sırasına diz,
  ofset dizisi + artış dağılımı + per-ofset okuma sayısı (sıcaklık haritası)
  + aynı insn'lerde KEYLOG EBX değerleri.
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v413k1_img2_okuma.json'))
MZ_LO, MZ_HI = 120_550_000, 127_480_000

A_LO, A_HI = 0x10702d40, 0x10703350
a = [(r[0], int(r[1], 16), r[2]) for r in d
     if MZ_LO <= r[0] <= MZ_HI and A_LO <= int(r[1], 16) < A_HI]
a.sort()
print(f'A okuma: {len(a):,}')

# boyuta göre ayrıştır: 1B fetch'ler ve 4B fetch'ler ayrı diziler
a1 = [(t, ad) for t, ad, s in a if s == 1]
a4 = [(t, ad) for t, ad, s in a if s == 4]
print(f'1B: {len(a1):,} · 4B: {len(a4):,}')

# 1B fetch ofset dizisi (ilk 60)
print('\n1B fetch ofset dizisi (ilk 60, rel=ad-A_LO):')
print('  ', ' '.join(str(ad - A_LO) for _, ad in a1[:60]))
# 4B fetch ofset dizisi (ilk 40)
print('\n4B fetch ofset dizisi (ilk 40):')
print('  ', ' '.join(str(ad - A_LO) for _, ad in a4[:40]))

# ofset sıcaklığı (1B): hangi ofsetler kaç kez?
sicak1 = Counter(ad - A_LO for _, ad in a1)
print(f'\n1B ofset benzersiz: {len(sicak1)} / aralık 1,552')
print('en sıcak 12 (ofset, sayı):', sicak1.most_common(12))
sicak4 = Counter(ad - A_LO for _, ad in a4)
print(f'4B ofset benzersiz: {len(sicak4)}')
print('en sıcak 12:', sicak4.most_common(12))

# 1B fetch'lerde ofset ZAMAN evrimi: her 250k kovada ortalama ofset
print('\n1B ortalama ofset / 250k kova (zaman evrimi):')
kova = {}
for t, ad in a1:
    k = t // 250_000
    kova.setdefault(k, []).append(ad - A_LO)
for k in sorted(kova):
    v = kova[k]
    print(f'  #{k*250_000:,}: n={len(v):,} ort={sum(v)/len(v):.0f} min={min(v)} maks={max(v)}')

# 4B'de aynı
print('\n4B ortalama ofset / 250k kova:')
kova4 = {}
for t, ad in a4:
    k = t // 250_000
    kova4.setdefault(k, []).append(ad - A_LO)
for k in sorted(kova4):
    v = kova4[k]
    print(f'  #{k*250_000:,}: n={len(v):,} ort={sum(v)/len(v):.0f} min={min(v)} maks={max(v)}')
