#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 13 — GENİŞ TARAMA: tüm .data (6MB) VA-bazlı çöz + null-segmentler
+ .rdata sözlüğüyle desen eşleştirme (doğrulanmış 9 çiftle tohumlu).
Model: sv[VA] = cipher[VA] ⊕ CYCLE[VA % 8] · S(0)=0
Tohum: %=16 s=34 ,=32 ' '=33 .=10 0=0b f=37 p=24 x=03"""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x600000]
N = len(dd)

# --- tüm null-segmentler (>=4 char) ---
segler = []
cur_bas = None
for r in range(N):
    va = DATA_VA + r
    sv = dd[r] ^ CYCLE[va % 8]
    if sv != 0:
        if cur_bas is None: cur_bas = r
    else:
        if cur_bas is not None:
            uzun = r - cur_bas
            if uzun >= 4:
                svs = [dd[k] ^ CYCLE[(DATA_VA+k) % 8] for k in range(cur_bas, r)]
                segler.append((DATA_VA + cur_bas, svs))
            cur_bas = None
if cur_bas is not None and N - cur_bas >= 4:
    svs = [dd[k] ^ CYCLE[(DATA_VA+k) % 8] for k in range(cur_bas, N)]
    segler.append((DATA_VA + cur_bas, svs))
print(f".data segment (>=4 char): {len(segler)} · toplam: {sum(len(s) for _, s in segler)}")

rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_UZ = defaultdict(list)
for w in SOZ: SOZ_UZ[len(w)].append(w)

S, Sr = {}, {}
for ch, sv in [('%',0x16),('s',0x34),(',',0x32),(' ',0x33),('.',0x10),('0',0x0b),('f',0x37),('p',0x24),('x',0x03)]:
    S[ord(ch)] = sv; Sr[sv] = ord(ch)

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

def degerlendir(w, sv):
    bil = yen = 0
    for c, s in zip(w, sv):
        if ord(c) in S:
            if S[ord(c)] != s: return None
            bil += 1
        elif s in Sr:
            if Sr[s] != ord(c): return None
        else: yen += 1
    return (bil, yen)

kabuller = []
for tur in range(40):
    adaylar = []
    for va, sv in segler:
        if not (4 <= len(sv) <= 60): continue
        tekrar = len(sv) - len(set(sv))
        for w in SOZ_UZ.get(len(sv), []):
            if desen(w) != desen(sv): continue
            d = degerlendir(w, sv)
            if d is None or d[1] == 0: continue
            bil, yen = d
            if bil >= 2 or (len(sv) >= 6 and bil >= 1) or (len(sv) >= 8 and tekrar >= 2):
                adaylar.append((bil*5 + yen + tekrar*3 + len(sv), w, sv, va))
    if not adaylar: break
    adaylar.sort(key=lambda a: -a[0])
    eklendi = 0
    for guven, w, sv, va in adaylar[:1500]:
        d = degerlendir(w, sv)
        if d and d[1] > 0:
            for c, s in zip(w, sv):
                S[ord(c)] = s; Sr[s] = ord(c)
            eklendi += 1
            kabuller.append((w, hex(va)))
    print(f"tur {tur}: aday={len(adaylar)} kabul={eklendi} S={len(S)}")
    if eklendi == 0: break

print(f"\n=== KABULLER ({len(kabuller)}) ilk 60 ===")
for w, va in kabuller[:60]: print(f"  {w!r} @ {va}")

print(f"\n=== S ({len(S)}) ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '□' for s in sv)

# çözülenleri göster: kullanıcı 15 bölgesi + örnekler
print("\n=== ÇÖZÜLEN ÖRNEK SEGMENTLER (kullanıcı bölgesi 0x1017a000-0x10190000) ===")
for va, sv in segler:
    if 0x1017a000 <= va < 0x10190000 and 4 <= len(sv) <= 60:
        c = coz(sv)
        if c.count('□') < len(c) // 2:
            print(f"  {hex(va)}: {c!r}")

json.dump({'S': {chr(k): v for k, v in S.items()},
           'model': 'sv[VA] = cipher[VA] xor CYCLE[VA%8]',
           'kabuller': [(w, va) for w, va in kabuller]},
          open('/home/z/my-project/scripts/v488_S9.json', 'w'), ensure_ascii=False, indent=1)
print("\nkaydedildi: v488_S9.json")
