#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V448-2: YÜRÜYÜŞ-FAZI DİSPATCH PROGRAMI — bölge-dışı 3.575 dispatch.

V447-3: dispatch makinesi tüm izde çalışıyor (11.248 L2 = 9.376 stack-VM
+ 1.872 yürüyüş). BU BETİK bölge-dışı dispatch'lerin yapısını çıkarır:
  1) bölge-dışı dispatch'lerin insn dağılımı (yürüyüş vs mesaj fazı);
  2) hedef dizisi — periyodik mi? blok komitleriyle hizalanıyor mu?
  3) 79 komitin insn konumlarıyla dispatch dönemlerinin çaprazı;
  4) yürüyüş programının handler tekrar yapısı.
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058   # tur bölgesi

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP:
            disp.append((int(p[0]), 'L1', int(p[7], 16)))
        elif eip == L2_DISP:
            disp.append((int(p[0]), 'L2', int(p[6], 16)))

dis = [d for d in disp if not (BAS <= d[0] <= SON)]
print(f'bölge-dışı dispatch: {len(dis):,}')
# insn dağılımı
pencere = Counter()
for n, k, h in dis:
    if n < 120_489_888:
        pencere['yürüyüş (<120.49M)'] += 1
    elif n < 123_230_564:
        pencere['arabet (120.49M-123.23M)'] += 1
    else:
        pencere['epilog (>127.45M)'] += 1
print('dağılım:', dict(pencere))

# hedef tekrar yapısı (yürüyüş penceresi)
yur = [d for d in dis if d[0] < 123_230_564]
hedef_sayac = Counter(h for _n, _k, h in yur)
print(f'\nyürüyüş+arabet dispatch: {len(yur):,} · tekil hedef: '
      f'{len(hedef_sayac)} · en sık: {hedef_sayac.most_common(8)}')

# periyodiklik: hedef dizisi otokorelasyon (kısa dizi — kaba)
H = [h for _n, _k, h in yur]
N = len(H)
if N > 100:
    en_iyi = (0, 0)
    for lag in range(2, min(600, N // 3)):
        top = sum(1 for i in range(N - lag) if H[i] == H[i + lag])
        r = top / (N - lag)
        if r > en_iyi[1]:
            en_iyi = (lag, r)
    print(f'otokorelasyon en iyi lag: {en_iyi[0]} · {en_iyi[1]:.3f}')
    # katman dizisi
    K = [k for _n, k, _h in yur]
    g = sum(1 for i in range(1, N) if K[i] != K[i - 1])
    print(f'katman geçişi: {g}')

# komitlerle hizalama
kl = json.load(open(f'{W}/v445u1_keylog.json'))
# v443 commit listesi
v443 = json.load(open(f'{W}/v443_1_b193_test.json'))
commitler = [c[0] for c in v443['iz']['commitler']]
print(f'\nkomit sayısı (iz penceresi): {len(commitler)}')
# her komit sonrası ilk dispatch'e uzaklık
yakın = []
for c in commitler:
    sonraki = [n for n, _k, _h in dis if n > c]
    if sonraki:
        yakın.append((sonraki[0] - c, sonraki[0]))
uzaklik = Counter(u for u, _n in yakın)
print('komit→ilk-dispatch uzaklık dağılımı:', uzaklik.most_common(8))

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolge_disi_dispatch': len(dis),
    'pencere_dagilimi': dict(pencere),
    'yuruyus_tekil_hedef': len(hedef_sayac),
    'yuruyus_hedef_en_sik': [[hex(h), c] for h, c in
                             hedef_sayac.most_common(12)],
    'otokorelasyon_en_iyi': en_iyi if N > 100 else None,
    'komit_dispatch_uzaklik': [[u, c] for u, c in uzaklik.most_common(10)],
}
json.dump(SONUC, open(f'{W}/v448_2_yuruyus_dispatch.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
