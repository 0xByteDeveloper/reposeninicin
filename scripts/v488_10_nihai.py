#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 10 — NİHAİ ÇÖZÜCÜ v1:
- Çekirdek: SANDISK + vextractf128 (17 çift, doğrulanmış)
- Faz: tablo-başına empirik (8 faz × sözlük eşleşme skoru)
- Kabul: anchoring (>=2 bilinen çift) VEYA uzunluk>=6 + >=1 bilinen
- Sabit nokta iterasyonu"""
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
print(f"tablo: {len(tablo)}")

rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_UZ = defaultdict(list)
for w in SOZ: SOZ_UZ[len(w)].append(w)

# --- çekirdek ---
S, Sr = {}, {}
for w in ['SANDISK', 'vextractf128']:
    pass
# SANDISK sval'lerini bul (faz taramasıyla): [35,36,21,34,3b,35,10]
CEKIRDEK = [('S', 0x35), ('A', 0x36), ('N', 0x21), ('D', 0x34), ('I', 0x3b), ('K', 0x10),
            ('v', 0x33), ('e', 0xee), ('x', 0x85), ('t', 0xc8), ('r', 0xb3), ('a', 0xb7),
            ('c', 0xfa), ('f', 0xe3), ('1', 0x63), ('2', 0xb2), ('8', 0x73)]
for ch, sv in CEKIRDEK:
    S[ord(ch)] = sv; Sr[sv] = ord(ch)
print(f"çekirdek: {len(S)} çift")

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

# tüm (tablo, slot) ham baytları
slotlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir)):
        bas = t['pool'] + sinir[k]
        son = t['pool'] + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+12)
        b = dd[bas:son]
        if b: slotlar.append({'t': t, 'idx': k, 'b': b, 'va': DATA_VA+bas})

def uygun_mu(w, sv):
    """None → çelişki; else (bilinen, yeni)"""
    bil = yen = 0
    for c, s in zip(w, sv):
        if ord(c) in S:
            if S[ord(c)] != s: return None
            bil += 1
        elif s in Sr:
            if Sr[s] != ord(c): return None
        else: yen += 1
    return (bil, yen)

# --- FAZ SEÇİMİ (sabit nokta ile birlikte) ---
for t in tablo: t['faz'] = t['xx'] % 8

for buyuk_tur in range(12):
    # 1) faz seçimi
    faz_degisti = 0
    for t in tablo:
        eniyi = (-1, t['faz'])
        for f in range(8):
            skor = 0
            for sl in slotlar:
                if sl['t'] is not t: continue
                for seg in segmentler(sv_hesapla(sl['b'], f)):
                    for w in SOZ_UZ.get(len(seg), []):
                        if desen(w) != desen(seg): continue
                        d = uygun_mu(w, seg)
                        if d and d[1] == 0: skor += 2      # tam bilinen
                        elif d and d[0] >= 2: skor += 1     # sağlam çapa
            if skor > eniyi[0]: eniyi = (skor, f)
        if eniyi[1] != t['faz']:
            t['faz'] = eniyi[1]; faz_degisti += 1
    # 2) eşleşme kabulü
    adaylar = []
    for sl in slotlar:
        for seg in segmentler(sv_hesapla(sl['b'], sl['t']['faz'])):
            tekrar = len(seg) - len(set(seg))
            for w in SOZ_UZ.get(len(seg), []):
                if desen(w) != desen(seg): continue
                d = uygun_mu(w, seg)
                if d is None or d[1] == 0: continue
                bil, yen = d
                if bil >= 2 or (len(seg) >= 6 and bil >= 1) or (len(seg) >= 9 and tekrar >= 2):
                    guven = bil*4 + yen + tekrar*3 + len(seg)
                    adaylar.append((guven, w, seg))
    adaylar.sort(key=lambda a: -a[0])
    eklendi = 0
    for guven, w, seg in adaylar[:600]:
        d = uygun_mu(w, seg)
        if d and d[1] > 0:
            for c, s in zip(w, seg):
                S[ord(c)] = s; Sr[s] = ord(c)
            eklendi += 1
    print(f"tur {buyuk_tur}: faz-değişim={faz_degisti} kabul={eklendi} S={len(S)}")
    if eklendi == 0 and faz_degisti == 0: break

print(f"\n=== S TABLOSU ({len(S)}) ===")
for s in sorted(Sr):
    print(f"  {s:02x} → {chr(Sr[s])!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '□' for s in sv)

print("\n=== TÜM SLOT ÇÖZÜMLERİ ===")
sonuc = []
for sl in slotlar:
    sv = sv_hesapla(sl['b'], sl['t']['faz'])
    c = coz(sv)
    sonuc.append({'va': hex(sl['va']), 'tablo': hex(sl['t']['off']+DATA_VA), 'idx': sl['idx'],
                  'faz': sl['t']['faz'], 'coz': c})
for r in sonuc:
    print(f"  {r['va']} t{r['tablo']} f{r['faz']} [{r['idx']:2d}]: {r['coz']!r}")

json.dump({'S': {chr(k): v for k, v in S.items()}, 'slotlar': sonuc},
          open('/home/z/my-project/scripts/v488_S6.json', 'w'), ensure_ascii=False, indent=1)
print(f"\nkaydedildi: v488_S6.json")
