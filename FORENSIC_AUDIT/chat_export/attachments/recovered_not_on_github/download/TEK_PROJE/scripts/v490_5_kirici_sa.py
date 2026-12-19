#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 5 — S-KIRIMI FINAL: 2-gram skor + simulated annealing.

Skor: korpus 2-gram (Mobware dll stringleri + delta + .rdata — 9216 çeşit)
SA: sıcaklık düşüşlü kabul; 60 restart; kanıt 9 çıpa sabit.
"""
import struct, json, pickle, random, math
from collections import Counter, defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW + 0x600000]

tablo = []; i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i + 2] == 0x00 and 0x40 <= dd[i + 1]:
        j = i + 3; offs = []; ok = True
        while True:
            if j + 2 > len(dd): ok = False; break
            v = struct.unpack_from('<H', dd, j)[0]
            if v == 0: break
            if not (0 < v < 0x800) or (offs and not (offs[-1] < v)): ok = False; break
            offs.append(v); j += 2
            if len(offs) > 100: ok = False; break
        if ok and len(offs) >= 2:
            tablo.append({'va': DATA_VA + i, 'pool': DATA_VA + j + 2, 'offs': offs})
            i = j + 2 + offs[-1]; continue
    i += 1
kayitlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir) - 1):
        va_b = t['pool'] + sinir[k]; va_s = t['pool'] + sinir[k + 1]; n = va_s - va_b
        if n <= 0 or va_b - DATA_VA + n > len(dd): continue
        sv = [dd[va_b - DATA_VA + q] ^ CYCLE[(va_b + q) % 8] for q in range(n)]
        pos = 0
        for e in range(len(sv) + 1):
            if e == len(sv) or sv[e] == 0:
                if e - pos >= 3:
                    kayitlar.append({'va': va_b + pos, 'sv': sv[pos:e], 'tablo': t['va']})
                pos = e + 1
print(f'kayıt {len(kayitlar)} char {sum(len(r["sv"]) for r in kayitlar)}')

# korpus 2-gram
M = pickle.load(open('/home/z/my-project/scripts/v490_korpus_model.pkl', 'rb'))
c2 = defaultdict(float)
for k, v in M['c2'].items():
    c2[k] = v
TOT2 = sum(c2.values())
c1 = Counter({k: v for k, v in M['c1'].items() if k != 0})

# hedef 2-gram dizisi
bigrams = []
for r in kayitlar:
    sv = r['sv']
    for q in range(len(sv) - 1):
        if sv[q] and sv[q + 1]:
            bigrams.append((sv[q], sv[q + 1]))
print('hedef 2-gram:', len(bigrams))

def skor(Sinv):
    t = 0.0
    for a, b in bigrams:
        p = Sinv.get(a, 0); q = Sinv.get(b, 0)
        if p == 0 or q == 0:
            continue
        v = c2.get(bytes((p, q)), 0.0)
        t += math.log((v + 1.0) / (TOT2 + 1.0))
    return t

# artımlı: x → hangi 2-gram pozisyonlarında
x2pos = defaultdict(list)
for gi, (a, b) in enumerate(bigrams):
    x2pos[a].append(gi)
    x2pos[b].append(gi)
    if a == b:
        x2pos[a].append(gi)

SABIT = {0x16: '%', 0x34: 's', 0x32: ',', 0x33: ' ', 0x10: '.',
         0x0B: '0', 0x37: 'f', 0x24: 'p', 0x03: 'x'}
sabit = set(SABIT)
xf = Counter()
for r in kayitlar:
    for x in r['sv']:
        if x: xf[x] += 1
X_DEG = sorted(xf.keys())

def baseline(rast=0.0):
    sirali = sorted(X_DEG, key=lambda x: -xf[x])
    kullanilmis = set(ord(c) for c in SABIT.values())
    avail = [c for c, _ in c1.most_common() if c not in kullanilmis]
    Sinv = {x: ord(SABIT[x]) for x in sabit}
    for ix, x in enumerate(sirali):
        if x in sabit: continue
        if rast and avail and random.random() < rast:
            c = avail.pop(random.randrange(min(len(avail), 50)))
        elif ix < len(avail):
            c = avail[ix]
        else:
            kalan = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
            c = kalan[0] if kalan else 0x3F
        if c in Sinv.values():
            kalan = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
            c = kalan[0] if kalan else 0x3F
        Sinv[x] = c
    kalan_c = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
    for x in X_DEG:
        if x not in Sinv and kalan_c:
            Sinv[x] = kalan_c.pop(0)
        elif x not in Sinv:
            Sinv[x] = 0x3F
    return Sinv

EN, ENS = None, -1e18
random.seed(4900)
for restart in range(60):
    Sinv = baseline(0.0 if restart == 0 else 0.5)
    D = dict(Sinv)
    sk = skor(D)
    T0 = 2.5
    for adim in range(3000):
        T = T0 * (1 - adim / 3000) + 0.05
        a, b = random.sample(X_DEG, 2)
        if a in sabit or b in sabit or D[a] == D[b]:
            continue
        idx = set(x2pos[a]) | set(x2pos[b])
        eski = 0.0
        for gi in idx:
            pa, pb = bigrams[gi]
            p = D.get(pa, 0); q = D.get(pb, 0)
            if p and q:
                eski += math.log((c2.get(bytes((p, q)), 0.0) + 1.0) / (TOT2 + 1.0))
        D[a], D[b] = D[b], D[a]
        yeni = 0.0
        for gi in idx:
            pa, pb = bigrams[gi]
            p = D.get(pa, 0); q = D.get(pb, 0)
            if p and q:
                yeni += math.log((c2.get(bytes((p, q)), 0.0) + 1.0) / (TOT2 + 1.0))
        d = yeni - eski
        if d > 0 or random.random() < math.exp(d / max(0.01, T)):
            sk += d
        else:
            D[a], D[b] = D[b], D[a]
    sk = skor(D)  # tam yeniden (sürüklenme düzelt)
    if sk > ENS:
        ENS, EN = sk, dict(D)
    if restart % 10 == 0:
        print(f'restart {restart}: {sk:.1f}  en iyi {ENS:.1f}')

print('\nEN İYİ:', ENS)
# çözüm + kalite ölçümü
KELIME = ['Aimbot', 'Speed', 'Player', 'Name', 'ESP', 'Config', 'Save', 'Load',
          'Menu', 'Window', 'Game', 'metin', 'Level', 'Value', 'Color', 'Text',
          'Sym', 'Image', 'detour', 'Bind', 'Direct', 'd3d', 'Render', 'Aim',
          'Target', 'Attack', 'Distance', 'Hack', 'metin2', 'Singular', 'Update']
hits = Counter()
lines = []
Sinv = EN
for r in kayitlar:
    metin = ''.join(chr(Sinv.get(x, 0x3F)) if x else '\x00' for x in r['sv']).replace('\x00', '')
    lines.append(f"0x{r['va']:X}: {metin}")
    for w in KELIME:
        if w in metin:
            hits[w] += 1
open('/home/z/my-project/scripts/v490_cozum2gram.txt', 'w').write('\n'.join(lines))
print('kelime isabetleri:', dict(hits))
print('\n--- 30 örnek ---')
for l in lines[:30]:
    print(l[:100])
json.dump({str(x): v for x, v in sorted(EN.items())},
          open('/home/z/my-project/scripts/v490_S_kutusu2.json', 'w'), indent=1)
