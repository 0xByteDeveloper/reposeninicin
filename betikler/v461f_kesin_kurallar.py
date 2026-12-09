#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461f: kesin kural testleri + okuma kaynağı + kusur konumları."""
import bisect
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
e = json.load(open(f'{W}/v461e_yazici_baglami.json'))
X = [int(v, 16) if v else None for v in e['X_dizisi']]
k1 = [int(v, 16) if v else None for v in e['k1_p4']]
mes = json.load(open(f'{W}/v445u1_ozet.json'))['olay_metin']
CH = [ord(c) for c in mes]

# 1) X.bit4 kesin kural
b4 = [(v >> 4) & 1 for v in X]
kural = all(b4[t] == (1 if (t % 8) in (1, 2, 3, 4, 5) else 0)
            for t in range(126))
print(f'X.bit4 == (t mod 8 ∈ {{1..5}}): {kural}')
yanlis = [t for t in range(126)
          if b4[t] != (1 if (t % 8) in (1, 2, 3, 4, 5) else 0)]
print(f'  kural dışı t: {yanlis}')
print(f'  gerçek b4 (t mod 8 tablosu): {[b4[t] for t in range(16)]}')

# 2) X.bit2 ve k1.bit2 periyot-kusur analizi
b2x = [(v >> 2) & 1 for v in X]
fk1 = [(v >> 2) & 1 for v in k1]
for ad, dizi in (('X.bit2', b2x), ('k1.flag', fk1)):
    en_iyi = None
    for P in range(2, 64):
        kusur = [t for t in range(126 - P) if dizi[t] != dizi[t + P]]
        if en_iyi is None or len(kusur) < len(en_iyi[2]):
            en_iyi = (P, len(kusur), kusur)
    print(f'{ad}: en iyi periyot {en_iyi[0]} · {len(en_iyi[2])} kusur · '
          f'kusur konumları {en_iyi[2][:20]}')

# 3) karakterle XOR/bağıntı taraması (k1.flag ve X.bit2)
print('\nkarakter bağıntı taraması:')
for ad, dizi in (('k1.flag', fk1), ('X.bit2', b2x), ('X.b4', b4)):
    for bit in range(8):
        uy = sum(1 for t in range(126) if dizi[t] == ((CH[t] >> bit) & 1))
        if uy >= 95 or uy <= 31:
            print(f'  {ad} == c.bit{bit}: {uy}/126')

# 4) okuma bağlamı: k11 yazımından önceki son okumalar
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
yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
# k11 yazım insn'leri (tur bazında)
kanal_insn = {}
for r in yaz:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i) if i is not None else -1
    if 0 <= t < 126:
        kanal_insn.setdefault(t, []).append((r[0], int(r[3], 16)))
k11_insn = {t: g[10][0] for t, g in kanal_insn.items() if len(g) >= 11}
k1_insn = {t: g[0][0] for t, g in kanal_insn.items() if len(g) >= 1}

# okuma olaylarını insn sırasına göre indeksle
oku_n = [r[0] for r in oku]
print('\nk11 yazımından önceki 6 okuma (t=0..5):')
for t in range(6):
    n_ev = k11_insn.get(t)
    if not n_ev:
        continue
    i = bisect.bisect_left(oku_n, n_ev)
    ons = oku[max(0, i - 6):i]
    print(f'  t={t} X={hex(X[t])} önceki okumalar:')
    for r in ons:
        eip_ek = f' (eip {r[4]})' if len(r) > 4 else ''
        print(f'    insn {r[0]} · {r[1]} ← {hex(int(r[3],16))}{eip_ek}')
