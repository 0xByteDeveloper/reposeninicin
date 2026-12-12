#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · İş-1a — yapı dökümü + tohum-A (Name: %s) kısmi çözümü.
Tohum-A (kanıt: 'Name: %s' .rdata'da mevcut; ?e??a?a: = SetData/GetData deseni e=01 gerektirir):
  F: N=14  a=06  m=2b  e=01  ':'=22  ' '=26  '%'=35  's'=11
Görev: 6 kritik sayfayı ham + kısmi-çözümlü dök; frekans ve 4-gram tabloları ver."""
import json, re
from collections import Counter

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))

F = {0x14: 'N', 0x06: 'a', 0x2b: 'm', 0x01: 'e', 0x22: ':', 0x26: ' ', 0x35: '%', 0x11: 's'}
def coz_kismi(b):
    return ''.join(F.get(x, '·') for x in b)

print("=== TOHUM-A: N=14 a=06 m=2b e=01 :=22 ' '=26 %=35 s=11 ===\n")
for va in (0x10181664, 0x101817b8, 0x1017ef64, 0x1017f3e4, 0x1018283c, 0x1017fe38):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    pool = bytes.fromhex(s['pool'])
    offs = s['offs']
    # kullanıcı string konumları
    usrs = {}
    for k in kull:
        rel = k['va'] - s['pool_va']
        if 0 <= rel < len(pool): usrs[rel] = k['uzunluk']
    print(f"--- sayfa {hex(va)} xx={s['xx']:02x} havuz={len(pool)}B offs={offs} ---")
    for i in range(0, len(pool), 32):
        satir = pool[i:i+32]
        isaret = []
        for j, bayt in enumerate(satir):
            p = i + j
            et = ''
            if p in offs: et += '<O'
            if p in usrs: et += f'<U{usrs[p]}'
            isaret.append(f"{bayt:02x}{et}")
        print(f"  +{i:3d} H: {' '.join(isaret)}")
        print(f"       Ç: {coz_kismi(satir)}")
    print()

# frekanslar
tum = Counter()
for s in sf['sayfalar']:
    tum.update(bytes.fromhex(s['pool']))
print("=== havuz bayt frekansı (ilk 40) ===")
for b, n in tum.most_common(40):
    ek = F.get(b, '')
    print(f"  {b:02x}: {n:5d}  {'→ '+ek if ek else ''}")

# 4-gram'ler
dort = Counter()
for s in sf['sayfalar']:
    p = bytes.fromhex(s['pool'])
    for i in range(len(p)-3):
        dort[p[i:i+4]] += 1
print("\n=== en sık 25 dört-gram (tohum-A kısmi çözümüyle) ===")
for g, n in dort.most_common(25):
    print(f"  {g.hex(' ')} ×{n:4d}  → {coz_kismi(g)!r}")

# .rdata LM korpusu
rdata = data[0xa02c00:0xa02c00+0xab200]
kod = lambda w: (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('?' in w and ' ' in w and len(w) > 20)
lm = [w for w in (m.decode() for m in re.findall(rb'[!-~]{3,}', rdata)) if not kod(w)]
lm_korp = ' '.join(lm)
print(f"\n=== LM korpusu: {len(lm)} dizge, {len(lm_korp)} karakter ===")
harf = Counter(lm_korp)
print("en sık 30 karakter:", [(c, n) for c, n in harf.most_common(30)])
json.dump({'lm': lm}, open('/home/z/my-project/scripts/v486_lm.json', 'w'))
print("kaydedildi: v486_lm.json")
