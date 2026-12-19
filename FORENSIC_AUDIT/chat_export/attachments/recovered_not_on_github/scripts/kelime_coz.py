#!/usr/bin/env python3
# Yeniden segmentasyon: 0x01 = NULL → gerçek kelimeler; global ikame çözümü
import json, struct, re
from collections import Counter, defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW+0x400000]

# tüm 01-a0-00 tablolarını ve havuzlarını al
def u16(o): return struct.unpack_from('<H', dd, o)[0]
tables = []
i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i+2] == 0x00:
        j = i + 3; offs = []
        while j + 2 < len(dd):
            v = u16(j)
            if v == 0: break
            if not (0 < v < 0x400 and (not offs or v > offs[-1])): break
            offs.append(v); j += 2
        if len(offs) >= 2 and j + 2 < len(dd) and u16(j) == 0:
            pool_off = j + 2
            tables.append((i, offs, pool_off))
            i = pool_off + offs[-1] + 4
            continue
    i += 1

# tüm kelimeleri topla (havuz içinde 0x01 ile böl)
kelimeler = []  # (va, bytes)
for sig, offs, pool in tables:
    blob = dd[pool:pool+offs[-1]]
    va = DATA_VA + pool
    for parca in blob.split(b'\x01'):
        if len(parca) >= 2:
            kelimeler.append((va, parca))
            va += len(parca) + 1
print(f"kelime sayısı: {len(kelimeler)}")
allw = b''.join(w for _, w in kelimeler)
print(f"toplam bayt: {len(allw)}, farklı bayt: {len(set(allw))}")
print("frekans:", [(hex(b), n) for b, n in Counter(allw).most_common(22)])

# tekrar eden kelimeler
wc = Counter(w for _, w in kelimeler)
print("\n en çok tekrar eden kelimeler:")
for w, n in wc.most_common(20):
    print(f"  {n:3d}× {w.hex(' ')}  ({len(w)}B)")

# uzunluk dağılımı
print("\nuzunluk:", sorted(Counter(len(w) for _, w in kelimeler).items())[:16])

# desen eşleştirme: menu sözlüğü ile
def desen(bs):
    gor = {}; out = []
    for b in bs:
        if b not in gor: gor[b] = len(gor)
        out.append(gor[b])
    return tuple(out)

blob2 = data[0xaa4e00:0xaa6000]
sozluk = set()
for m in re.finditer(rb'[\x20-\x7e]{3,}', blob2):
    s = m.group().decode()
    if re.search(r'[A-Za-z]{3}', s) and '%' not in s and '?' not in s:
        sozluk.add(s)

tek = []
for va, w in kelimeler:
    if len(w) < 4: continue
    d = desen(w)
    ad = [s for s in sozluk if len(s) == len(w) and desen(s.encode()) == d]
    if len(ad) == 1:
        tek.append((va, w, ad[0]))
print(f"\ntek-adaylı eşleşme: {len(tek)}")
oy = defaultdict(lambda: defaultdict(int))
for va, w, s in tek:
    for b, ch in zip(w, s.encode()):
        oy[b][ch] += 1
    print(f"  {hex(va)} = \"{s}\"")
print("\nharita oyları:")
for b in sorted(oy):
    top = sorted(oy[b].items(), key=lambda kv: -kv[1])
    print(f"  {b:02x} → {[(chr(k), v) for k, v in top[:3]]}")
