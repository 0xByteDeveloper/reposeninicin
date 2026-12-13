#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 4 — KİLİTLİ TOHUM + tırmanış: Options (32 16 14 06 22 26 34) kanıtı.
Tohum KİLİT: 32→O 16→p 14→t 06→i 22→o 26→n 34→s.
Amaç: F tablosunu tamamla, tüm 307 stringi çöz."""
import json, re, math, random
from collections import Counter

tablol = json.load(open('/home/z/my-project/scripts/v488_tablolar.json'))
gercek = [t for t in tablol if t['hdr'].startswith('01') and t['hdr'].endswith('00')]
strs = []
for t in gercek:
    for s in t['strings']:
        b = bytes.fromhex(s['bytes'])
        if len(b) >= 3:
            strs.append((t['tablo_va'], s['idx'], s['va'], b))

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
rdata = data[0xa02c00:0xa02c00+0xab200]
lm_kelimeler = [m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{3,}', rdata)]
LM = '\n'.join(lm_kelimeler)
Q = Counter()
for i in range(len(LM)-3):
    Q[LM[i:i+4]] += 1
TQ = sum(Q.values()); ALFA = 0.02
def qlog(g): return math.log((Q.get(g, 0) + ALFA) / (TQ + ALFA*200000))

TOHUM = {0x32:'O', 0x16:'p', 0x14:'t', 0x06:'i', 0x22:'o', 0x26:'n', 0x34:'s'}
KILIT = set(TOHUM.keys())

def puanla(F):
    top = 0.0
    for _, _, _, b in strs:
        d = ''.join(F.get(x, '\x01') for x in b)
        for k in range(len(d)-3):
            top += qlog(d[k:k+4]) if '\x01' not in d[k:k+4] else -14.0
    return top

kar_sik = Counter(LM)
sirali_kar = [c for c, _ in kar_sik.most_common() if 32 <= ord(c) < 127]
tum = Counter()
for _, _, _, b in strs: tum.update(b)
sirali_bayt = [b for b, _ in tum.most_common() if b != 0]

random.seed(1234)
en_iyi = None
for deneme in range(40):
    F = dict(TOHUM)
    kalan_b = [b for b in sirali_bayt if b not in F]
    kalan_c = sirali_kar[:]
    # tohumtaki karakterler çıkar
    kalan_c = [c for c in kalan_c if c not in TOHUM.values()]
    if deneme > 0:
        random.shuffle(kalan_c)
    else:
        pass  # frekans hizası
    for j, b in enumerate(kalan_b):
        if j < len(kalan_c): F[b] = kalan_c[j]
    s = puanla(F)
    gelisme = True; adim = 0
    while gelisme and adim < 6000:
        gelisme = False; adim += 1
        acik = [b for b in F if b not in KILIT]
        if not acik: break
        b1 = random.choice(acik)
        if random.random() < 0.7:
            b2 = random.choice(acik)
            if b1 == b2: continue
            F[b1], F[b2] = F[b2], F[b1]
            s2 = puanla(F)
            if s2 > s: s = s2; gelisme = True
            else: F[b1], F[b2] = F[b2], F[b1]
        else:
            eski = F[b1]
            kullanilmayan = [c for c in sirali_kar if c not in F.values()]
            if not kullanilmayan: continue
            F[b1] = random.choice(kullanilmayan)
            s2 = puanla(F)
            if s2 > s: s = s2; gelisme = True
            else: F[b1] = eski
    if en_iyi is None or s > en_iyi[0]:
        en_iyi = (s, dict(F))
        print(f"deneme {deneme}: {s:.0f} (en iyi)")

s, F = en_iyi
print(f"\nEN İYİ PUAN: {s:.0f} · F boyut: {len(F)}")
print("\n=== F TABLOSU (çözülen) ===")
for b in sorted(F):
    kilit = ' [Options-kanıt]' if b in KILIT else ''
    print(f"  {b:02x} → {F[b]!r}{kilit}")

print("\n=== İLK 40 STRING ÇÖZÜMÜ ===")
for tva, idx, va, b in strs[:40]:
    print(f"  {hex(va)} t{hex(tva)}[{idx}]: {''.join(F.get(x,'·') for x in b)!r}")

json.dump({'F': {f'{k:02x}': v for k, v in F.items()}, 'puan': s, 'tohum_kilit': [f'{k:02x}' for k in KILIT]},
          open('/home/z/my-project/scripts/v488_F_kilitli.json', 'w'))
print("\nkaydedildi: v488_F_kilitli.json")
