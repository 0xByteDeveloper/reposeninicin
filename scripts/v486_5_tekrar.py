#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 5 — maksimal tekrarlı diziler + imza eşleşmesi + seed-çözümlü rapor.
Hız: n-gram sayma (uzun→kısa) + (uzunluk,imza) indeksli sözlük."""
import json, re
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
TUM = b''.join(havuzlar)

rdata = data[0xa02c00:0xa02c00+0xab200]
kod_mu = lambda w: (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('EB ?' in w) or ('CC CC' in w)
sozluk = sorted({w for w in (m.decode() for m in re.findall(rb'[!-~]{3,}', rdata)) if not kod_mu(w)})
# imza indeksi: (uzunluk, imza) -> [kelime]
def imza(seq):
    g, s = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        s.append(g[x])
    return tuple(s)
IDX = defaultdict(list)
for w in sozluk:
    IDX[(len(w), imza(w.encode()))].append(w)

F = {}; Fr = {}
def F_ekle(b, c):
    F[b] = c; Fr[c] = b
for b, c in [(0x14, 'N'), (0x06, 'a'), (0x2b, 'm'), (0x01, 'e'), (0x22, ':'),
             (0x26, ' '), (0x35, '%'), (0x11, 's')]:
    F_ekle(b, c)
def coz(hav):
    return ''.join(F.get(b, '·') for b in hav)

# ---- 1) tekrarlı diziler: uzun → kısa, maksimal olanlar ----
def tekrarlar(minn=6, esik=4):
    sonuc = {}
    for n in range(28, minn-1, -1):
        cnt = Counter()
        for h in havuzlar:
            for i in range(len(h)-n+1):
                cnt[h[i:i+n]] += 1
        for seq, c in cnt.items():
            if c >= esik:
                # maksimal mi? daha uzun bir tekrarın alt dizisi değil → sonucta yoksa ekle
                icinde = False
                for uzun in sonuc:
                    if seq in uzun:
                        icinde = True; break
                if not icinde:
                    sonuc[seq] = c
    return sonuc

tekr = tekrarlar()
print(f"maksimal tekrarlı dizi (≥4 kez): {len(tekr)}")
sirali = sorted(tekr.items(), key=lambda kv: -kv[1]*len(kv[0]))
print("\n=== TEKRARLI ŞABLONLAR (seed-çözümlü) ===")
for seq, c in sirali[:35]:
    print(f"  ×{c:3d} {seq.hex(' ')}")
    print(f"        → {coz(seq)!r}")

# ---- 2) imza eşleşmesi: her şablon için sözlük adayı ----
print("\n=== İMZA EŞLEŞMELERİ ===")
eslesen = []
for seq, c in sirali[:60]:
    adaylar = IDX.get((len(seq), imza(seq)), [])
    if adaylar:
        # F-tutarlı mı?
        tutarli = []
        for w in adaylar:
            ok = True
            for j, ch in enumerate(w):
                if seq[j] in F and F[seq[j]] != ch:
                    ok = False; break
                if ch in Fr and Fr[ch] != seq[j]:
                    ok = False; break
            if ok:
                tutarli.append(w)
        if tutarli:
            eslesen.append((seq, c, tutarli))
            print(f"  ×{c:3d} {coz(seq)!r}")
            print(f"        adaylar: {tutarli[:8]}")

json.dump({'tekrar': {s.hex(): c for s, c in tekr.items()},
           'F': {f'{b:02x}': ch for b, ch in F.items()}},
          open('/home/z/my-project/scripts/v486_tekrarlar.json', 'w'), indent=1)
print("kaydedildi: v486_tekrarlar.json")
