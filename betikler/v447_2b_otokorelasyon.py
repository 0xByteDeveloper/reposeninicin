#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V447-2b: DISPATCH HEDEF DİZİSİ OTOKORELASYONU — VM programı döngüsel mi?

29.989 dispatch (döngü bölgesi [123.230.564, 127.450.058]) hedef dizisi
için gecikme (lag) taraması: doğru periyotta eşleşme oranı ~%100.
Ayrıca: tur sayısı çıkarımı + tur-içi hedef tekrar yapısı.
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

hedefler = []       # (insn, hedef)
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP:
            hedefler.append((int(p[0]), int(p[7], 16), 'L1'))
        elif eip == L2_DISP:
            hedefler.append((int(p[0]), int(p[6], 16), 'L2'))

BAS, SON = 123_230_564, 127_450_058
seq = [(h, k) for (n, h, k) in hedefler if BAS <= n <= SON]
H = [h for h, _k in seq]
K = [k for _h, k in seq]
N = len(H)
print(f'dizide {N:,} dispatch')

# ---- otokorelasyon (kaba tarama + ince arama) ----
def eslesme(lag):
    top = sum(1 for i in range(N - lag) if H[i] == H[i + lag])
    return top / (N - lag)

# aday lag'ler: tur uzunluğu ~ N/127 ≈ 236 civarı
adaylar = sorted(set(list(range(200, 320)) + [N // 127, N // 126, N // 128]))
en_iyi = (0, 0)
for lag in adaylar:
    r = eslesme(lag)
    if r > en_iyi[1]:
        en_iyi = (lag, r)
print(f'kaba tarama en iyi lag: {en_iyi[0]} · eşleşme {en_iyi[1]:.3f}')

# ince arama: en iyi civarında ±3 tam kapsam + 1096'lık katmanlar
for lag in range(max(1, en_iyi[0] - 3), en_iyi[0] + 4):
    r = eslesme(lag)
    print(f'  lag {lag}: {r:.4f}')

# 1096'ın bölen/katları da test (anahtar döngüsü 1096 kayıt):
for lag in (1096 // 4, 1096 // 3, 1096 // 2, 1096, N // 1096 * 1096):
    if 0 < lag < N - 10:
        print(f'  özel lag {lag}: {eslesme(lag):.4f}')

# ---- tam periyot taraması: eşleşme > %95 olan tüm lag'ler ----
iyi_lagler = []
for lag in range(50, 2000):
    r = eslesme(lag)
    if r > 0.95:
        iyi_lagler.append((lag, round(r, 4)))
print(f'eşleşme >%95 lag sayısı: {len(iyi_lagler)}')
print('ilk 15:', iyi_lagler[:15])

# ---- katman dizisi periyodu ----
def k_eslesme(lag):
    top = sum(1 for i in range(N - lag) if K[i] == K[i + lag])
    return top / (N - lag)
if iyi_lagler:
    pl = iyi_lagler[0][0]
    print(f'katman dizisi lag {pl}: {k_eslesme(pl):.4f}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolge_dispatch': N,
    'kaba_en_iyi': en_iyi,
    'iyi_lagler_95': iyi_lagler[:40],
    'katman_eslesme': (k_eslesme(iyi_lagler[0][0])
                       if iyi_lagler else None),
    'tur_sayisi_aday': (N // iyi_lagler[0][0] if iyi_lagler else None),
}
json.dump(SONUC, open(f'{W}/v447_2b_otokorelasyon.json', 'w'), indent=1)
print(f'tamam ({time.time()-t0:.0f} sn)')
