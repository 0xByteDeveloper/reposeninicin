#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V461e: #1/#11 yazıcı anı TAM kayıt bağlamı — 126 tur × 8 kolon.
p[2]=EAX (k11 yazıcı değeri) · p[4]=ECX (k1 yazıcı değeri beklenir).
Amaç: k1 = 0x2|(b<<2) bayrağının ve k11-X'in kaynağı.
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
# kanal sırasına göre yazımlar: her tur 17 yazma, #1 ve #11'in insn'leri
kanal_insn = {}
for r in yaz:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i) if i is not None else -1
    if 0 <= t < 126:
        kanal_insn.setdefault(t, []).append((r[0], int(r[3], 16)))

istenen = {}
for t in range(126):
    g = kanal_insn.get(t, [])
    if len(g) >= 11:
        istenen[g[0][0]] = ('k1', t)     # ilk yazma = #1
        istenen[g[10][0]] = ('k11', t)   # 11. yazma = #11

bag = {}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if p and p[0].isdigit():
            n = int(p[0])
            if n in istenen or (n + 1) in istenen:
                bag[n] = p

k1_ctx, k11_ctx = {}, {}
for (n_ev, ad) in [(k, v) for k, v in istenen.items()]:
    # event-insn = tamiz-insn + 1 → yazıcı satırı n_ev-1
    s = bag.get(n_ev - 1)
    if not s:
        continue
    kolonlar = [int(x, 16) for x in s[2:10]]
    if ad[0] == 'k1':
        k1_ctx[ad[1]] = (n_ev, kolonlar)
    else:
        k11_ctx[ad[1]] = (n_ev, kolonlar)

print('k1 yazıcı satırı doğrulama (p[4]=ECX=değer olmalı):')
for t in (0, 1, 2, 3):
    if t in k1_ctx:
        n, k = k1_ctx[t]
        print(f'  t={t}: insn {n-1} · kolonlar {[hex(x) for x in k]}')
print('k11 yazıcı satırı doğrulama (p[2]=EAX=değer):')
for t in (0, 1, 2, 3):
    if t in k11_ctx:
        n, k = k11_ctx[t]
        print(f'  t={t}: insn {n-1} · kolonlar {[hex(x) for x in k]}')

# X dizisi (k11 p[4]) ve k1 bayrağı kaynağı
X = {}
for t, (n, k) in k11_ctx.items():
    X[t] = k[2]  # p[4] (kolon index 2 in s[2:10])
xs = [X.get(t) for t in range(126)]
print('\nX dizisi (k11 p[4]):', [hex(v) if v is not None else '?'
                                  for v in xs[:40]])
print('X değer dağılımı:', Counter(v for v in xs if v is not None))

# k1: hangi kolon 0x2/0x6 taşıyor?
k1_flag_kolon = {}
for t, (n, k) in k1_ctx.items():
    for ci, v in enumerate(k):
        if v in (0x2, 0x6):
            k1_flag_kolon.setdefault(ci, Counter())[v] += 1
print('k1 bağlamında 0x2/0x6 taşıyan kolonlar:',
      {ci: dict(c) for ci, c in k1_flag_kolon.items()})

# k1 kolon-4 (ECX?) dizisi
k1c4 = [k1_ctx[t][1][2] if t in k1_ctx else None for t in range(126)]
print('k1 p[4] dizisi:', [hex(v) if v is not None else '?'
                           for v in k1c4[:40]])

# X bit analizi
bits = {b: ''.join(str((v >> b) & 1) for v in xs if v is not None)
        for b in range(8)}
for b in (0, 2, 4):
    print(f'X.bit{b}: {bits[b][:60]}')

json.dump({
    'X_dizisi': [hex(v) if v is not None else None for v in xs],
    'k1_p4': [hex(v) if v is not None else None for v in k1c4],
    'k1_baglam': {str(t): [hex(x) for x in k] for t, (n, k) in k1_ctx.items()},
    'k11_baglam': {str(t): [hex(x) for x in k] for t, (n, k) in k11_ctx.items()},
}, open(f'{W}/v461e_yazici_baglami.json', 'w'), indent=1)
print('→ v461e_yazici_baglami.json')
