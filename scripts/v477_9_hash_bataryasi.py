#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-9: H4-2b (h) — temiz V seti + geniş hash ailesi kırma denemesi.

  1) Veri hasadından: her API'nin ÇOĞUNLUK V'si (stub kopyaları arası
     oy birliği) — junk okumaları eler.
  2) Çarpışma analizi: temiz V'ler API-başına tekil mi?
  3) Hash ailesi bataryası: rol/ror-xor/add/mul akümülatörleri, dword
     adımlı varyantlar, dll-önekli/baş-harf-büyük/küçük/UTF-16 biçimler.
     Kabul: TÜM temiz çiftler tek aile+parametre altında eşleşmeli.
"""
import json
import sys
from collections import Counter, defaultdict

KOK = '/home/z/my-project'
kayit = json.load(open(f'{KOK}/out/v477/veri_hasadi.json'))

oy = defaultdict(Counter)
for r in kayit:
    for _t, v in r['okv_okuma']:
        oy[r['api']][v] += 1
temiz = {}
for api, c in oy.items():
    v, n = c.most_common(1)[0]
    temiz[api] = (v, n, sum(c.values()))
print(f"temiz API sayısı: {len(temiz)}")
cakisma = defaultdict(list)
for api, (v, n, t) in temiz.items():
    cakisma[v].append(api)
carpan = {v: a for v, a in cakisma.items() if len(a) > 1}
print(f"temiz-V çarpışması: {len(carpan)}")
for v, a in list(carpan.items())[:8]:
    print(f"  {v}: {[x.split('!')[-1] for x in a]}")

# güvenilir set: oy oranı >= 2/3 olanlar
guvenilir = {api: int(v, 16) for api, (v, n, t) in temiz.items()
             if n >= 2 and n / t >= 0.5}
print(f"güvenilir çift (oy≥%50): {len(guvenilir)}")

CIFTLER = [(api, v) for api, v in guvenilir.items()]
json.dump({api: [v, n, t] for api, (v, n, t) in temiz.items()},
          open(f'{KOK}/out/v477/temiz_v.json', 'w'), indent=1)


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def ror(v, n):
    n &= 31
    return ((v >> n) | (v << (32 - n))) & 0xFFFFFFFF


def isim_biçimleri(api):
    dll, ad = api.split('!')
    üret = [
        ('ad', ad.encode()),
        ('ad0', ad.encode() + b'\0'),
        ('AD', ad.upper().encode()),
        ('ad_utf16', ad.encode('utf-16-le')),
        ('dll_ad', (dll + '!' + ad).encode()),
        ('DLL_ad', (dll.upper() + '!' + ad).encode()),
        ('dll+ad', (dll + ad).encode()),
    ]
    return üret


def aileler(b):
    """Tüm (aile-adı, değer) üret — bayt-bazlı ve dword-bazlı."""
    sonuc = []
    # bayt-bazlı akümülatörler
    for n in range(1, 32):
        for init in (0, 1, 0xFFFFFFFF):
            for op_ad, op in (('x', lambda h, c: h ^ c),
                              ('a', lambda h, c: (h + c) & 0xFFFFFFFF),
                              ('s', lambda h, c: (h - c) & 0xFFFFFFFF)):
                h = init
                for c in b:
                    h = op(rol(h, n), c)
                sonuc.append((f'rol{n}{op_ad}{init:08x}', h))
                h = init
                for c in b:
                    h = op(ror(h, n), c)
                sonuc.append((f'ror{n}{op_ad}{init:08x}', h))
    # dword-bazlı (ismin 4'erli grupları, son grup sıfır-dolgulu)
    for n in range(32):
        h = 0
        for i in range(0, len(b), 4):
            d = int.from_bytes(b[i:i + 4].ljust(4, b'\0'), 'little')
            h = (rol(h, n) + d) & 0xFFFFFFFF
        sonuc.append((f'dw_rol{n}_add', h))
        h = 0
        for i in range(0, len(b), 4):
            d = int.from_bytes(b[i:i + 4].ljust(4, b'\0'), 'little')
            h = rol(h, n) ^ d
        sonuc.append((f'dw_rol{n}_xor', h))
    # çarpım ailesi
    for m in (31, 33, 37, 131, 1000003, 0x01000193):
        h = 0
        for c in b:
            h = ((h * m) + c) & 0xFFFFFFFF
        sonuc.append((f'mul{m:x}_add', h))
        h = 0
        for c in b:
            h = ((h * m) ^ c) & 0xFFFFFFFF
        sonuc.append((f'mul{m:x}_xor', h))
    return sonuc


# her (biçim × aile) için eşleşme sayısı
eslesme = Counter()
for api, hedef in CIFTLER:
    for bicim_ad, veri in isim_biçimleri(api):
        for aile_ad, h in aileler(veri):
            if h == hedef:
                eslesme[(bicim_ad, aile_ad)] += 1
print(f"\nhash bataryası: {sum(1 for _ in eslesme)} eşleşme")
if eslesme:
    for (b_ad, a_ad), c in eslesme.most_common(10):
        print(f"  biçim={b_ad} aile={a_ad}: {c}/{len(CIFTLER)}")
else:
    print("  hiçbir aile eşleşmedi — V basit tek-geçiş hash değil")

# ek yapı testi: V'lerin düşük baytlarında isim-uzunluğu korelasyonu
print("\nyapı testi: V[0:8 bit] vs isim uzunluğu")
for api, v in list(guvenilir.items())[:10]:
    ad = api.split('!')[-1]
    print(f"  {ad:<30} len={len(ad):>2} V={hex(v)} V%256={v % 256} "
          f"V%len={v % len(ad) if len(ad) else '-'}")
