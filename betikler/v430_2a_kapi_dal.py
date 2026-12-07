#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 AŞAMA-1: GEÇERLİLİK KAPISININ DAL NOKTASI — f1↔f2 yazma-dizisi ayrışması.
V429 bulgusu: doğal crc (f1) 1735 yazma · yanlış crc (f2: ECX=0) 1733 yazma
· adres dizileri belli bir indekse dek özdeş sonra sapar.
Bu betik:
  1) f1/f2/f4/f3/f5/f6 boşluk yazma dizilerini karşılaştırır,
  2) ilk ADRES sapmasını (dal anı yakını) bulur — insn numarasıyla,
  3) sapma öncesi son ortak yazmaların değer farklarını listeler
     (kapı kararını veren karşılaştırmanın girdileri),
  4) f2/f3/f5/f6 arası ortak yapıyı doğrular.
Çıktı: v430_2a_kapi_dal.json
"""
import json

W = '/home/z/my-project/work/v393'
GAP_LO, GAP_HI = 100248576, 100288070


def gap(tag):
    y = json.load(open(f'{W}/{tag}_son_yazma.json'))
    return [r for r in y if GAP_LO <= r[0] < GAP_HI]


f1, f2, f3, f4, f5, f6 = (gap(f'v429f{i}') for i in range(1, 7))
print(f'uzunluklar: f1={len(f1)} f2={len(f2)} f3={len(f3)} '
      f'f4={len(f4)} f5={len(f5)} f6={len(f6)}')

sonuc = {'uzunluklar': {f'f{i}': len(g) for i, g in
                        enumerate((f1, f2, f3, f4, f5, f6), 1)}}

# ---- 1) f1 ↔ f2 ilk adres sapması ----
ilk_adres_sapma = next((i for i, (a, b) in enumerate(zip(f1, f2))
                        if a[1] != b[1] or a[2] != b[2]), None)
print(f'\nf1↔f2 ilk adres/boyut sapması: dizin {ilk_adres_sapma}')
if ilk_adres_sapma:
    print('  sapma öncesi son 6 ortak-adres yazması (değerler):')
    for j in range(max(0, ilk_adres_sapma - 6), ilk_adres_sapma):
        print(f'    d{j}: @{f1[j][0]} {f1[j][1]} eip={f1[j][4]}: '
              f'f1={f1[j][3]} · f2={f2[j][3]} '
              f'{"FARK" if f1[j][3] != f2[j][3] else "aynı"}')
    print('  sapma anı:')
    print(f'    f1 d{ilk_adres_sapma}: @{f1[ilk_adres_sapma][0]} '
          f'{f1[ilk_adres_sapma][1]} = {f1[ilk_adres_sapma][3]} '
          f'eip={f1[ilk_adres_sapma][4]}')
    print(f'    f2 d{ilk_adres_sapma}: @{f2[ilk_adres_sapma][0]} '
          f'{f2[ilk_adres_sapma][1]} = {f2[ilk_adres_sapma][3]} '
          f'eip={f2[ilk_adres_sapma][4]}')
    sonuc['f1_f2_ilk_sapma'] = {
        'dizin': ilk_adres_sapma, 'insn_f1': f1[ilk_adres_sapma][0],
        'insn_f2': f2[ilk_adres_sapma][0],
        'onceki_yazmalar': [
            {'idx': j, 'insn': f1[j][0], 'adres': f1[j][1],
             'eip': f1[j][4], 'f1': f1[j][3], 'f2': f2[j][3]}
            for j in range(max(0, ilk_adres_sapma - 10), ilk_adres_sapma)]}

# ---- 2) değer-sapma başlangıcı (adresler özdeşken) ----
ilk_deger_sapma = next((i for i, (a, b) in enumerate(zip(f1, f2))
                        if a[3] != b[3]), None)
print(f'\nf1↔f2 ilk DEĞER sapması: dizin {ilk_deger_sapma} '
      f'(adresler özdeş bölgede)')
sonuc['f1_f2_ilk_deger_sapma'] = {'dizin': ilk_deger_sapma}
if ilk_deger_sapma:
    j = ilk_deger_sapma
    print(f'  d{j}: @{f1[j][0]} {f1[j][1]} eip={f1[j][4]}: '
          f'f1={f1[j][3]} · f2={f2[j][3]}')

# ---- 3) f2↔f3↔f5↔f6 ortaklık (yanlış-crc ailesi) ----
for ad, (a, b) in (('f2↔f3', (f2, f3)), ('f2↔f5', (f2, f5)),
                   ('f2↔f6', (f2, f6))):
    ortak_adres = sum(1 for x, y in zip(a, b) if x[1] == y[1])
    ortak_deger = sum(1 for x, y in zip(a, b)
                      if x[1] == y[1] and x[3] == y[3])
    print(f'{ad}: uzunluk {len(a)}/{len(b)} · adres-özdeş {ortak_adres} · '
          f'değer-dahil {ortak_deger}')
    sonuc[ad] = {'adres': ortak_adres, 'deger': ortak_deger,
                 'uzunluk': (len(a), len(b))}

# ---- 4) f1↔f4 tam özdeşlik (EAX etkisizlik teyidi — yazma dizisi) ----
f1f4_adres = sum(1 for a, b in zip(f1, f4) if a[1] == b[1])
f1f4_tam = len(f1) == len(f4) and all(
    a[1] == b[1] and a[3] == b[3] and a[0] == b[0] for a, b in zip(f1, f4))
print(f'\nf1↔f4: uzunluk {len(f1)}/{len(f4)} · adres-özdeş {f1f4_adres} · '
      f'TAM özdeş (insn+dizi+değer): {f1f4_tam}')
sonuc['f1_f4_tam_ozdes'] = f1f4_tam

json.dump(sonuc, open(f'{W}/v430_2a_kapi_dal.json', 'w'), indent=1)
print('\n→ v430_2a_kapi_dal.json')
