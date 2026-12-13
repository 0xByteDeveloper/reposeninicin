#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 7 — GELİŞMİŞ S-ÇÖZÜCÜ:
- faz: tablo-başı en iyi (8 faz dene, sözlük eşleşmesi maksimize et)
- stringler null'larda böl → segmentler (uzun blob'lar dahil)
- crib-drag: sözlük kelimelerini tüm segmentlerde kaydır, tutarlı yerleştirme
- sabit nokta iterasyonu"""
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
print(f"tablo: {len(tablo)}")

rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_UZ = defaultdict(list)
for w in SOZ: SOZ_UZ[len(w)].append(w)
print(f"sözlük: {len(SOZ)}")

S, Sr = {}, {}
def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

def tutarli(w, sv):
    """w ile sv: desen aynı + mevcut S ile çelişki yok → yeni çift sayısı"""
    for c, s in zip(w, sv):
        if ord(c) in S and S[ord(c)] != s: return -1
        if s in Sr and Sr[s] != ord(c): return -1
    yeni = sum(1 for c in w if ord(c) not in S)
    return yeni

def ekle(w, sv):
    for c, s in zip(w, sv):
        S[ord(c)] = s; Sr[s] = ord(c)

# her tablo için: slotlar → ham baytlar
for t in tablo:
    sinir = [0] + t['offs']
    t['slots'] = []
    for k in range(len(sinir)):
        bas = t['pool'] + sinir[k]
        son = t['pool'] + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+12)
        b = dd[bas:son]
        if b: t['slots'].append({'va': DATA_VA+bas, 'idx': k, 'b': b, 'len': len(b)})

def sv_hesapla(b, faz):
    return [b[i] ^ CYCLE[(faz+i) % 8] for i in range(len(b))]

def segmentler(sv):
    """null'larda böl, >=3 olanları al"""
    out, cur = [], []
    for s in sv:
        if s == 0:
            if len(cur) >= 3: out.append(cur)
            cur = []
        else:
            cur.append(s)
    if len(cur) >= 3: out.append(cur)
    return out

# --- faz seçimi + iteratif çözüm ---
for t in tablo: t['faz'] = t['xx'] % 8  # başlangıç

for tur in range(20):
    degisti = False
    # 1) faz yeniden seçimi (mevcut S ile tam eşleşme sayısına göre)
    for t in tablo:
        eniyi = (-1, t['faz'])
        for f in range(8):
            skor = 0
            for sl in t['slots']:
                for seg in segmentler(sv_hesapla(sl['b'], f)):
                    for w in SOZ_UZ.get(len(seg), []):
                        if desen(w) == desen(seg) and all(S.get(ord(c)) == s for c, s in zip(w, seg)):
                            skor += 1; break
            if skor > eniyi[0]: eniyi = (skor, f)
        if eniyi[1] != t['faz']:
            t['faz'] = eniyi[1]; degisti = True
    # 2) tam segment eşleşmeleri (uzunluk tam)
    adaylar = []
    for t in tablo:
        for sl in t['slots']:
            for seg in segmentler(sv_hesapla(sl['b'], t['faz'])):
                tekrar = len(seg) - len(set(seg))
                for w in SOZ_UZ.get(len(seg), []):
                    if desen(w) != desen(seg): continue
                    y = tutarli(w, seg)
                    if y > 0:
                        adaylar.append((len(seg)+3*tekrar+y, w, seg))
    adaylar.sort(key=lambda a: -a[0])
    for guven, w, seg in adaylar[:4000]:
        if tutarli(w, seg) >= 0:
            ekle(w, seg); degisti = True
    # 3) crib-drag: kelimeleri segment İÇİNDE kaydır (parçalı eşleşme)
    crib = []
    for t in tablo:
        for sl in t['slots']:
            for seg in segmentler(sv_hesapla(sl['b'], t['faz'])):
                for L in range(5, min(14, len(seg)-2)):
                    for w in SOZ_UZ.get(L, []):
                        for pos in range(len(seg)-L+1):
                            sv2 = seg[pos:pos+L]
                            if desen(w) != desen(sv2): continue
                            y = tutarli(w, sv2)
                            if y > 0:
                                tekrar = L - len(set(sv2))
                                crib.append((L+3*tekrar+y, w, sv2))
    crib.sort(key=lambda a: -a[0])
    for guven, w, sv2 in crib[:2000]:
        if tutarli(w, sv2) >= 0:
            ekle(w, sv2); degisti = True
    print(f"tur {tur}: S={len(S)}")
    if not degisti: break

print(f"\n=== S TABLOSU ({len(S)}) ===")
for c in sorted(S, key=lambda c: S[c]):
    print(f"  {S[c]:02x} → {c!r}")

def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else '·' for s in sv)

print("\n=== TÜM TABLO ÇÖZÜMLERİ ===")
tum_str = []
for t in tablo:
    for sl in t['slots']:
        sv = sv_hesapla(sl['b'], t['faz'])
        c = coz(sv)
        tum_str.append({'va': hex(sl['va']), 'xx': f"{t['xx']:02x}", 'faz': t['faz'],
                        'idx': sl['idx'], 'coz': c})
for s in tum_str:
    print(f"  {s['va']} xx={s['xx']} f={s['faz']} [{s['idx']:2d}]: {s['coz']!r}")

json.dump({'S': {chr(k): v for k, v in S.items()}, 'strs': tum_str},
          open('/home/z/my-project/scripts/v488_S3.json', 'w'), ensure_ascii=False, indent=1)
print(f"\nkaydedildi: v488_S3.json · string: {len(tum_str)}")
