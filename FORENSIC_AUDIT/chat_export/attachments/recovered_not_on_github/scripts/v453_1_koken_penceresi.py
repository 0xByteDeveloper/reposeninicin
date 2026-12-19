#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-1: KARAKTER DEĞERİNİN KÖKENİ — +5901 yazı penceresi çıkarımı.

char[t] veri düzlemine +5901'de giriyor (0x1074e857 → 0x2f7108, u16,
değer==char 126/126). Bu betik izden TEK geçişle:
  1) her turda +5901 yazısının iz satırı (olay insn - 1) öncesi 80 +
     sonrası 3 satırı çeker (değerin doğuş penceresi);
  2) üretim okuması (+23512) ile tur sonu arasındaki EBX düşük-bayt
     geçişlerini kaydeder (bl c0→cc güncellemesinin geri-alınma noktası);
  3) t-imlecin (ECX=0x2f7f00+t) pencere içindeki görünümlerini işaretler.
Çıktı: v453_1_koken_penceresi.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
TUR, ADIM, N = 123231316, 33488, 126
t0 = time.time()

C = json.load(open(f'{W}/v452_1_iz_cekirdek.json'))
mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]

# hedef: her turda offset 5901 YAZ olayının insni
g5901 = {}
for t in range(N):
    for e in C['boru_hatti'][str(t)]:
        if e.get('offset') == 5901 and e['tip'] == 'YAZ':
            g5901[t] = e['insn']
            break
print(f'+5901 yazı insni: {len(g5901)}/126 tur')

uretim = {t: C['uretim_okuma'][str(t)][0]['insn'] for t in range(N)}

# iz geçişi
aralik = []
for t in range(N):
    if t in g5901:
        w = g5901[t] - 1          # iz satırı
        aralik.append((w - 80, w + 3, t))
aralik.sort()
aranan_min = aralik[0][0]
aranan_max = max(a[1] for a in aralik)
print(f'pencere aralıkları: {len(aralik)} · insn {aranan_min:,}..{aranan_max:,}')

pencere = {t: [] for t in g5901}     # tur → satırlar
ebx_gecis = {t: [] for t in range(N)}  # tur → EBX değişim satırları
ai = 0
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    onceki = None                     # (insn, ebx, eip) — akış satırı
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < aranan_min - 1:
            continue
        # EBX geçiş takibi: üretim okuması ile tur sonu arasında
        if n > aranan_max:
            break
        alan = line.split()
        ebx = alan[3]
        if onceki is not None:
            t_now = (n - 1 - TUR) // ADIM
            if 0 <= t_now < N and onceki[0] >= uretim.get(t_now, 0):
                if ebx != onceki[1]:
                    ebx_gecis[t_now].append(
                        {'insn': n, 'offset': n - TUR - t_now * ADIM,
                         'eip': alan[1], 'eski': onceki[1], 'yeni': ebx})
        onceki = (n, ebx, alan[1])
        # pencere doldurma
        while ai < len(aralik) and aralik[ai][1] < n:
            ai += 1
        for k in range(ai, min(ai + 3, len(aralik))):
            b, s, t = aralik[k]
            if b <= n <= s:
                pencere[t].append(alan)
                break
print(f'satırlar: {sum(len(v) for v in pencere.values()):,} pencere · '
      f'{sum(len(v) for v in ebx_gecis.values()):,} EBX geçişi '
      f'({time.time()-t0:.0f} sn)')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'g5901_insn': g5901,
    'pencereler': {str(t): pencere[t] for t in sorted(pencere)},
    'ebx_gecisleri': {str(t): ebx_gecis[t] for t in range(N)},
}, open(f'{W}/v453_1_koken_penceresi.json', 'w'), indent=0)
import os
print(f"v453_1_koken_penceresi.json "
      f"{os.path.getsize(f'{W}/v453_1_koken_penceresi.json')/1e6:.1f} MB")

# hızlı bakış: tur-1 penceresi son 12 satır + EBX geçiş özeti
p = pencere.get(1, [])
print('\n=== TUR-1 +5901 YAZI ÖNCESİ SON 12 SATIR ===')
for r in p[-12:]:
    print(' ', r)
for t in (1, 50):
    g = ebx_gecis[t]
    print(f'\ntur {t} EBX geçişleri (okuma sonrası): {len(g)}')
    for x in g[:6]:
        print(f"  +{x['offset']} eip {x['eip']} {x['eski']}→{x['yeni']}")
