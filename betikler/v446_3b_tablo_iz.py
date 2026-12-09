#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-3b: TABLO DEĞERLERİNİN İZDE GÖRÜNÜM TESTİ (ikinci bölge koşulu).

Yöntem (Y427 — değer-izleme):
  Çizelge (0x1074848f, 12 bayt/blok: A, X, Y) değerlerini küme olarak
  topla; izdeki TÜM yazmaç değerlerini bu kümeyle karşılaştır.
  - KONTROL: b133-b197 A/X/Y değerleri yürüyüş penceresinde GÖRÜNMELİ
    (bölge tükendi — A-çizelge 65/65'ün iz tarafı kanıtı);
  - TEST: b198-b520 değerleri (a) yürüyüş penceresinde, (b) yeni faz
    penceresinde [120.489.888, 128.178.817] görünüyor mu?
    → yeni fazda görünen b198+ değeri = ikinci bölge etkisinin imzası.

Çıktı: v446_3b_tablo_iz_gorunum.json
"""
import gzip
import json
import struct
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


TABLO = 0x1074848f

# ---- küme kur ----
# değer → hangi blok/hane (aynı değer birden çok girişte olabilir — hepsi tut)
deger_map = defaultdict(set)
for k in range(120, 521):
    a, x, y = struct.unpack('<III', oku(TABLO + 12 * (k - 120), 12))
    for hane, v in (('A', a), ('X', x), ('Y', y)):
        if v:
            deger_map[v].add((k, hane))
print(f'küme: {len(deger_map):,} tekil değer (b120-b520 · 3 hane)')

# ---- iz tarama ----
PENCERELER = [
    ('yuruyus', 101_000_000, 120_489_888),      # yürüyüş bölgesi (iz başı-b197 komit)
    ('yeni_faz', 120_489_888, 128_178_818),     # stack-VM + mesaj + verdikt
]
gorunum = defaultdict(Counter)   # pencere → (blok, hane) → sayı
pencere_idx = 0
aktif = PENCERELER[0]
n_satir = 0

with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        while pencere_idx + 1 < len(PENCERELER) and n >= PENCERELER[pencere_idx + 1][1]:
            pencere_idx += 1
            aktif = PENCERELER[pencere_idx]
        if n < aktif[1]:
            continue
        for rv in (p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9]):
            v = int(rv, 16)
            eslesen = deger_map.get(v)
            if eslesen:
                for bk in eslesen:
                    gorunum[aktif[0]][bk] += 1
        n_satir += 1

print(f'iz: {n_satir:,} satır tarandı ({time.time()-t0:.0f} sn)')

# ---- özet ----
def bolge_ozet(pencere, lo, hi, etiket):
    g = gorunum[pencere]
    top = Counter()
    for (k, hane), c in g.items():
        if lo <= k <= hi:
            top[hane] += 1
    bloklar = sorted({k for (k, _h) in g if lo <= k <= hi})
    print(f'{pencere} · {etiket} (b{lo}-b{hi}): hane {dict(top)} · '
          f'{len(bloklar)} blok temsil edildi')
    return {'hane_sayisi': dict(top), 'blok_sayisi': len(bloklar),
            'bloklar': bloklar[:40] if len(bloklar) <= 40 else
                       [f'b{bloklar[0]}..b{bloklar[-1]}']}

ozet = {}
ozet['kontrol_yuruyus_b133_b197'] = bolge_ozet('yuruyus', 133, 197,
                                               'KONTROL (tüketildi)')
ozet['yeni_faz_b133_b197'] = bolge_ozet('yeni_faz', 133, 197,
                                        'kontrol-taşması?')
ozet['yeni_faz_b198_b299'] = bolge_ozet('yeni_faz', 198, 299,
                                        'TEST-1 (ilk tüketilmemiş)')
ozet['yeni_faz_b300_b419'] = bolge_ozet('yeni_faz', 300, 419,
                                        'TEST-2 (uzak bölge)')
ozet['yeni_faz_b420_b520'] = bolge_ozet('yeni_faz', 420, 520,
                                        'TEST-3 (çizelge ucu)')
ozet['yuruyus_b198_b520'] = bolge_ozet('yuruyus', 198, 520,
                                       'yürüyüşte b198+ (beklenen: yok)')

# en sık görünen b198+ değerleri (varsa)
g = gorunum['yeni_faz']
aday = [(c, k, h) for (k, h), c in g.items() if k >= 198]
aday.sort(reverse=True)
ozet['yeni_faz_b198_arti_en_sik'] = [
    {'blok': k, 'hane': h, 'gorunum': c} for c, k, h in aday[:12]]

json.dump({'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
           'tekil_deger': len(deger_map), 'ozet': ozet},
          open(f'{W}/v446_3b_tablo_iz_gorunum.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
