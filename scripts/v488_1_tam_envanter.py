#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 1 — TAM havuz envanteri: 81 tablo, tüm stringler (kesin sınırlarla),
bayt histogramı, .rdata uzunluk deseniyle hizalama adayları.
Model hipotez testi: mono-F mi, tablo-başına-F mi?"""
import struct, json, re
from collections import Counter, defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
IB = 0x10000000
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW+0x600000]

def u16(o): return struct.unpack_from('<H', dd, o)[0]

# --- 1) tablo tarama (string_tablo_cikar ile aynı imza ama başlık da kaydet) ---
adaylar = []
i = 0
while i < len(dd) - 8:
    v0 = u16(i)
    if not (0 < v0 < 0x800): i += 1; continue
    offs = [v0]; j = i; ok = True
    while True:
        nx = u16(j+2) if j+2 < len(dd)-2 else None
        if nx is None: ok = False; break
        if nx == 0: break
        if offs[-1] < nx < 0x800:
            offs.append(nx); j += 2
            if len(offs) > 200: ok = False; break
        else:
            ok = False; break
    if ok and len(offs) >= 3:
        adaylar.append((i, offs))
        i = i + 2*len(offs) + 2 + offs[-1]
    else:
        i += 1

# --- 2) stringleri kesin sınırlarla çıkar ---
# tablo düzeni: [başlık?: 01 c0/c1 00 ...][u16 ofset dizisi][00 00][pool]
# ofsetler pool başlangıcına göre; string0 = pool+0, stringN = pool+offs[N-1]
# string sonu = sonraki ofset (son string: pool_len'e kadar tara)
tablol = []
for (off, offs) in adaylar:
    # başlık: ofset dizisinden geriye 3 bayt: tip(01) + sayı(c0/c1)
    hdr = dd[off-3:off]
    pool_off = off + 2*len(offs) + 2
    sinir = [0] + offs
    strings = []
    for k in range(len(sinir)):
        bas = pool_off + sinir[k]
        son = pool_off + (sinir[k+1] if k+1 < len(sinir) else offs[-1])
        # son string: pool_len'den büyük olmayan ilk 00 00 00 dizisine kadar? hayır:
        # stringler null-sonlu OLMAYABİLİR; ofsetler arası = string
        b = dd[bas:son]
        if not b: continue
        strings.append({'va': DATA_VA+bas, 'idx': k, 'bytes': b.hex(), 'len': len(b)})
    # son string: offs[-1]'den sonraki ilk uzun-00'a kadar
    kalan = dd[pool_off+offs[-1]: pool_off+offs[-1]+256]
    m = re.search(rb'\x00{3,}', kalan)
    son_len = m.start() if m else 0
    if son_len > 0:
        strings.append({'va': DATA_VA+pool_off+offs[-1], 'idx': len(sinir), 'bytes': kalan[:son_len].hex(), 'len': son_len})
    tablol.append({'tablo_va': DATA_VA+off-3, 'hdr': hdr.hex(), 'n_offs': len(offs),
                   'pool_va': DATA_VA+pool_off, 'strings': strings})

toplam = sum(len(t['strings']) for t in tablol)
print(f"tablo: {len(tablol)} · toplam string: {toplam}")

# --- 3) bayt histogramı (tüm pool stringler) ---
hist = Counter()
for t in tablol:
    for s in t['strings']:
        hist.update(bytes.fromhex(s['bytes']))
print(f"\n=== bayt histogramı ===")
print(f"farklı bayt değeri: {len(hist)} · en büyük: {hex(max(hist))}")
print("en sık 30:", [(hex(b), n) for b, n in hist.most_common(30)])
print(f"<0x40 olan: {sum(n for b,n in hist.items() if b<0x40)} / {sum(hist.values())}")

# --- 4) .rdata string uzunluğu desenleriyle hizala ---
rdata = data[0xa02c00:0xa02c00+0xab200]
sozluk = []
for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata):
    sozluk.append(m.group().decode())
print(f"\n.rdata aday düz metin: {len(sozluk)}")

# her tablonun uzunluk imzası
for t in tablol[:15]:
    uz = [s['len'] for s in t['strings']]
    # .rdata'da aynı uzunluk dizisi art arda var mı?
    eslesen = []
    for k in range(len(sozluk)-len(uz)+1):
        if [len(w) for w in sozluk[k:k+len(uz)]] == uz:
            eslesen.append(sozluk[k:k+len(uz)])
    print(f"tablo {hex(t['tablo_va'])} hdr={t['hdr']} uzunluk={uz} → rdata-hizalama: {eslegen if (eslegen:=eslesen[:2]) else 'YOK'}")

# --- 5) tekrar deseni hizalaması: tablo string'in kendi içinde tekrarları ---
# .rdata 'Name: %s' tarzı şablonlarla pool tekrarları karşılaştır
print("\n=== ilk 5 tablonun tüm stringleri (hex) ===")
for t in tablol[:5]:
    print(f"--- tablo {hex(t['tablo_va'])} ({t['n_offs']}+1 string) ---")
    for s in t['strings']:
        print(f"  [{s['idx']:2d}] {hex(s['va'])} ({s['len']:3d}B): {s['bytes']}")

json.dump(tablol, open('/home/z/my-project/scripts/v488_tablolar.json', 'w'))
print("\nkaydedildi: v488_tablolar.json")
