#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461j: 0x2f70f8 ve 0x2f710c hücrelerinin yazarları — kanal kökü.
#1 = [0x2f70f8] kopyası · #11 = [0x2f710c] kopyası (V461i kanıtı).
Bu hücrelere yazan talimatlar kim? Değer nereden geliyor?
"""
import bisect
import gzip
import json
from collections import Counter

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


yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
for hucre, ad in ((0x2f70f8, '#1-kaynak 0x2f70f8'),
                  (0x2f710c, '#11-kaynak 0x2f710c')):
    yazarlar = Counter()
    degerler = Counter()
    tur_yaz = {}
    for r in yaz:
        if int(r[1], 16) != hucre:
            continue
        i = pencere(r[0])
        t = tur_of(i) if i is not None else -1
        if 0 <= t < 126:
            yazarlar[r[4] if len(r) > 4 else '?'] += 1
            degerler[int(r[3], 16)] += 1
            tur_yaz.setdefault(t, []).append((r[0], int(r[3], 16),
                                              r[4] if len(r) > 4 else '?'))
    print(f'\n=== {ad}: {sum(yazarlar.values())} yazma/126 tur ===')
    print(f'  yazarlar: {yazarlar.most_common(6)}')
    print(f'  değerler: {[ (hex(v), c) for v, c in degerler.most_common(8)]}')
    # tur başına ilk yazma örneği
    ornek = {}
    for t in sorted(tur_yaz)[:6]:
        print(f'  t={t}: {[(hex(v), e) for _, v, e in tur_yaz[t][:3]]}')
    # 0x2/0x6 yazanların tur dağılımı (0x2f70f8 için)
    if hucre == 0x2f70f8:
        k1_turlar = [t for t in tur_yaz
                     if any(v in (0x2, 0x6) for _, v, _ in tur_yaz[t])]
        print(f'  0x2/0x6 yazılan tur sayısı: {len(k1_turlar)}')

# 0x2f70f8'e 0x2/0x6 yazan talimatın bağlamı (t=0)
hedef_insns = []
for r in yaz:
    if int(r[1], 16) == 0x2f70f8 and int(r[3], 16) in (0x2, 0x6):
        i = pencere(r[0])
        t = tur_of(i) if i is not None else -1
        if t in (0, 1, 2):
            hedef_insns.append((t, r[0], r[4], int(r[3], 16)))
print('\n0x2f70f8 ← 0x2/0x6 yazımları (t=0..2):')
for t, n, eip, v in hedef_insns[:6]:
    print(f'  t={t} insn {n} · eip {eip} · değer {hex(v)}')
