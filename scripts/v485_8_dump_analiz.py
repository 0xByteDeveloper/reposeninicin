#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-8: dump analiz — (dosya baytı → döküm baytı) dönüşüm haritası.
Soru: 396 fark baytı nerede? dönüşüm tutarlı mı (F ikamesi)? aritmetik mi?"""
import json
from collections import Counter, defaultdict

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
DUMP = '/home/z/my-project/scripts/v485_sdumps/sdump_vmp_1.bin'
DVA, DRAW = 0x1017a000, 0xaade00

data = open(DOSYA, 'rb').read()
dump = open(DUMP, 'rb').read()
bolge = data[DRAW:DRAW+0xd000]
assert len(dump) == len(bolge) == 0xd000

# 1) fark konumları
fark = [i for i in range(0xd000) if bolge[i] != dump[i]]
print(f"[1] fark: {len(fark)} bayt / {0xd000}")
print(f"    VA aralığı: {hex(DVA+fark[0])} .. {hex(DVA+fark[-1])}" if fark else 'yok')

# 2) konum kümesileme (bitişik bloklar)
bloklar = []
for i in fark:
    if bloklar and i - bloklar[-1][1] <= 8:
        bloklar[-1][1] = i
    else:
        bloklar.append([i, i])
print(f"[2] {len(bloklar)} blok — ilk 20:")
for a, b in bloklar[:20]:
    print(f"    VA {hex(DVA+a)}-+{b-a} ({b-a+1}B): dosya {bolge[a:min(a+12,b+1)].hex(' ')} → döküm {dump[a:min(a+12,b+1)].hex(' ')}")

# 3) dönüşüm çiftleri — tutarlılık
ciftler = defaultdict(Counter)
for i in fark:
    ciftler[bolge[i]][dump[i]] += 1
print(f"[3] dönüşüm çiftleri (dosya baytı → döküm baytı):")
tutarli = 0
for giris in sorted(ciftler):
    sc = ciftler[giris]
    eniyi, oy = sc.most_common(1)[0]
    toplam = sum(sc.values())
    durum = 'TUTARLI' if len(sc) == 1 else f'ÇOKLU({len(sc)})'
    if len(sc) == 1: tutarli += 1
    print(f"    {giris:02x} → {dict(sc)}  [{durum}]")
print(f"    toplam {len(ciftler)} giriş, {tutarli} tanesi birebir")

# 4) aritmetik test: delta = döküm - dosya, xor = döküm ^ dosya
delta = Counter((dump[i]-bolge[i]) & 0xff for i in fark)
xor = Counter(dump[i] ^ bolge[i] for i in fark)
print(f"[4] en yaygın delta: {delta.most_common(5)}")
print(f"    en yaygın xor:  {xor.most_common(5)}")

# 5) 0xee sayısı (korunan-sayfa işareti) ve aynalanmayan bölgeler
ee = sum(1 for b in dump if b == 0xee)
print(f"[5] 0xee işaretli bayt: {ee}")

# 6) fark bloklarının sayfa-haritaları (v485_0_sayfalar.json havuzlarıyla örtüşme)
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
havuz_aralik = [(s['pool_va']-DVA, s['pool_va']-DVA+len(bytes.fromhex(s['pool']))) for s in sf['sayfalar']]
icinde = sum(1 for i in fark if any(a <= i < b for a, b in havuz_aralik))
print(f"[6] farkların sayfa-havuzlarına düşeni: {icinde}/{len(fark)}")
