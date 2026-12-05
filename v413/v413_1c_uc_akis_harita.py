#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1c: ÜÇ AKIŞ BÖLGESİNİN HASSAS HARİTASI + ZAMAN-ÖRMESİ.
Q1: 256B granülerlik — akışların kesin aralıkları
Q2: üç akış paralel mi (zaman-örme) yoksa ardışık fazlar mı?
Q3: her akışın boyut Dağılımı (1B/4B fetch oranı = gramer oranı)
Q4: KEYLOG yazan-EIP'ler = fetch-site envanteri (EIP kanalı -1 döndü —
    EBX değişim noktaları fetch+decrypt yerleridir)
"""
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v413k1_img2_okuma.json'))
MZ_LO, MZ_HI = 120_550_000, 127_480_000
mz = [r for r in d if MZ_LO <= r[0] <= MZ_HI]

# Q1: kesintisiz adres segmentleri (>=256 okuma) — 16 bayt hizalı blok bazında
blok = Counter((int(r[1], 16) >> 4) << 4 for r in mz)
segler = []
cur = None
for b in sorted(blok):
    if cur and b == cur['son'] + 16 and blok[b] >= 1:
        cur['son'] = b
        cur['okuma'] += blok[b]
    else:
        if cur and cur['okuma'] >= 256:
            segler.append(cur)
        cur = {'bas': b, 'son': b, 'okuma': blok[b]}
if cur and cur['okuma'] >= 256:
    segler.append(cur)
print('--- Q1: kesintisiz okuma segmentleri (>=256 okuma) ---')
for s in segler:
    print(f"  [0x{s['bas']:08x}, 0x{s['son']+16:08x}) = {s['son']+16-s['bas']:,} B · {s['okuma']:,} okuma")

# Q2: zaman-örme — üç ana bölgenin 250k'lık kovalardaki payı
ANA = [(0x10700000, 0x10704000, 'A:0x1070xxxx'),
       (0x10b84000, 0x10b88000, 'B:0x10b84xxx'),
       (0x1057c000, 0x10580000, 'C:0x1057cxxx')]
kova_bolge = defaultdict(Counter)
for r in mz:
    a = int(r[1], 16)
    k = (r[0] // 250_000) * 250_000
    for lo, hi, ad in ANA:
        if lo <= a < hi:
            kova_bolge[k][ad] += 1
            break
    else:
        kova_bolge[k]['diger'] += 1
print('\n--- Q2: zaman-örme (250k kova) ---')
print(f"{'kova':>12} {'A(0x1070)':>10} {'B(0x10b84)':>11} {'C(0x1057c)':>11} {'diğer':>8}")
for k in sorted(kova_bolge):
    c = kova_bolge[k]
    print(f"#{k:>11,} {c.get(ANA[0][2],0):>10,} {c.get(ANA[1][2],0):>11,} "
          f"{c.get(ANA[2][2],0):>11,} {c.get('diger',0):>8,}")

# Q3: boyut dağılımı per bölge
print('\n--- Q3: boyut dağılımı ---')
for lo, hi, ad in ANA:
    b = Counter(r[2] for r in mz if lo <= int(r[1], 16) < hi)
    print(f'  {ad}: {dict(b)}')

# Q4: KEYLOG yazan-EIP envanteri
kl = json.load(open(f'{W}/v413k1_keylog.json'))
print(f'\n--- Q4: KEYLOG {len(kl):,} EBX değişimi ---')
print('kayıt formatı:', kl[0])
yazan = Counter(hex(r[1]) for r in kl)
print(f'benzersiz yazan-EIP: {len(yazan)} · top 12:')
for e, c in yazan.most_common(12):
    print(f'  {e}: {c:,}')
# ESI değerleri (akış işaretçileri) — yazan-EIP'e göre
esi_bolge = defaultdict(Counter)
for r in kl[:200000]:
    esi_bolge[hex(r[1])][(r[3] >> 16) << 16] += 1
print('\nyazan-EIP → ESI bölgesi (top 6 yazan):')
for e, c in yazan.most_common(6):
    print(f'  {e}: ESI bölgeleri {dict(esi_bolge[e].most_common(3))}')
