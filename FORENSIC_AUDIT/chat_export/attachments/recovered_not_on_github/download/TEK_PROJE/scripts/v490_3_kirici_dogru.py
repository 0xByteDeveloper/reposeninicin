#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 3 — S-KUTUSU TAM KIRIMI (DOĞRU dosya + DOĞRU çıpalar).

MODEL (V488 kanıtı, V490 yeniden-doğrulandı):
    cipher[VA] = S(plain) ⊕ CYCLE[VA%8]
    DOĞRU dosya: download/Singularity.vmp.UNPACKED.dll (.data @0x1017a000, raw 0xaade00)
    Çıpa kanıtı: 0x101be2c0 → '%s, %.0fpx' TAM eşleşme.
    S çıpaları: %=16 s=34 ,=32 ' '=33 .=10 0=0b f=37 p=24 x=03  (+S(0)=0)

Kırım: artımlı skorlu hill-climbing, 4-gram LM =
    Mobware plaintext korpusu (385KB) + Singularity .rdata düz metin + EL domain.
Çıktı: v490_S_kutusu.json (tam) + v490_cozum.txt (tüm segmentler, noktasız).
"""
import sys, json, pickle, random, struct, math, re
from collections import Counter, defaultdict

F = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(F, 'rb').read()
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW + 0x600000]

# ---------- 1) TABLORAR + SEGMENTLER (V488_12 parser) ----------
tablo = []
i = 0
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
            tablo.append({'va': DATA_VA + i, 'xx': dd[i + 1], 'offs': offs,
                         'pool': DATA_VA + j + 2})
            i = j + 2 + offs[-1]; continue
    i += 1
print(f'tablo: {len(tablo)}')

kayitlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir) - 1):
        va_b = t['pool'] + sinir[k]
        va_s = t['pool'] + sinir[k + 1]
        n = va_s - va_b
        if n <= 0 or va_b - DATA_VA + n > len(dd):
            continue
        sv = [dd[va_b - DATA_VA + q] ^ CYCLE[(va_b + q) % 8] for q in range(n)]
        pos = 0
        for e in range(len(sv) + 1):
            if e == len(sv) or sv[e] == 0:
                if e - pos >= 3:
                    kayitlar.append({'va': va_b + pos, 'sv': sv[pos:e],
                                     'tablo': t['va'], 'slot': k})
                pos = e + 1
print(f'kayıt: {len(kayitlar)} · toplam char: {sum(len(r["sv"]) for r in kayitlar)}')

# ---------- 2) KORPUS ----------
M = pickle.load(open('/home/z/my-project/scripts/v490_korpus_model.pkl', 'rb'))
rdata = data[0xa02c00:0xa02c00 + 0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
rdata_kelimeler = [m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)
                   if not KOD(m.group().decode(errors='replace'))]
EK = '\n'.join(rdata_kelimeler).replace('\n', ' ')
KORPUS = (open('/home/z/my-project/scripts/v490_korpus.txt').read().replace('\n', ' ')
          + ' ' + EK + ' ')
kb = KORPUS.encode('ascii', errors='ignore')
c4 = Counter()
for ii in range(len(kb) - 3):
    c4[kb[ii:ii + 4]] += 1
c1 = Counter(kb)
TOT4 = sum(c4.values())
print(f'korpus: {len(kb)} bayt, 4-gram çeşidi {len(c4)}, rdata kelime {len(rdata_kelimeler)}')

# ---------- 3) S ÇIPALARI (DOĞRU) ----------
SABIT = {0x16: '%', 0x34: 's', 0x32: ',', 0x33: ' ', 0x10: '.',
         0x0B: '0', 0x37: 'f', 0x24: 'p', 0x03: 'x'}
sabit_x = set(SABIT)

xfrek = Counter()
for r in kayitlar:
    for x in r['sv']:
        if x != 0:
            xfrek[x] += 1
X_DEG = sorted(xfrek.keys())
print('farklı X:', len(X_DEG), '· pozisyon:', sum(xfrek.values()))
print('en sık 12 X:', [(hex(x), c) for x, c in xfrek.most_common(12)])

# ---------- 4) GRAMLAR ----------
gramlar = []
for r in kayitlar:
    for q in range(len(r['sv']) - 3):
        gramlar.append(tuple(r['sv'][q:q + 4]))
print('4-gram noktası:', len(gramlar))

x2gram = defaultdict(list)
for gi, g in enumerate(gramlar):
    for x in set(g):
        x2gram[x].append(gi)

def gram_logp(g, Sinv):
    b = bytes((Sinv.get(x, 0) for x in g))
    if 0 in b:
        return 0.0          # null karışık gram → nötr
    v = c4.get(b, 0.0)
    if v == 0.0:
        return math.log(0.05 / TOT4) - 1.0
    return math.log((v + 0.05) / TOT4)

class Durum:
    __slots__ = ('S', 'skor')
    def __init__(self, Sinv):
        self.S = dict(Sinv)
        self.skor = sum(gram_logp(g, self.S) for g in gramlar)
    def swap_delta(self, a, b):
        idx = x2gram[a] + x2gram[b]
        eski = sum(gram_logp(gramlar[gi], self.S) for gi in idx)
        va_, vb_ = self.S[a], self.S[b]
        self.S[a], self.S[b] = vb_, va_
        yeni = sum(gram_logp(gramlar[gi], self.S) for gi in idx)
        d = yeni - eski
        self.skor += d
        return d, (va_, vb_)
    def geri(self, a, b, kayit):
        self.S[a], self.S[b] = kayit[0], kayit[1]

# ---------- 5) BAŞLANGIÇ ----------
korpus_sira = [k for k, _ in c1.most_common() if k != 0]
def baseline(rast=0.0):
    sirali = sorted(X_DEG, key=lambda x: -xfrek[x])
    kullanilmis = set(ord(c) for c in SABIT.values())
    avail = [c for c in korpus_sira if c not in kullanilmis]
    Sinv = {x: ord(SABIT[x]) for x in sabit_x}
    for i, x in enumerate(sirali):
        if x in sabit_x:
            continue
        if rast and avail and random.random() < rast:
            c = avail.pop(random.randrange(min(len(avail), 60)))
        elif i < len(avail):
            c = avail[i]
        else:
            c = 0x3F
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

# ---------- 6) HILL-CLIMBING ----------
EN, ENS = None, -1e18
random.seed(0x490 + 3)
RS = 24
for restart in range(RS):
    Sinv = baseline(0.0 if restart == 0 else 0.4)
    D = Durum(Sinv)
    for tur in range(80):
        iyilesme = 0
        for _ in range(500):
            a, b = random.sample(X_DEG, 2)
            if a in sabit_x or b in sabit_x:
                continue
            if D.S[a] == D.S[b]:
                continue
            d, kayit = D.swap_delta(a, b)
            if d <= 0:
                D.geri(a, b, kayit)
                D.skor -= d
            else:
                iyilesme += 1
        if iyilesme == 0:
            break
    if D.skor > ENS:
        ENS, EN = D.skor, dict(D.S)
    print(f'restart {restart:2d}: {D.skor:.1f}  (en iyi {ENS:.1f})')

print('\nEN İYİ:', ENS)
json.dump({str(x): v for x, v in sorted(EN.items())},
          open('/home/z/my-project/scripts/v490_S_kutusu.json', 'w'), indent=1)

# ---------- 7) TAM ÇÖZÜM ----------
KELIME_TEST = ['Aimbot', 'Speed', 'Player', 'Name', 'ESP', 'Config', 'Save', 'Load',
               'Menu', 'Window', 'Game', 'metin', 'Level', 'Value', 'Color', 'Text',
               'Time', 'Aim', 'Fov', 'Target', 'Attack', 'Distance', 'Hack', 'Aim',
               'metin2', 'Singular', 'Render', 'Direct3D', 'd3d9', 'ImGui']
Sinv = EN
lines, hits = [], Counter()
okunur = toplam = 0
for r in kayitlar:
    metin = ''.join(Sinv.get(x, '?') if x != 0 else '\x00' for x in r['sv'])
    metin = metin.replace('\x00', '')
    coz_k = sum(1 for x in r['sv'] if x == 0 or x in Sinv)
    toplam += len(r['sv']); okunur += coz_k
    lines.append(f"0x{r['va']:X} (tablo 0x{r['tablo']:X} slot {r['slot']}): {metin}")
    for w in KELIME_TEST:
        if w in metin:
            hits[w] += 1
open('/home/z/my-project/scripts/v490_cozum.txt', 'w').write('\n'.join(lines))
print(f'kapsam: {okunur}/{toplam} = %{100*okunur/toplam:.1f}')
print('kelime isabetleri:', dict(hits))
print('\n--- İLK 40 ---')
for l in lines[:40]:
    print(l[:100])
