#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 4 — GENİŞ SÖZLÜK + DESEN EŞLEŞMESİ (S tablosunu kabul-kurallı büyüt).

Sözlük = unpacked Mobware DLL stringleri (50K) + runtime delta (1870) +
         Singularity .rdata (5.5K) — doğru domain (aynı yazar, aynı menü stili).
Eşleşme: uzunluk + tekrar-deseni + bilinen-S çıpa uyumu (V488_12 mantığı).
Kabul: adaylar tur-tur işlenir; bijeksiyon korunur.
"""
import struct, json, re
from collections import defaultdict, Counter

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW + 0x600000]

# ---- tablolar + kayıtlar (V488_12 katı parser) ----
tablo = []; i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i + 2] == 0x00 and 0x40 <= dd[i + 1]:
        j = i + 3; offs = []; ok = True
        while True:
            if j + 2 > len(dd): ok = False; break
            v = struct.unpack_from('<H', dd, j)[0]
            if v == 0: break
            if not (0 < v < 0x800) or (offs and not (offs[-1] < v)): ok = False; break
            offs.append(v); j += 2
            if len(offs) > 100: ok = False; break
        if ok and len(offs) >= 2:
            tablo.append({'va': DATA_VA + i, 'pool': DATA_VA + j + 2, 'offs': offs})
            i = j + 2 + offs[-1]; continue
    i += 1
kayitlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir) - 1):
        va_b = t['pool'] + sinir[k]; va_s = t['pool'] + sinir[k + 1]; n = va_s - va_b
        if n <= 0 or va_b - DATA_VA + n > len(dd): continue
        sv = [dd[va_b - DATA_VA + q] ^ CYCLE[(va_b + q) % 8] for q in range(n)]
        pos = 0
        for e in range(len(sv) + 1):
            if e == len(sv) or sv[e] == 0:
                if e - pos >= 3:
                    kayitlar.append({'va': va_b + pos, 'sv': sv[pos:e], 'tablo': t['va']})
                pos = e + 1
print(f'tablo {len(tablo)} · kayıt {len(kayitlar)} · char {sum(len(r["sv"]) for r in kayitlar)}')

# ---- X uzayı analizi (Türkçe UTF-8 baytları?) ----
xf = Counter()
for r in kayitlar:
    for x in r['sv']:
        if x: xf[x] += 1
yuksek = sorted([x for x in xf if x >= 0x80])
print(f'X>=0x80 sayısı: {len(yuksek)}', [hex(x) for x in yuksek[:20]])
print(f'X>=0x80 toplam frekans: {sum(xf[x] for x in yuksek)} / {sum(xf.values())}')

# ---- GENİŞ SÖZLÜK ----
dllmw = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
kelimeler = set()
for m in re.finditer(rb'[\x20-\x7e]{3,}', dllmw):
    kelimeler.add(m.group().decode())
for m in re.finditer(rb'[\x20-\x7e]{3,}', data[0xa02c00:0xa02c00 + 0xab200]):
    kelimeler.add(m.group().decode())
delta = open('/home/z/my-project/scripts/v489_kanit/havuz_delta_1816.bin', 'rb').read()
for m in re.finditer(rb'[\x20-\x7e]{3,}', delta):
    kelimeler.add(m.group().decode())
print('sözlük kelime sayısı:', len(kelimeler))

SOZ_UZ = defaultdict(list)
for w in kelimeler:
    if 2 < len(w) < 200:
        SOZ_UZ[len(w)].append(w)

# ---- çekirdek S ----
S, Sr = {}, {}
for ch, x in [('%', 0x16), ('s', 0x34), (',', 0x32), (' ', 0x33), ('.', 0x10),
              ('0', 0x0B), ('f', 0x37), ('p', 0x24), ('x', 0x03)]:
    S[ord(ch)] = x; Sr[x] = ord(ch)

def desen(seq):
    g, out = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        out.append(g[x])
    return tuple(out)

def degerlendir(w, sv):
    bil = yen = 0
    for c, x in zip(w, sv):
        oc = ord(c)
        if oc in S:
            if S[oc] != x: return None
            bil += 1
        elif x in Sr:
            if Sr[x] != oc: return None
        else:
            yen += 1
    return (bil, yen)

kabuller = []
for tur in range(40):
    adaylar = []
    for r in kayitlar:
        sv = r['sv']
        tekrar = len(sv) - len(set(sv))
        for w in SOZ_UZ.get(len(sv), []):
            if desen(w) != desen(sv): continue
            d = degerlendir(w, sv)
            if d is None or d[1] == 0: continue
            bil, yen = d
            if bil >= 3 or (len(sv) >= 5 and bil >= 2) or (len(sv) >= 7 and bil >= 1):
                adaylar.append((bil * 5 + yen + tekrar * 3 + len(sv), w, sv, r['va']))
    if not adaylar: break
    adaylar.sort(key=lambda a: -a[0])
    eklendi = 0
    for guven, w, sv, va in adaylar[:900]:
        d = degerlendir(w, sv)
        if d and d[1] > 0:
            for c, x in zip(w, sv):
                S[ord(c)] = x; Sr[x] = ord(c)
            eklendi += 1
            kabuller.append((w, hex(va), guven))
    print(f'tur {tur}: aday {len(adaylar)} kabul {eklendi} S={len(S)}')
    if eklendi == 0: break

print(f'\n=== KABULLER ({len(kabuller)}) ===')
for w, va, g in kabuller[:60]:
    print(f'  {w!r} @ {va}  (güven {g})')

print(f'\n=== S ({len(S)}) ===')
satir = {}
for x, oc in Sr.items():
    satir[x] = chr(oc) if 0x20 <= oc < 0x7F else f'\\x{oc:02x}'
for x in sorted(satir):
    print(f'  {x:02x} → {satir[x]!r}')

json.dump({'S': {chr(k): v for k, v in S.items()}},
          open('/home/z/my-project/scripts/v490_S_sozluk.json', 'w'), ensure_ascii=False, indent=1)
