#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 10 — bağlam dökümü: belirsiz kalıpların ±40 bayt çevresi (mevcut F ile)."""
import json
from collections import Counter

sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
pva = [s['pool_va'] for s in sf['sayfalar']]

F = {0x01:'e', 0x06:'a', 0x2b:'m', 0x14:'N', 0x22:':', 0x26:' ', 0x35:'%',
     0x11:'s', 0x33:'D', 0x32:'r', 0x16:'i', 0x1d:'v', 0x3e:'g', 0x3b:'n', 0x17:'c',
     0x13:'3', 0x0d:'.', 0x10:'1'}
def coz(hav):
    return ''.join(F.get(b, '·') for b in hav)

def baglam(kalip, ad, en_uzun=6):
    k = bytes.fromhex(kalip.replace(' ', ''))
    print(f"\n=== {ad} ({kalip}) ===")
    for hi, hav in enumerate(havuzlar):
        start = 0
        n = 0
        while True:
            i = hav.find(k, start)
            if i < 0:
                break
            bas = max(0, i-40); son = min(len(hav), i+len(k)+40)
            print(f"  {hex(pva[hi]+i)} (havuz+{i}):")
            print(f"    ÖNCESİ : {coz(hav[bas:i])!r}")
            print(f"    KENDİSİ: {coz(hav[i:i+len(k)])!r}  [{hav[i:i+len(k)].hex(' ')}]")
            print(f"    SONRASI: {coz(hav[i+len(k):son])!r}")
            start = i + 1
            n += 1
            if n >= en_uzun:
                break

baglam('32 16 15 11', 'ri?s (×9)')
baglam('15 11 14 06 2b 01', '?sName (×16)', 4)
baglam('33 32 16 15 14 06 2b 01', 'Dri?Name', 3)
baglam('34 2f 01 26 22 0f 01 06 15 11', '??e :?ea?s', 3)
baglam('3d 01 34 36', '?e??', 8)
baglam('36 3b 01 32', '??e? (×58)', 5)
baglam('34 36 33 32 17', '??Drc', 4)
