#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461g: 0x2f7f00 tablosu — 126 baytlık kontrol tablosunun içeriği.
#12 = 0x2f7f00+t (V458) → tablo satır işaretçisi. Okuma olaylarından
tabloyu kur; X (k11-ECX) ve k1-bayrağı tablo baytlarıyla eşleşiyor mu?
"""
import bisect
import gzip
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16)))
bolge = [x for x in disp if BAS <= x[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
n_dizi = [x[0] for x in bolge]
sp = disp[-1][0]


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


oku = json.load(open(f'{W}/v445u1_olay_okuma.json'))
# 1) tablo bölgesi okumaları [0x2f7f00, 0x2f7f80)
tablo = defaultdict(list)   # offset -> [(t, value)]
for r in oku:
    a = int(r[1], 16)
    if 0x2f7f00 <= a < 0x2f7f80:
        i = pencere(r[0])
        t = tur_of(i) if i is not None else -1
        if 0 <= t < 126:
            tablo[a - 0x2f7f00].append((t, int(r[3], 16)))

print(f'tablo bölgesi okunan ofset sayısı: {len(tablo)}')
# hangi ofset hangi turlarda okunuyor?
for off in sorted(tablo)[:20]:
    ts = [t for t, v in tablo[off]]
    print(f'  +{off}: {len(ts)} okuma · t örnek {ts[:8]} · değerler '
          f'{[hex(v) for _, v in tablo[off][:4]]}')

# 2) X ve k1 dizileriyle karşılaştırma
e = json.load(open(f'{W}/v461e_yazici_baglami.json'))
X = [int(v, 16) if v else None for v in e['X_dizisi']]
k1 = [int(v, 16) if v else None for v in e['k1_p4']]

# X = tablo[t]? (her tur t. ofset okunuyorsa)
eslesme_x, eslesme_k1 = 0, 0
toplam = 0
for t in range(126):
    off = t
    if off in tablo:
        vs = [v for tt, v in tablo[off] if tt == t]
        if vs:
            toplam += 1
            if vs[-1] == X[t]:
                eslesme_x += 1
            if vs[-1] == k1[t] or (vs[-1] & 0x6) == k1[t]:
                eslesme_k1 += 1
print(f'\nX == tablo[t]: {eslesme_x}/{toplam}')
print(f'k1 ~ tablo[t]: {eslesme_k1}/{toplam}')

# 3) geniş tarama: hangi ofset-indeksleme X'i açıklıyor?
for ad, dizi in (('X', X), ('k1', k1)):
    for delta in range(-4, 5):
        for msk in (0xff, 0x15, 0x6, 0x14):
            uy = 0
            n = 0
            for t in range(126):
                off = t + delta
                if off in tablo:
                    vs = [v for tt, v in tablo[off] if tt == t]
                    if vs:
                        n += 1
                        if (vs[-1] & msk) == (dizi[t] & msk):
                            uy += 1
            if n >= 100 and uy / n > 0.9:
                print(f'{ad} & {hex(msk)} == tablo[t{delta:+d}]: {uy}/{n}')

# 4) tablo ham dökümü (t=0..125 için son okunan değer)
satir = []
for t in range(126):
    vs = [v for tt, v in tablo.get(t, []) if tt == t]
    satir.append(vs[-1] if vs else None)
print('\ntablo[t] dökümü:', [hex(v) if v is not None else '?'
                              for v in satir[:42]])
json.dump({'tablo': [hex(v) if v is not None else None for v in satir],
           'okuma_sayisi': {str(k): len(v) for k, v in tablo.items()}},
          open(f'{W}/v461g_tablo.json', 'w'), indent=1)
