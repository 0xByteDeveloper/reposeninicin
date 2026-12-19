#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — SIKLIK HİZALAMA: l2-bayt sıklığı ↔ sözlük-harf sıklığı
+ çıpa doğrulaması (Name/Mobs/LEXAR) + sözlükle düzeltme
"""
import struct, json, re
from collections import Counter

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

def l2faz(pool, f):
    return bytes(b ^ CYCLE[(p+f)%8] for p, b in enumerate(pool))
def padskor(dec):
    s = 0; r = 0
    for b in dec:
        if b == 0: r += 1; s += r
        else: r = 0
    return s

# padding-faz (güvenilir) l2 korpusu: sadece yüksek skorlu sayfalar
korpus = Counter()
guclu = []
for s in sayfalar:
    eniyi = (-1, 0)
    for f in range(8):
        sk = padskor(l2faz(s['pool'], f))
        if sk > eniyi[0]: eniyi = (sk, f)
    s['skor'], s['faz'] = eniyi
    if s['skor'] >= 15:
        guclu.append(s)
        korpus.update(l2faz(s['pool'], s['faz']))
print(f"güçlü sayfa: {len(guclu)} · korpus: {sum(korpus.values())} bayt")

# sözlük harf sıklığı (ssd/hwid/metin domain'i)
sozluk_metin = ' '.join(SOZLUK)
harf = Counter(sozluk_metin)
print(f"sözlük: {len(sozluk_metin)} karakter, {len(harf)} farklı")

# l2-bayt sıralaması vs harf sıralaması (00 = NUL padding olarak atılır)
l2_sira = [(b, c) for b, c in korpus.most_common() if b != 0]
harf_sira = [(ch, c) for ch, c in harf.most_common()]
print("\nl2-bayt (sol) ↔ sözlük-harf (sağ) — sıklık hizalaması:")
S, Sp = {}, {}
for (b, c1), (ch, c2) in zip(l2_sira, harf_sira):
    S[ord(ch)] = b; Sp[b] = ch
    print(f"  {hex(b):>4} ×{c1:<5} ↔ {ch!r} ×{c2}")

# çıpa doğrulaması: bilinen S parçaları
CAPA = {'Name': bytes.fromhex('26103f07'),
        'Mobs': bytes.fromhex('09371303'),
        'LEXAR': bytes.fromhex('1506202f17')}
print("\nÇIPA KONTROLÜ (frekans-S ile):")
for w, seg in CAPA.items():
    ok = all(S.get(ord(c)) == b for c, b in zip(w, seg))
    print(f"  {w!r} ↔ {seg.hex()}: {'✓' if ok else '✗ ' + str([(c, hex(S.get(ord(c))), hex(b)) for c, b in zip(w, seg)])}")

# tam çözüm denemesi: S'i tüm güçlü sayfalara uygula
print("\n--- GÜÇLÜ SAYFALAR (frekans-S ile çözülmüş) ---")
for s in guclu[:14]:
    l2 = l2faz(s['pool'], s['faz'])
    coz = ''.join(Sp.get(b, '?') if b in Sp else ('␀' if b == 0 else '□') for b in l2)
    print(f"@{hex(s['va'])} faz={s['faz']} skor={s['skor']}:")
    print(f"   {coz[:100]}")
