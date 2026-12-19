#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-6: KOŞU SONUCU ANALİZİ — v449s1 (tur tabanı) + v449s2 (orta bölge).

İki OKU-PENCERE koşusunun (bütçe 127,6M — tam tur kapsamı) çıktılarını
işler:
  v449s1: [0x10702e00, 0x10704000) — tur veri tabanı 0x10702ec6 ±
  v449s2: [0x106c0000, 0x10700000) — sayaç bölgesi ile taban arası (v448s2
          devralınan pencere)
Her koşu için:
  1) toplam okuma + insn dağılımı (erken-tarama / yürüyüş-sonu / TUR
     PENCERELERİ — tur başına okuma hacmi!);
  2) turlar sırasında okuma VAR MI (V448'in '0 okuma' bulgusunun tam
     kapsam teyidi);
  3) yürüyüş-sonu 1B/4B tarama zincirinin TAM uzunluğu + adres menzili;
  4) erken-evre tam taramanın gerçek sınırı.
Çıktı: v449_6_kosu_analiz.json
"""
import json
import os
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
TUR_BAS = 123231316
ADIM = 33488
N_TUR = 126

SONUC = {}
for tag, pencere_adi in (('v449s1', 'tur-tabanı [10702e00,10704000)'),
                         ('v449s2', 'orta-bölge [106c0000,10700000)')):
    dosya = f'{W}/{tag}_oku_pencere.json'
    if not os.path.exists(dosya):
        print(f'{tag}: çıktı YOK — atlanıyor')
        continue
    okuma = json.load(open(dosya))
    n_okuma = len(okuma)
    print(f'\n=== {tag} — {pencere_adi}: {n_okuma:,} okuma ===')

    # 1) insn dağılımı
    erken = [r for r in okuma if r[0] < 20_000_000]
    yuruyus_sonu = [r for r in okuma if 120_400_000 <= r[0] < TUR_BAS]
    tur_ici = [r for r in okuma if TUR_BAS <= r[0] < TUR_BAS + N_TUR * ADIM]
    sonrasi = [r for r in okuma if r[0] >= TUR_BAS + N_TUR * ADIM]
    print(f'  erken (<20M): {len(erken):,} · yürüyüş-sonu (120,4M-123,23M): '
          f'{len(yuruyus_sonu):,}')
    print(f'  TUR İÇİ (126 tur): {len(tur_ici):,} · tur-sonrası: '
          f'{len(sonrasi):,}')

    # 2) tur başına okuma
    tur_adet = Counter((r[0] - TUR_BAS) // ADIM for r in tur_ici)
    print(f'  tur başına okuma: en çok {tur_adet.most_common(3)} · '
          f'yazan tur sayısı {len(tur_adet)}')

    # 3) yürüyüş-sonu zincir yapısı
    if yuruyus_sonu:
        adr = [int(r[1], 16) for r in yuruyus_sonu]
        eip = Counter(r[4] for r in yuruyus_sonu)
        print(f'  yürüyüş-sonu: {len(yuruyus_sonu)} okuma · adres '
              f'{hex(min(adr))}→{hex(max(adr))} · tekil eip {len(eip)}')
        print(f'    insn aralığı: {yuruyus_sonu[0][0]:,}→{yuruyus_sonu[-1][0]:,}')
        # değer genişliği deseni
        desen = ''.join('B' if int(r[3], 16) < 0x100 else 'W'
                        for r in yuruyus_sonu[:70])
        print(f'    genişlik deseni (ilk 70): {desen}')

    # 4) erken tarama sınırı
    if erken:
        adr = [int(r[1], 16) for r in erken]
        print(f'  erken tarama: {len(erken):,} okuma · adres '
              f'{hex(min(adr))}→{hex(max(adr))} · insn '
              f'{erken[0][0]:,}→{erken[-1][0]:,}')
        kapsam = (max(adr) - min(adr) + 1) / (len(erken))
        print(f'    kapsam/doluluk oranı: {kapsam:.2f} (1.00 = boşluksuz)')

    SONUC[tag] = {
        'pencere': pencere_adi, 'toplam': n_okuma,
        'erken': len(erken), 'yuruyus_sonu': len(yuruyus_sonu),
        'tur_ici': len(tur_ici), 'tur_sonrasi': len(sonrasi),
        'tur_basina_en_cok': [[int(k), v] for k, v in tur_adet.most_common(5)],
        'yuruyus_sonu_adres': [hex(min(adr)), hex(max(adr))]
        if yuruyus_sonu else None,
        'erken_adres': [hex(min(adr)), hex(max(adr))] if erken else None,
    }

SONUC['zaman'] = time.strftime('%Y-%m-%d %H:%M:%S')
json.dump(SONUC, open(f'{W}/v449_6_kosu_analiz.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
