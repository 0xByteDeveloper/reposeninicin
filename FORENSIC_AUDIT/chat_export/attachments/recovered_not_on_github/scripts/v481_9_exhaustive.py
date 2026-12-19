#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — SON ÇÖZÜM: tam doğrulamalı exhaustive hizalama
Geçerli eşleşme koşulları (kelime içi + global):
  - kelime içinde tekrarlanan harf → aynı l2 baytı
  - kelime içinde tekrarlanan l2 baytı → aynı harf
  - global S/Sp ile çelişki yok
Uzun + tekrarlı kelimeler en güvenilir; S bunlardan kurulur.
"""
import struct, json, re
from collections import Counter, defaultdict

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]
SOZLUK = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]

sayfalar = []
i = 0
while i < len(dd) - 24:
    if 0x1017a000 <= DVA+i < 0x10187000 and dd[i] == 0x01 and dd[i+2] == 0x00 and dd[i+1] >= 0x80:
        j = i + 3
        v0 = struct.unpack_from('<H', dd, j)[0]
        if 0 < v0 < 0x800:
            offs = [v0]
            while True:
                v = struct.unpack_from('<H', dd, j + 2*len(offs))[0]
                if v == 0: break
                if offs[-1] < v < 0x800 and len(offs) < 60: offs.append(v)
                else: break
            if len(offs) >= 3:
                pool_off = j + 2*len(offs) + 2
                while pool_off < len(dd) and dd[pool_off] == 0x00: pool_off += 1
                k = pool_off; son = pool_off + offs[-1]
                while k < pool_off + offs[-1] + 512:
                    if dd[k] == 0x00 or dd[k] >= 0x80:
                        r = k
                        while r < len(dd) and (dd[r] == 0x00 or dd[r] >= 0x80): r += 1
                        if r - k >= 4: son = k; break
                        k = r
                    else: k += 1
                else: son = pool_off + offs[-1]
                if len(dd[pool_off:son]) >= 16:
                    sayfalar.append(dict(va=DVA+i, xx=dd[i+1], offs=offs,
                                         pool_va=DVA+pool_off, pool=dd[pool_off:son]))
                i = max(son, i+1); continue
    i += 1
print(f"sayfa: {len(sayfalar)}")

def l2faz(pool, f):
    return bytes(b ^ CYCLE[(p+f)%8] for p, b in enumerate(pool))

# --- 1) tüm (sayfa,faz) l2'lerinde tüm sözlük kelimelerini tüm konumlarda tara ---
# geçerli eşleşme: kelime-içi tutarlı + global S/Sp ile uyumlu (S başta boş)
# sonra S'yi en uzun eşleşmelerden kur; çelişkide alttaki (kısa) eşleşmeyi at
eslesmeler = []  # (uzunluk, sayfa, faz, konum, kelime, l2seg)
S, Sp = {}, {}
def temiz():
    S.clear(); Sp.clear()

def kelime_gecerli(w, seg):
    # kelime içi: aynı harf → aynı bayt; aynı bayt → aynı harf
    loka, lokr = {}, {}
    for pc, lc in zip(w, seg):
        pi, li = ord(pc), lc
        if pi in loka:
            if loka[pi] != li: return False
        elif li in lokr:
            if lokr[li] != pi: return False
        else:
            loka[pi] = li; lokr[li] = pi
        if pi in S and S[pi] != li: return False
        if li in Sp and Sp[li] != pi: return False
    return True

# tüm adayları topla (S boşken) — sadece kelime-içi kuralıyla
adaylar = []
for w in SOZLUK:
    if not (5 <= len(w) <= 40): continue
    if not w.isprintable(): continue
    # tekrar yapısı skoru: tekrarlanan harf sayısı (güvenilirlik)
    tekrar = len(w) - len(set(w))
    adaylar.append((len(w) + tekrar*2, w))
adaylar.sort(reverse=True)
print(f"aday: {len(adaylar)}")

# her sayfa+faz için l2 önden hesapla
L2 = {}
for s in sayfalar:
    for f in range(8):
        L2[(s['va'], f)] = l2faz(s['pool'], f)

print("taranıyor (sayfa×faz×konum×kelime)...")
bulunan = []
for s in sayfalar:
    for f in range(8):
        l2 = L2[(s['va'], f)]
        for w in [a[1] for a in adaylar if a[0] >= 14]:
            L = len(w)
            wb = w.encode()
            for pos in range(0, len(l2) - L + 1):
                seg = l2[pos:pos+L]
                if kelime_gecerli(w, seg):
                    bulunan.append((len(w), s['va'], f, pos, w, seg.hex()))
bulunan.sort(key=lambda x: -x[0])
print(f"aday eşleşme: {len(bulunan)} (uzunluk≥5, güven≥14)")
for b in bulunan[:25]:
    print(f"  len={b[0]} @{hex(b[1])} faz={b[2]} +{b[3]}: {b[4]!r} ↔ {b[5]}")
json.dump(bulunan[:400], open('/home/z/my-project/scripts/v481_eslesmeler.json','w'), indent=1)
