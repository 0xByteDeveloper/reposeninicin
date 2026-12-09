#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461d: bit periyotları + yazıcı anı VM bağlamı (tamiz kolonları)."""
import bisect
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v461_acik_kanallar.json'))
k1 = d['kanal_1']['dizi']
k11 = d['kanal_11']['dizi']

# 1) bit dizilerinin kesin periyotları
for ad, dizi in (('k1.bit2', [(v >> 2) & 1 for v in k1]),
                 ('k11.bit2', [(v >> 2) & 1 for v in k11]),
                 ('k11.bit4', [(v >> 4) & 1 for v in k11]),
                 ('k11.bit7', [(v >> 7) & 1 for v in k11])):
    ps = [P for P in range(1, 64)
          if all(dizi[t] == dizi[t + P] for t in range(len(dizi) - P))]
    print(f'{ad}: periyotlar {ps} · örnek {"".join(map(str, dizi[:21]))}')

# 2) yazıcı anı bağlamı: #11 yazımlarının insn numaraları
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
hedef_insn = {}   # t -> (kanal, insn_no)
for r in yaz:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i) if i is not None else -1
    if 0 <= t < 126:
        v = int(r[3], 16)
        if v in (0x83, 0x87, 0x93, 0x97):
            hedef_insn.setdefault(t, {})['k11'] = r[0]
        if v in (0x2, 0x6):
            hedef_insn.setdefault(t, {})['k1'] = r[0]

# 3) tamizden yazma anı satırları (ilk 8 tur)
istenen = set()
for t in range(8):
    for kk in ('k1', 'k11'):
        if t in hedef_insn and kk in hedef_insn[t]:
            istenen.add(hedef_insn[t][kk])
bag = {}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if p and p[0].isdigit() and int(p[0]) in istenen:
            bag[int(p[0])] = p
print('\nyazma anı tamiz satırları (n, eip, 8 kolon):')
for t in range(8):
    for kk in ('k1', 'k11'):
        if t in hedef_insn and kk in hedef_insn[t]:
            n = hedef_insn[t][kk]
            if n in bag:
                print(f'  t={t} {kk}: {" ".join(bag[n][:10])}')

# 4) yazma anından ÖNCEKİ 3 satır (değerin doğuşu)
onceler = set()
for t in (0, 1, 2):
    for kk in ('k1', 'k11'):
        if t in hedef_insn and kk in hedef_insn[t]:
            n0 = hedef_insn[t][kk]
            onceler.update(range(n0 - 4, n0 + 1))
satirlar = {}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if p and p[0].isdigit():
            n = int(p[0])
            if n in onceler:
                satirlar[n] = p
for t in (0, 1):
    for kk in ('k1', 'k11'):
        if t in hedef_insn and kk in hedef_insn[t]:
            n0 = hedef_insn[t][kk]
            print(f'\n  t={t} {kk} (insn {n0}) önceki satırlar:')
            for n in sorted(satirlar):
                if n0 - 4 <= n <= n0:
                    print('   ', ' '.join(satirlar[n][:10]))
