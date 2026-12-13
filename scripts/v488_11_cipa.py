#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 11 — BRUTE-FORCE ÇIPA: tüm .rdata kelimeleri (>=6, ayırt edici desen)
× tüm slotlar × tüm 8 faz. Çelişkisiz eşleşmeleri topla, S'i kur."""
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

def sv_hesapla(b, faz):
    return [b[i] ^ CYCLE[(faz+i) % 8] for i in range(len(b))]

def segmentler(sv, minlen=4):
    out, cur = [], []
    for s in sv:
        if s == 0:
            if len(cur) >= minlen: out.append(cur)
            cur = []
        else: cur.append(s)
    if len(cur) >= minlen: out.append(cur)
    return out

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

# ayırt edicilik: tekrar çifti sayısı >= 2 VEYA uzunluk >= 10
aday_soz = []
for w in SOZ:
    if len(w) < 6: continue
    d = desen(w)
    tekrar_cift = len(w) - len(set(w))
    if tekrar_cift >= 2 or len(w) >= 10:
        aday_soz.append(w)
print(f"ayırt edici sözlük: {len(aday_soz)} / {len(SOZ)}")

# tüm slotlar
slotlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir)):
        bas = t['pool'] + sinir[k]
        son = t['pool'] + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+12)
        b = dd[bas:son]
        if b: slotlar.append((t, k, b, DATA_VA+bas))
print(f"slot: {len(slotlar)}")

# her kelime: her fazda her slotta segment içinde ara
# (kelime, segment) desen eşleşmesi → (faz, sval dizisi) adayları
bulunan = defaultdict(list)   # kelime → [(faz, sv, va, tablo_idx)]
for t, k, b, va in slotlar:
    for f in range(8):
        for seg in segmentler(sv_hesapla(b, f), minlen=6):
            dseg = desen(seg)
            for w in aday_soz:
                if len(w) != len(seg): continue
                if desen(w) != dseg: continue
                bulunan[w].append((f, seg, va, t['off']+DATA_VA, k))
print(f"desen eşleşen kelime: {len(bulunan)}")

# çelişki çözümü: her kelime için tüm adaylar aynı sval-ataması VERİYOR MU?
S, Sr = {}, {}
kabul = []
for w in sorted(bulunan, key=lambda w: -len(bulunan[w])):
    adaylar = bulunan[w]
    # kelimenin sval ataması adaylar arasında tutarlı mı?
    atanmis = {}
    tutarli = True
    for f, seg, va, tva, k in adaylar:
        for c, s in zip(w, seg):
            if c in atanmis:
                if atanmis[c] != s: tutarli = False; break
            else:
                atanmis[c] = s
        if not tutarli: break
    if not tutarli: continue
    # mevcut S ile çelişki?
    cakisma = False
    for c, s in atanmis.items():
        if ord(c) in S and S[ord(c)] != s: cakisma = True; break
        if s in Sr and Sr[s] != ord(c): cakisma = True; break
    if cakisma: continue
    # KABUL
    for c, s in atanmis.items():
        S[ord(c)] = s; Sr[s] = ord(c)
    kabul.append((w, len(adaylar), adaylar[0][2], adaylar[0][3]))

print(f"\n=== KABUL EDİLEN ÇIPALAR ({len(kabul)}) ===")
for w, n, va, tva in kabul:
    print(f"  {w!r} ×{n} @ {hex(va)} (tablo {hex(tva)})")

print(f"\n=== S ({len(S)}) ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

json.dump({'S': {chr(k): v for k, v in S.items()},
           'cipalar': [(w, n, hex(va), hex(tva)) for w, n, va, tva in kabul]},
          open('/home/z/my-project/scripts/v488_S7.json', 'w'), ensure_ascii=False, indent=1)
print("kaydedildi: v488_S7.json")
