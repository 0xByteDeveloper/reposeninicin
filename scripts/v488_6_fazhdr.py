#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 6 — FAZ = hdr_xx % 8 hipotezini doğrula + null-yapısı + sözlük eşleştirme.
Model: sval[i] = cipher[i] ⊕ CYCLE[(faz + i) % 8], faz = tablo başlığı 2. baytı % 8
Stringler null-sonlu; slotlar ofsetlerle tanımlı."""
import struct, json, re
from collections import defaultdict, Counter

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
dd = data[DATA_RAW:DATA_RAW+0x600000]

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
            tablo.append((i, dd[i+1], offs, j+2))
            i = j + 2 + offs[-1]; continue
    i += 1
print(f"tablo: {len(tablo)}")

# --- decode + null yapısı ---
tum_sv = Counter()
strs = []
null_sonlu = 0; nulls_toplam = 0
for (off, xx, offs, pool_off) in tablo:
    faz = xx % 8
    # slotlar
    sinir = [0] + offs
    for k in range(len(sinir)):
        bas = pool_off + sinir[k]
        son = pool_off + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+12)
        b = dd[bas:son]
        if not b: continue
        sv = [b[t] ^ CYCLE[(faz+t) % 8] for t in range(len(b))]
        strs.append({'va': DATA_VA+bas, 'xx': xx, 'faz': faz, 'idx': k, 'sv': sv})
        tum_sv.update(sv)
        if 0 in sv:
            nulls_toplam += sv.count(0)
            # null'a kadar olan kısım string, sonrası dolgu
null_oran = nulls_toplam / sum(tum_sv.values())
print(f"string: {len(strs)} · toplam sval: {sum(tum_sv.values())} · null oranı: %{null_oran*100:.1f}")

# --- sözlük ---
rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_LEN = defaultdict(list)
for w in SOZ: SOZ_LEN[len(w)].append(w)

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

# --- null'a kadar string + sözlük desen eşleştir (çelişkisiz sabit nokta) ---
S, Sr = {}, {}
def dene_ekle(w, sv):
    for c, s in zip(w, sv):
        if ord(c) in S and S[ord(c)] != s: return False
        if s in Sr and Sr[s] != ord(c): return False
    for c, s in zip(w, sv):
        S[ord(c)] = s; Sr[s] = ord(c)
    return True

# stringler: null'a kadar kes
kesikli = []
for st in strs:
    sv = st['sv']
    if 0 in sv:
        n = sv.index(0)
        if n >= 3: kesikli.append((st, sv[:n]))
    elif len(sv) >= 3:
        kesikli.append((st, sv))
print(f"null-kesikli string: {len(kesikli)}")

for tur in range(15):
    adaylar = []
    for st, sv in kesikli:
        tekrar = len(sv) - len(set(sv))
        for w in SOZ_LEN.get(len(sv), []):
            if desen(w) != desen(sv): continue
            yeni = sum(1 for c in w if ord(c) not in S) + sum(1 for s in sv if s not in Sr)
            if yeni == 0: continue
            guven = len(sv) + 3*tekrar
            adaylar.append((guven, w, sv))
    adaylar.sort(key=lambda a: (-a[0], -sum(1 for c in a[1] if ord(c) not in S)))
    eklendi = 0
    for guven, w, sv in adaylar[:3000]:
        if dene_ekle(w, sv): eklendi += 1
    print(f"tur {tur}: aday={len(adaylar)} kabul={eklendi} S={len(S)}")
    if eklendi == 0: break

print(f"\n=== S TABLOSU ({len(S)}) ===")
for c in sorted(S): print(f"  {c!r} → {S[c]:02x}")

print("\n=== ÇÖZÜLMÜŞ STRINGLER ===")
def coz(sv):
    return ''.join(chr(Sr[s]) if s in Sr else ('·' if s == 0 else '□') for s in sv)
gorulen = 0
for st, sv in kesikli:
    if gorulen >= 60: break
    c = coz(sv)
    bilinmeyen = c.count('□')
    if len(sv) >= 5:
        print(f"  {hex(st['va'])} xx={st['xx']:02x} f={st['faz']} [{st['idx']}]: {c!r}")
        gorulen += 1

json.dump({'S': {chr(k): v for k, v in S.items()},
           'faz_kural': 'hdr_xx % 8',
           'strs': [{'va': hex(st['va']), 'xx': st['xx'], 'idx': st['idx'], 'coz': coz(sv)} for st, sv in kesikli]},
          open('/home/z/my-project/scripts/v488_S2.json', 'w'), ensure_ascii=False, indent=1)
print("\nkaydedildi: v488_S2.json")
