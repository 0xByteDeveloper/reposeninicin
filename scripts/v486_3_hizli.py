#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · İş-1b v2 — hızlı tam çözücü:
  (1) trigram-LM tırmanışı (alt-küme puanı, 8 deneme)
  (2) sözlük-snap (F'nin çoğu bilinirken — hızlı erken-red)
  (3) rapor + JSON"""
import json, re, math, random
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
lmdata = json.load(open('/home/z/my-project/scripts/v486_lm.json'))

havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
# alt-küme: her havuzdan ilk %60 (puanlama) — tam puan sonunda
alt = [h[:max(8, int(len(h)*0.6))] for h in havuzlar]

rdata = data[0xa02c00:0xa02c00+0xab200]
kod_mu = lambda w: (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('EB ?' in w) or ('CC CC' in w)
sozluk = sorted({w for w in (m.decode() for m in re.findall(rb'[!-~]{2,}', rdata)) if not kod_mu(w)})
soz_uz = defaultdict(list)
for w in sozluk:
    soz_uz[len(w)].append(w)

KORP = ' '.join(lmdata['lm'])
alfabe = sorted(set(KORP))
tri = Counter(); di = Counter(); tek = Counter()
for i in range(len(KORP)-2):
    tri[KORP[i:i+3]] += 1
    di[KORP[i:i+2]] += 1
    tek[KORP[i]] += 1
V = len(alfabe)
def uc_p(a, b, c):
    return (tri.get(a+b+c, 0) + 0.2) / (di.get(a+b, 0) + 0.2*V)

def puanla(Fd, korpus=None, bilinmeyen_ceza=4.0):
    korpus = korpus or alt
    top = 0.0
    bilinmeyen = 0
    for hav in korpus:
        d = ''.join(Fd.get(b, '·') for b in hav)
        for k in range(len(d)-2):
            a, b, c = d[k], d[k+1], d[k+2]
            if '·' in (a, b, c):
                bilinmeyen += 1
                continue
            top += math.log(uc_p(a, b, c))
    return top - bilinmeyen_ceza*bilinmeyen

# ---- tohum ----
TOHUM = [(0x14, 'N'), (0x06, 'a'), (0x2b, 'm'), (0x01, 'e'), (0x22, ':'),
         (0x26, ' '), (0x35, '%'), (0x11, 's')]

tum_hav = Counter()
for h in havuzlar:
    tum_hav.update(h)
sik = [b for b, n in tum_hav.most_common() if n >= 4]
print(f"havuz toplam: {sum(tum_hav.values())}B · sık bayt(≥4): {len(sik)}")

def baslangic(rastgele):
    Fd = {}
    Frd = {}
    for b, c in TOHUM:
        Fd[b] = c; Frd[c] = b
    kalan_b = [b for b in sik if b not in Fd]
    kalan_c = sorted([c for c in alfabe if c not in Frd], key=lambda c: -tek.get(c, 0))
    if rastgele:
        # frekans sırası ± jitter
        random.shuffle(kalan_c)
        kalan_c.sort(key=lambda c: -tek.get(c, 0)*(0.5+random.random()))
    for j, b in enumerate(kalan_b):
        if j < len(kalan_c):
            Fd[b] = kalan_c[j]; Frd[kalan_c[j]] = b
    return Fd

random.seed(486)
en_iyi = None
for deneme in range(10):
    Fd = baslangic(deneme > 0)
    s = puanla(Fd)
    for adim in range(600):
        acik = [b for b in sik if b in Fd and b not in {t[0] for t in TOHUM}]
        if not acik:
            break
        b1 = random.choice(acik)
        r = random.random()
        if r < 0.55:
            b2 = random.choice(acik)
            if b1 == b2:
                continue
            c1, c2 = Fd[b1], Fd[b2]
            Fd[b1], Fd[b2] = c2, c1
            s2 = puanla(Fd)
            if s2 > s:
                s = s2
            else:
                Fd[b1], Fd[b2] = c1, c2
        else:
            kullanilmayan = [c for c in alfabe if c not in Fd.values()]
            if not kullanilmayan:
                continue
            c1 = Fd[b1]
            c2 = random.choice(kullanilmayan)
            Fd[b1] = c2
            s2 = puanla(Fd)
            if s2 > s:
                s = s2
            else:
                Fd[b1] = c1
    if en_iyi is None or s > en_iyi[0]:
        en_iyi = (s, dict(Fd))
    print(f"  deneme {deneme}: puan={s:.0f} · F boyut={len(Fd)}")

Fd = en_iyi[1]
print(f"\n=== F TABLOSU (tırmanış sonrası, {len(Fd)}) ===")
for b in sorted(Fd):
    print(f"  {b:02x} → {Fd.get(b)!r}")

def coz(hav):
    return ''.join(Fd.get(b, '·') for b in hav)

print("\n=== KULLANICI 15 ===")
for k in kull:
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    seg = hav[rel:rel+k['uzunluk']]
    print(f"  {hex(va)}: {coz(seg)!r}")

for va in (0x1017f3e4, 0x10181664, 0x101817b8):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    print(f"--- {hex(va)} ---")
    print(coz(bytes.fromhex(s['pool']))[:360])

json.dump({'F': {f'{b:02x}': c for b, c in Fd.items()}, 'puan': en_iyi[0]},
          open('/home/z/my-project/scripts/v486_F.json', 'w'), indent=1)
print("kaydedildi: v486_F.json")
