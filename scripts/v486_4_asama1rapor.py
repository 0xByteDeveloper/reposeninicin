#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 4 — aşama1 optimize: tek tur, adaylar erken-redli, F + çapa kelimesi raporu."""
import json, re
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))

havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
rdata = data[0xa02c00:0xa02c00+0xab200]
kod_mu = lambda w: (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('EB ?' in w) or ('CC CC' in w)
sozluk = sorted({w for w in (m.decode() for m in re.findall(rb'[!-~]{3,}', rdata)) if not kod_mu(w)})
soz_uz = defaultdict(list)
for w in sozluk:
    soz_uz[len(w)].append(w)

F = {}; Fr = {}
def F_ekle(b, c):
    if b in F and F[b] != c: return False
    if c in Fr and Fr[c] != b: return False
    F[b] = c; Fr[c] = b
    return True
for b, c in [(0x14, 'N'), (0x06, 'a'), (0x2b, 'm'), (0x01, 'e'), (0x22, ':'),
             (0x26, ' '), (0x35, '%'), (0x11, 's')]:
    F_ekle(b, c)

def uyumlu(hav, i, w):
    yerel = {}
    for j in range(len(w)):
        b = hav[i+j]
        c = w[j]
        fb = F.get(b)
        if fb is not None and fb != c:
            return None
        fc = Fr.get(c)
        if fc is not None and fc != b:
            return None
        if c in yerel:
            if yerel[c] != b:
                return None
        else:
            yerel[c] = b
        # ters
    ters = {}
    for c, b in yerel.items():
        if b in ters and ters[b] != c:
            return None
        ters[b] = c
    return yerel

# aday tarama — tek tur, erken red zaten uyumlu() içinde
adaylar = []
for hav in havuzlar:
    L = len(hav)
    for i in range(L):
        for U, kelimeler in soz_uz.items():
            if i + U > L:
                continue
            for w in kelimeler:
                yerel = uyumlu(hav, i, w)
                if yerel is None:
                    continue
                yeni = sum(1 for c, b in yerel.items() if b not in F)
                tekrar = len(w) - len(set(w))
                guven = U + 2*tekrar + 3*yeni
                adaylar.append((guven, yeni, i, w, yerel, hav))
adaylar.sort(key=lambda a: (-a[0], -a[1]))
print(f"toplam aday: {len(adaylar)} — ilk 40:")
for g, y, i, w, yerel, hav in adaylar[:40]:
    yeni_ciftler = {f'{b:02x}': c for c, b in yerel.items() if b not in F}
    print(f"  güven={g:3d} yeni={y} +{i:3d} {w!r:30s} → yeni çiftler: {yeni_ciftler}")

# kabul: sırayla, çakışmasız
kabul = []
for g, y, i, w, yerel, hav in adaylar:
    ok = True
    for c, b in yerel.items():
        if b in F and F[b] != c: ok = False; break
        if c in Fr and Fr[c] != b: ok = False; break
    if not ok:
        continue
    once = len(F)
    for c, b in yerel.items():
        F_ekle(b, c)
    if len(F) > once:
        kabul.append((w, {f'{b:02x}': c for c, b in yerel.items()}))

print(f"\nkabul: {len(kabul)} · F: {len(F)} giriş")
print("\n=== F TABLOSU ===")
for b in sorted(F):
    print(f"  {b:02x} → {F[b]!r}")

def coz(hav):
    return ''.join(F.get(b, '·') for b in hav)

print("\n=== KULLANICI 15 ===")
for k in kull:
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    print(f"  {hex(va)}: {coz(hav[rel:rel+k['uzunluk']])!r}")

for va in (0x1017f3e4, 0x10181664, 0x101817b8, 0x1017fe38, 0x1018283c):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    print(f"--- {hex(va)} ---")
    print(coz(bytes.fromhex(s['pool']))[:330])

json.dump({'F': {f'{b:02x}': c for b, c in F.items()}},
          open('/home/z/my-project/scripts/v486_F_asama1.json', 'w'), indent=1)
print("kaydedildi: v486_F_asama1.json")
