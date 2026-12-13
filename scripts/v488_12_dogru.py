#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 12 — DOĞRU MODEL: sv[VA] = cipher[VA] ⊕ CYCLE[VA % 8]
(VA-bazlı sürekli anahtar; ImageBase=0x10000000)
Doğrulanmış çıpa: '%s, %.0fpx' → %=16 s=34 ,=32 boşluk=33 .=10 0=0b f=37 p=24 x=03
Sözlük eşleştirme + sabit nokta."""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
IB = 0x10000000
dd = data[DATA_RAW:DATA_RAW+0x600000]

def va2sv(va, n):
    """VA'dan itibaren n baytın sval'leri (tampon sınırı kırpılır)"""
    r = va - DATA_VA
    n = max(0, min(n, len(dd) - r))
    return [dd[r+i] ^ CYCLE[(va+i) % 8] for i in range(n)]

# --- tablolar ---
tablo = []
i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i+2] == 0x00 and 0x40 <= dd[i+1]:
        j = i + 3; offs = []; ok = True
        while True:
            if j+2 > len(dd): ok = False; break
            v = struct.unpack_from('<H', dd, j)[0]
            if v == 0: break
            if not (0 < v < 0x800) or (offs and not (offs[-1] < v)): ok = False; break
            offs.append(v); j += 2
            if len(offs) > 100: ok = False; break
        if ok and len(offs) >= 2:
            tablo.append({'va': DATA_VA+i, 'xx': dd[i+1], 'offs': offs, 'pool': DATA_VA+j+2})
            i = j + 2 + offs[-1]; continue
    i += 1
print(f"tablo: {len(tablo)}")

# --- tüm stringler: slot sınırları + VA-bazlı sval + null segmentasyonu ---
kayitlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir)):
        va_bas = t['pool'] + sinir[k]
        va_son = t['pool'] + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+16)
        sv = va2sv(va_bas, va_son - va_bas)
        # null'larda böl
        pos = 0
        for seg_end in range(len(sv)+1):
            if seg_end == len(sv) or sv[seg_end] == 0:
                if seg_end - pos >= 3:
                    kayitlar.append({'va': va_bas+pos, 'sv': sv[pos:seg_end], 'tablo': t['va'], 'slot': k})
                pos = seg_end + 1
print(f"segment: {len(kayitlar)} · toplam char: {sum(len(r['sv']) for r in kayitlar)}")

rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_UZ = defaultdict(list)
for w in SOZ: SOZ_UZ[len(w)].append(w)

# doğrulanmış çekirdek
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
for tur in range(30):
    adaylar = []
    for r in kayitlar:
        sv = r['sv']
        tekrar = len(sv) - len(set(sv))
        for w in SOZ_UZ.get(len(sv), []):
            if desen(w) != desen(sv): continue
            d = degerlendir(w, sv)
            if d is None or d[1] == 0: continue
            bil, yen = d
            if bil >= 2 or (len(sv) >= 6 and bil >= 1) or (len(sv) >= 8 and tekrar >= 2):
                adaylar.append((bil*5 + yen + tekrar*3 + len(sv), w, sv, r['va']))
    if not adaylar: break
    adaylar.sort(key=lambda a: -a[0])
    eklendi = 0
    for guven, w, sv, va in adaylar[:800]:
        d = degerlendir(w, sv)
        if d and d[1] > 0:
            for c, s in zip(w, sv):
                S[ord(c)] = s; Sr[s] = ord(c)
            eklendi += 1
            kabuller.append((w, hex(va)))
    print(f"tur {tur}: aday={len(adaylar)} kabul={eklendi} S={len(S)}")
    if eklendi == 0: break

print(f"\n=== KABULLER ({len(kabuller)}) ===")
for w, va in kabuller[:50]: print(f"  {w!r} @ {va}")

print(f"\n=== S TABLOSU ({len(S)}) ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '□' for s in sv)

print("\n=== TÜM SEGMENTLER ===")
cikti = []
for r in kayitlar:
    c = coz(r['sv'])
    cikti.append({'va': hex(r['va']), 'tablo': hex(r['tablo']), 'slot': r['slot'], 'coz': c})
    print(f"  {r['va']} t{hex(r['tablo'])}[{r['slot']}]: {c!r}")

json.dump({'S': {chr(k): v for k, v in S.items()}, 'segments': cikti},
          open('/home/z/my-project/scripts/v488_S8.json', 'w'), ensure_ascii=False, indent=1)
print("\nkaydedildi: v488_S8.json")
