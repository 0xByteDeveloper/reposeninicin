#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 8 — KATI ÇÖZÜCÜ: faz=xx%8 SABİT, v488_6 çekirdeği + tam-segment eşleşme.
Kabul kuralı: bilinen-çift ≥2 VEYA (uzunluk≥6 VE tekrar≥1). Çelişki = red."""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x600000]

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
            tablo.append({'off': i, 'xx': dd[i+1], 'offs': offs, 'pool': j+2})
            i = j + 2 + offs[-1]; continue
    i += 1

rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_UZ = defaultdict(list)
for w in SOZ: SOZ_UZ[len(w)].append(w)

# v488_6 doğrulanmış çekirdek
CEKIRDEK = {'S':0x35,'A':0x36,'N':0x21,'D':0x34,'I':0x3b,'K':0x10,'v':0x33,'e':0xee,'x':0x85,
            't':0xc8,'r':0xb3,'a':0xb7,'c':0xfa,'f':0xe3,'1':0x63,'2':0xb2,'8':0x73,
            'G':0x13,'H':0x54,'P':0x09,'T':0x20,'d':0x04,'g':0x2c,'i':0x1d,'l':0x23,
            'n':0x0f,'s':0x18,'u':0xe5,' ':'\x2f' and 0x2f,'/':0x01,'4':0x25,'3':0x12,'%':0x31}
S, Sr = {}, {}
for c, s in CEKIRDEK.items():
    S[ord(c)] = s; Sr[s] = ord(c)
print(f"çekirdek: {len(S)}")

def sv_hesapla(b, faz):
    return [b[i] ^ CYCLE[(faz+i) % 8] for i in range(len(b))]

def segmentler(sv):
    out, cur = [], []
    for s in sv:
        if s == 0:
            if len(cur) >= 4: out.append(cur)
            cur = []
        else: cur.append(s)
    if len(cur) >= 4: out.append(cur)
    return out

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

# tüm segmentler (faz sabit xx%8)
segs = []
for t in tablo:
    faz = t['xx'] % 8
    sinir = [0] + t['offs']
    for k in range(len(sinir)):
        bas = t['pool'] + sinir[k]
        son = t['pool'] + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+12)
        b = dd[bas:son]
        if not b: continue
        for seg in segmentler(sv_hesapla(b, faz)):
            segs.append({'va': DATA_VA+bas, 'seg': seg})
print(f"segment: {len(segs)}")

def degerlendir(w, sv):
    """(bilirli, yeni, cakisma) — tutarlıysa ekle değil"""
    bilirli = yeni = 0
    for c, s in zip(w, sv):
        if ord(c) in S:
            if S[ord(c)] != s: return None
            bilirli += 1
        elif s in Sr:
            if Sr[s] != ord(c): return None
        else:
            yeni += 1
    return (bilirli, yeni)

kabul_log = []
for tur in range(25):
    adaylar = []
    for rec in segs:
        seg = rec['seg']
        tekrar = len(seg) - len(set(seg))
        for w in SOZ_UZ.get(len(seg), []):
            if desen(w) != desen(seg): continue
            d = degerlendir(w, seg)
            if d is None: continue
            bilirli, yeni = d
            if yeni == 0: continue
            # KATI kural
            if bilirli >= 2 or (len(seg) >= 6 and tekrar >= 1) or len(seg) >= 8:
                guven = bilirli*3 + yeni + tekrar*2 + len(seg)
                adaylar.append((guven, w, seg, rec['va']))
    if not adaylar: break
    adaylar.sort(key=lambda a: -a[0])
    eklendi = 0
    for guven, w, seg, va in adaylar[:500]:
        d = degerlendir(w, seg)
        if d is not None and d[1] > 0:
            for c, s in zip(w, seg):
                S[ord(c)] = s; Sr[s] = ord(c)
            eklendi += 1
            kabul_log.append((w, hex(va)))
    print(f"tur {tur}: aday={len(adaylar)} kabul={eklendi} S={len(S)}")
    if eklendi == 0: break

print(f"\n=== KABUL EDİLEN ANA KELİMELER (ilk 40) ===")
for w, va in kabul_log[:40]:
    print(f"  {w!r} @ {va}")

print(f"\n=== S TABLOSU ({len(S)}) — sval sıralı ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '□' for s in sv)

print("\n=== TÜM SEGMENT ÇÖZÜMLERİ ===")
cikti = []
for rec in segs:
    c = coz(rec['seg'])
    cikti.append({'va': hex(rec['va']), 'coz': c, 'sv': rec['seg']})
    print(f"  {rec['va']}: {c!r}")

json.dump({'S': {chr(k): v for k, v in S.items()}, 'segments': cikti},
          open('/home/z/my-project/scripts/v488_S4.json', 'w'), ensure_ascii=False, indent=1)
print(f"\nkaydedildi: v488_S4.json · segment: {len(segs)}")
