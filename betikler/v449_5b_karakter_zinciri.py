#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-5b: KARAKTER HESAP ZİNCİRİ — tur-0 son 200 talimatın EDX evrimi.

Karakter yazıcı 0x10593048 tur+22.033'te çalışıyor; karakter EDX low-byte.
GERİYE DOĞRU: karakter yazımından önceki talimatlar penceresinde EDX'in
son değişimleri — karakteri ÜRETEN son işlem zinciri (yazmaç izi).
Ayrıca: aynı pencerede ECX/EAX (veri düzlemi) davranışı + eip dizisi
(handler kimliği) — tur programının karakter-segmenti.
Çıktı: v449_5b_karakter_zinciri.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
TUR_BAS = 123231316
KONUM = 22033          # karakter talimatının tur-içi konumu
PENCERE = 400          # önceki talimat sayısı

hedef_basla = TUR_BAS + KONUM - PENCERE
hedef_bitir = TUR_BAS + KONUM + 4
satirlar = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        n = int(p[0])
        if n < hedef_basla:
            continue
        if n > hedef_bitir:
            break
        satirlar.append(p)
print(f'pencere [{hedef_basla:,}, {hedef_bitir:,}]: {len(satirlar)} talimat')

REG = ['eip', 'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']


def fark(a, b):
    return [REG[i] for i in range(1, 9) if a[i] != b[i]]


# EDX değişim noktaları
edx_degisim = []
for i in range(1, len(satirlar)):
    if satirlar[i][5] != satirlar[i-1][5]:
        edx_degisim.append((int(satirlar[i][0]), satirlar[i-1][5],
                            satirlar[i][5],
                            fark(satirlar[i-1], satirlar[i])))
print(f'\nEDX değişim sayısı: {len(edx_degisim)}')
print('SON 12 EDX değişimi (karakter yazımına en yakın):')
for n, eski, yeni, diger in edx_degisim[-12:]:
    print(f'  #{n:,}: edx {eski} → {yeni} (aynı talimatta: {diger})')

# son 30 talimat — tam yazmaç tablosu
print('\nSON 30 talimat (karakter yazımı dahil):')
for p in satirlar[-30:]:
    print(f'  #{p[0]}: eip={p[1]} eax={p[2]} ebx={p[3]} ecx={p[4]} '
          f'edx={p[5]} esi={p[6]} edi={p[7]} ebp={p[8]} esp={p[9]}')

# eip dizisi — karakter-segmenti handler zinciri
print('\nkarakter yazımından önceki 40 eip:')
print(' → '.join(p[1] for p in satirlar[-41:-1]))

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'pencere': [hedef_basla, hedef_bitir],
 'edx_degisim_son12': [
  {'insn': n, 'eski': e, 'yeni': y, 'diger': d}
  for n, e, y, d in edx_degisim[-12:]],
 'son_30': [
  {'insn': p[0], 'eip': p[1], 'eax': p[2], 'ebx': p[3], 'ecx': p[4],
   'edx': p[5], 'esi': p[6], 'edi': p[7], 'ebp': p[8], 'esp': p[9]}
  for p in satirlar[-30:]],
 'onceki_40_eip': [p[1] for p in satirlar[-41:-1]],
}
json.dump(SONUC, open(f'{W}/v449_5b_karakter_zinciri.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
