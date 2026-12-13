#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 3 — MONO-F KIRICI: yön testi (normal / string-ters / havuz-ters) +
quadgram-LM tırmanışı (LM = .rdata düz metin korpusu) + sözlük doğrulama."""
import json, re, math, random
from collections import Counter, defaultdict

tablol = json.load(open('/home/z/my-project/scripts/v488_tablolar.json'))
gercek = [t for t in tablol if t['hdr'].startswith('01') and t['hdr'].endswith('00')]

# ---- korpus: tüm gerçek stringler (bayt dizisi olarak) ----
strs = []
for t in gercek:
    for s in t['strings']:
        b = bytes.fromhex(s['bytes'])
        if len(b) >= 3:
            strs.append((t['tablo_va'], s['idx'], b))
print(f"korpus string: {len(strs)} · toplam bayt: {sum(len(b) for _,_,b in strs)}")

# ---- LM: .rdata düz metin ----
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
rdata = data[0xa02c00:0xa02c00+0xab200]
lm_kelimeler = [m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{3,}', rdata)]
LM = '\n'.join(lm_kelimeler)
print(f"LM korpusu: {len(LM)} karakter")

# quadgram tablosu
Q = Counter()
for i in range(len(LM)-3):
    Q[LM[i:i+4]] += 1
TOPLAM_Q = sum(Q.values())
ALFA = 0.01
def qlog(g):
    return math.log((Q.get(g, 0) + ALFA) / (TOPLAM_Q + ALFA*len(Q)))

# ---- yönler ----
def y_normal(b): return b
def y_ters(b): return b[::-1]
YONLER = {'normal': y_normal, 'ters': y_ters}

# ---- frekans başlangıcı + tırmanış ----
def coz(b, F):
    return ''.join(F.get(x, '\x00') for x in b)

def puanla(F, strs, yon):
    top = 0.0
    for _, _, b in strs:
        d = coz(yon(b), F)
        for k in range(len(d)-3):
            top += qlog(d[k:k+4])
    return top

# İngilizce + .rdata karakter frekansı
kar_sik = Counter(LM)
sirali_kar = [c for c, _ in kar_sik.most_common() if 32 <= ord(c) < 127]

def cozucu(strs, yon, deneme_say=30, seed=42):
    random.seed(seed)
    tum = Counter()
    for _, _, b in strs:
        tum.update(yon(b))
    sirali_bayt = [b for b, _ in tum.most_common() if b != 0]
    en_iyi = None
    for deneme in range(deneme_say):
        kalan_kar = sirali_kar[:]
        if deneme > 0:
            random.shuffle(kalan_kar)
        F = {}
        for j, b in enumerate(sirali_bayt):
            if j < len(kalan_kar):
                F[b] = kalan_kar[j]
        s = puanla(F, strs, yon)
        gelisme = True; adim = 0
        while gelisme and adim < 3000:
            gelisme = False; adim += 1
            acik = list(F.keys())
            b1 = random.choice(acik)
            if random.random() < 0.75:
                b2 = random.choice(acik)
                if b1 == b2: continue
                F[b1], F[b2] = F[b2], F[b1]
                s2 = puanla(F, strs, yon)
                if s2 > s: s = s2; gelisme = True
                else: F[b1], F[b2] = F[b2], F[b1]
            else:
                eski = F[b1]
                kullanilmayan = [c for c in sirali_kar if c not in F.values()]
                if not kullanilmayan: continue
                F[b1] = random.choice(kullanilmayan)
                s2 = puanla(F, strs, yon)
                if s2 > s: s = s2; gelisme = True
                else: F[b1] = eski
        if en_iyi is None or s > en_iyi[0]:
            en_iyi = (s, dict(F))
            print(f"  deneme {deneme}: puan={s:.0f} (en iyi)")
    return en_iyi

sonuclar = {}
for yon_ad, yon in YONLER.items():
    print(f"\n=== YÖN: {yon_ad} ===")
    s, F = cozucu(strs, yon, deneme_say=25)
    sonuclar[yon_ad] = (s, F)
    # örnek çözümler
    print(f"  puan: {s:.0f}")
    for tva, idx, b in strs[:12]:
        print(f"    {hex(tva)}[{idx}] {coz(yon(b), F)!r}")

best_yon = max(sonuclar, key=lambda k: sonuclar[k][0])
print(f"\n*** EN İYİ YÖN: {best_yon} (puan {sonuclar[best_yon][0]:.0f}) ***")
json.dump({'yon': best_yon, 'puan': sonuclar[best_yon][0],
           'F': {f'{k:02x}': v for k, v in sonuclar[best_yon][1].items()}},
          open('/home/z/my-project/scripts/v488_F_ilk.json', 'w'))
print("kaydedildi: v488_F_ilk.json")
