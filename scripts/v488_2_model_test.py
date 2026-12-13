#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 2 — Model testi: (a) gerçek tablolar (01 xx 00) filtrele;
(b) 4+ bayt n-gram'ların ÇAPRAZ-TABLO tekrarları (global mono-F testi);
(c) tablo içi tekrarlar; (d) tablolar arası uzunluk/tekrar-deseni hizalaması."""
import json
from collections import Counter, defaultdict

tablol = json.load(open('/home/z/my-project/scripts/v488_tablolar.json'))
# gerçek string tabloları: başlık 01 xx 00 (xx>=0xb0 gibi görünüyor)
gercek = [t for t in tablol if t['hdr'].startswith('01') and t['hdr'].endswith('00')]
print(f"gerçek tablo (01xx00): {len(gercek)} · string: {sum(len(t['strings']) for t in gercek)}")
for t in gercek:
    print(f"  {hex(t['tablo_va'])} hdr={t['hdr']} pool={hex(t['pool_va'])} n={len(t['strings'])} uzunluk={[s['len'] for s in t['strings']]}")

# --- çapraz-tablo n-gram analizi ---
def ngramlar(b, n):
    return [bytes(b[i:i+n]) for i in range(len(b)-n+1)]

NG = 4
gorunum = defaultdict(set)  # ngram -> {tablo_idx}
for ti, t in enumerate(gercek):
    for s in t['strings']:
        b = bytes.fromhex(s['bytes'])
        for g in ngramlar(b, NG):
            gorunum[g].add(ti)

capraz = {g: ts for g, ts in gorunum.items() if len(ts) >= 2}
print(f"\n=== {NG}-gram: toplam {len(gorunum)} · >=2 tabloda geçen: {len(capraz)} ===")
# en çok tabloda geçenler
sirali = sorted(capraz.items(), key=lambda kv: -len(kv[1]))
for g, ts in sirali[:25]:
    print(f"  {g.hex(' ')}  → {len(ts)} tablo: {sorted(hex(gercek[t]['tablo_va']) for t in ts)[:6]}")

# --- tablo içi en sık tekrarlar (her tablo için top-3) ---
print("\n=== tablo içi 6-gram tekrarları (top) ===")
for t in gercek[:12]:
    c = Counter()
    for s in t['strings']:
        b = bytes.fromhex(s['bytes'])
        for g in ngramlar(b, 6):
            c[g] += 1
    tekrar = [(g.hex(' '), n) for g, n in c.most_common(4) if n >= 2]
    print(f"  {hex(t['tablo_va'])}: {tekrar}")

# --- kullanıcı 15'in tablosu: 0x10181664 ---
kull = [t for t in gercek if t['tablo_va'] == 0x10181664]
if kull:
    t = kull[0]
    print(f"\n=== KULLANICI TABLOSU 0x10181664 tam döküm ===")
    for s in t['strings']:
        b = bytes.fromhex(s['bytes'])
        print(f"  [{s['idx']:2d}] {hex(s['va'])} ({s['len']:3d}B): {s['bytes']}")
