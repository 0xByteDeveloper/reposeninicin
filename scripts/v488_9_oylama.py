#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 9 — TEMİZ ÇEKİRDEK + OYLAMALI ÇIPA AVCISI.
Çekirdek: SANDISK + vextractf128 (doğrulanmış).
Yöntem: tüm .rdata kelimelerini (>=5) tüm segmentlerde kaydır;
desen + çekirdek tutarlılığı; (sval,char) çifti oy sistemi;
oy >= 2 olan çiftler kabul → genişlet → tekrar."""
import struct, json, re
from collections import defaultdict, Counter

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
            segs.append((DATA_VA+bas, seg))
print(f"tablo: {len(tablo)} · segment: {len(segs)}")

# TEMİZ çekirdek
S, Sr = {}, {}
def cekirdek_ekle(w, sv):
    for c, s in zip(w, sv):
        assert ord(c) not in S or S[ord(c)] == s
        assert s not in Sr or Sr[s] == ord(c)
        S[ord(c)] = s; Sr[s] = ord(c)
# SANDISK segmentini bul
for va, seg in segs:
    if len(seg) == 7 and seg[0] == 0x35 and seg[5] == 0x10 and len(set(seg)) == 6:
        cekirdek_ekle('SANDISK', seg); print(f"SANDISK @ {hex(va)}: {[hex(x) for x in seg]}"); break
for va, seg in segs:
    if len(seg) == 12 and seg[0] == 0x33 and seg[11] == 0x73 and len(set(seg)) == 11:
        cekirdek_ekle('vextractf128', seg); print(f"vextractf128 @ {hex(va)}: {[hex(x) for x in seg]}"); break
print(f"çekirdek: {len(S)} çift")

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

def tutarli_mi(w, sv):
    """desen aynı, S ile çelişki yok, >=1 çekirdek çifti"""
    cekirdek_cepti = 0
    for c, s in zip(w, sv):
        if ord(c) in S:
            if S[ord(c)] != s: return False
            cekirdek_cepti += 1
        elif s in Sr:
            if Sr[s] != ord(c): return False
    return cekirdek_cepti >= 1

for tur in range(30):
    # oylama: (sval, charcode) → oy
    oy = Counter()
    neresi = defaultdict(list)
    for va, seg in segs:
        dseg = desen(seg)
        for w in SOZ:
            L = len(w)
            if L < 5 or L > len(seg): continue
            for pos in range(len(seg)-L+1):
                sv2 = seg[pos:pos+L]
                if desen(w) != desen(sv2): continue
                if not tutarli_mi(w, sv2): continue
                for c, s in zip(w, sv2):
                    if ord(c) not in S:
                        oy[(s, ord(c))] += 1
                        neresi[(s, ord(c))].append((w, hex(va)))
    if not oy: break
    # en çok oylanan çiftleri kabul et (oy>=2)
    sirali = oy.most_common()
    eklendi = 0
    for (s, c), o in sirali:
        if o < 2: break
        if s in Sr or c in S:  # çakışma kontrolü
            if Sr.get(s) == c: continue
            if s in Sr or c in S: continue
        S[c] = s; Sr[s] = c; eklendi += 1
    print(f"tur {tur}: aday-çift={len(oy)} kabul={eklendi} S={len(S)} (en yüksek oy: {sirali[0] if sirali else None})")
    if eklendi == 0:
        # oy=1 ama uzun kelime + çok çekirdek: en iyi tekliyi dene
        en_iyi = None
        for (s, c), o in sirali:
            kelimeler = neresi[(s, c)]
            uz = max(len(w) for w, _ in kelimeler)
            if uz >= 8 and (en_iyi is None or uz > en_iyi[2]):
                en_iyi = (s, c, uz)
        if en_iyi:
            s, c, uz = en_iyi
            if s not in Sr and c not in S:
                S[c] = s; Sr[s] = c; eklendi += 1
                print(f"  tekli kabul: {chr(c)!r}={s:02x} (kelime uzunluğu {uz})")
    if eklendi == 0: break

print(f"\n=== S TABLOSU ({len(S)}) ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '□' for s in sv)

print("\n=== ÖRNEK ÇÖZÜMLER ===")
for va, seg in segs[:80]:
    print(f"  {hex(va)}: {coz(seg)!r}")

json.dump({'S': {chr(k): v for k, v in S.items()}},
          open('/home/z/my-project/scripts/v488_S5.json', 'w'), ensure_ascii=False, indent=1)
print("kaydedildi: v488_S5.json")
