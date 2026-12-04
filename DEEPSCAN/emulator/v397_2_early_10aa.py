#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-2: 0x10aa ERKEN-DİZİSİ (#67-72M, 57.440 okuma) KARAKTERİZASYONU.

Sorular (V397 önerisi): ilk denetim mi? aynı 33.934-talimat çevrim makinesi mi?
  A) okuma envanteri: zaman aralıkları, adres dağılımı, boyutlar
  B) adres modeli: imleç (sıralı mı), adım yapısı, tekrar deseni
  C) çevrim yapısı: 33.934-periyotlu mu (okuma sayısı/korelasyon), alt-fazlar
  D) tablo içeriğiyle ilişki: hangi değerler, hangi sırada (888-bayt tablo)
  E) geç-diziyle (V395-2: #140-141,3M, 25.436, ~78 çevrim) yapısal karşılaştırma
"""
import json
import struct
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
TABLO_VA = 0x10aa1000

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


z = np.load(f'{WORK}/v379/v397e_img_okuma.npz')
n, a, s = z['n'], z['a'], z['s']
R(f'A) TOPLAM okuma (tablo sayfası): {len(n):,}')
araliklar = Counter()
for nn in n.tolist():
    if nn < 60_000_000:
        araliklar['#0-60M'] += 1
    elif nn < 67_000_000:
        araliklar['#60-67M'] += 1
    elif nn < 72_000_000:
        araliklar['#67-72M (erken)'] += 1
    else:
        araliklar['#72M+'] += 1
R(f'   {dict(araliklar)}')

erken = (n >= 67_000_000) & (n < 72_000_000)
en, ea, es = n[erken], a[erken], s[erken]
R(f'   erken-dizi: {len(en):,} okuma · #{en[0]:,} → #{en[-1]:,}')
R(f'   boyut dağılımı: {dict(Counter(es.tolist()))}')
# adres dağılımı
ofs = (ea - TABLO_VA)
R(f'   ofset aralığı: {ofs.min()}-{ofs.max()} · tekil adres {len(set(ea.tolist()))}')
R(f'   ofset histogramı (ilk 16): {sorted(Counter(ofs.tolist()).items())[:16]}')
# süreklilik: sıralı mı?
R('B) ADRES MODELİ (ilk 40 okuma):')
for i in range(min(40, len(en))):
    R(f'   #{en[i]:,} @+0x{ofs[i]:03x} boyut {es[i]}')
fark = np.diff(ea)
R(f'   adres adımları: {dict(Counter(fark.tolist()).most_common(12))}')
# tekrar: aynı adres kaç kez?
tekrar = Counter(ea.tolist())
R(f'   en çok okunan ofsetler: {[(hex(k - TABLO_VA), v) for k, v in tekrar.most_common(10)]}')

# ============================== C) ÇEVRİM YAPISI ==============================
R('C) ÇEVRİM YAPISI (33.934-periyot testi):')
bins = (en - 67_000_000) // 33934
bin_say = Counter(bins.tolist())
R(f'   33.934-bin sayısı: {len(bin_say)} · kaplama {sum(1 for b in range(int(bins.max()) + 1) if b in bin_say)}/{int(bins.max()) + 1}')
R(f'   bin başına okuma: {sorted(Counter(bin_say.values()).items())[:8]}')
# alternatif periyotlar: FFT yerine — toplam okuma / talimat
R(f'   yoğunluk: {len(en) / 5_000_000:.2f} okuma/bin talimat')
# periyodun kendisini bul: ardışık okuma aralıklarının korelasyonu
d = np.diff(en)
R(f'   talimat aralıkları (ilk 20): {d[:20].tolist()}')
R(f'   aralık dağılımı: {dict(Counter(d.tolist()).most_common(10))}')
# büyük sıçramalar = çevrim sınırları
buyuk = np.where(d > 10000)[0]
R(f'   >10K sıçrama sayısı: {len(buyuk)}')
if len(buyuk) > 2:
    sinir = [en[0]] + [en[i + 1] for i in buyuk]
    cevrim_uzunluk = np.diff(sinir)
    R(f'   çevrim uzunlukları: {cevrim_uzunluk.tolist()[:16]}')
    R(f'   çevrim başına okuma: '
      + str([int(bins_list) for bins_list in []] if False else
            [int(((en >= sinir[i]) & (en < sinir[i + 1])).sum())
             for i in range(min(12, len(sinir) - 1))]))

# ============================== D) TABLO İÇERİĞİ ==============================
R('D) OKUNAN DEĞERLER (statik tablo):')
degerler = Counter()
for i in range(len(en)):
    o = int(ea[i]) - BASE
    v = DUMP[o] if es[i] == 1 else \
        int.from_bytes(DUMP[o:o + min(es[i], 4)], 'little')
    degerler[v] += 1
R(f'   değer dağılımı (ilk 12): {degerler.most_common(12)}')

# ============================== E) GEÇ-DİZİ KARŞILAŞTIRMA =====================
R('E) YAPISAL KARŞILAŞTIRMA:')
R('   erken (#67-72M): ' +
  f'{len(en):,} okuma · {len(set(ea.tolist()))} tekil adres · '
  f'{len(en) / 5_000_000:.1f}/bin-talimat')
R('   geç (#140-141,3M — V395-2): 25.436 okuma · ~78 çevrim · '
  '326 okuma/çevrim · T4 sayac-birebir')
erken_cevrim = len(en) / (len(buyuk) + 1) if len(buyuk) else 0
R(f'   erken çevrim sayısı: {len(buyuk) + 1} · okuma/çevrim: {erken_cevrim:.0f}')

SONUC['erken'] = {'say': int(len(en)), 'ilk': int(en[0]), 'son': int(en[-1]),
                  'tekil_adres': len(set(ea.tolist())),
                  'boyut': dict(Counter(es.tolist()))}
SONUC['ofset_histogram'] = {hex(k): v for k, v in sorted(Counter(ofs.tolist()).items())}
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_early_10aa.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_early_10aa.json')
