#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-6b: 4M İZDEN TAM BÖLGE TABLOSU — commit döngüsü ayrıştırması.
Yapı (v420t2 yazım günlüğü + V418-4a deseni):
  · 0x2f7b5a ← 2B boyut (çeşitli EIP) — bölge döngüsü başı
  · 0x2f7b58 ← crc (EIP 0x106141e9) — commit'ten ~111-138 önce
  · 0x2f7b5a ← 0xffbc (EIP 0x105df782) — COMMIT
  · bas: ECX üretimi (~3.5k crc'den sonra) + olası kayıt yazımı
Çıktı: tüm bölgeler (insn_aralığı, boyut, crc, bas) 0-4M.
"""
import json
import sys
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

yz = json.load(open(f'{W}/v420t2_olay_yazma.json'))
commit = [e for e in yz if e[1] == '0x2f7b5a' and e[3] == '0xffbc']
commit.sort(key=lambda e: int(e[0]))
print(f'commit: {len(commit)}')

# her commit için: önceki 2B boyut yazımı + 0x2f7b58 crc yazımı
boyut_yaz = [e for e in yz if e[1] == '0x2f7b5a' and int(e[2]) == 2
             and e[3] != '0xffbc']
boyut_yaz.sort(key=lambda e: int(e[0]))
crc_yaz = [e for e in yz if e[1] == '0x2f7b58' and e[4] == '0x106141e9']
crc_yaz.sort(key=lambda e: int(e[0]))
print(f'boyut yazımı: {len(boyut_yaz)} · crc yazımı (0x106141e9): {len(crc_yaz)}')

# bas: kayıt bölgesindeki imaj-içi değer yazımları (commit'ten önceki
# pencerede 0x2f7b40-0x2f7b57'ye yazılan 0x10xxxxxx dört-bayt değerler)
bas_aday = [e for e in yz
            if 0x2f7b40 <= int(e[1], 16) <= 0x2f7b57
            and int(e[2]) == 4 and e[3].startswith('0x10')
            and len(e[3]) == 10]
bas_aday.sort(key=lambda e: int(e[0]))
print(f'bas aday yazımı (kayıt alanı, 4B, 0x10xxxxxx): {len(bas_aday)}')

tablo = []
for c in commit:
    ci = int(c[0])
    # boyut: commit'ten önceki SON 2B yazım (aynı döngüde — önceki
    # committen sonra olmalı)
    onceki_commit = 0
    b = None
    for e in boyut_yaz:
        if int(e[0]) < ci:
            b = e
        else:
            break
    r = None
    for e in crc_yaz:
        if int(e[0]) < ci:
            r = e
        else:
            break
    # bas: commit'ten önceki son imaj-içi kayıt yazımı
    a = None
    for e in bas_aday:
        if int(e[0]) < ci:
            a = e
        else:
            break
    tablo.append({
        'commit_insn': ci,
        'boyut': b[3] if b else None,
        'boyut_insn': int(b[0]) if b else None,
        'crc': r[3] if r else None,
        'crc_insn': int(r[0]) if r else None,
        'bas_aday': a[3] if a else None,
        'bas_aday_insn': int(a[0]) if a else None,
        'bas_aday_adres': a[1] if a else None,
    })

print(f'\n{"#":>3} {"commit":>10} {"boyut":>8} {"crc":>12} {"bas-aday":>12} '
      f'{"bas-adres":>10}')
for i, r in enumerate(tablo):
    print(f'{i+1:3d} {r["commit_insn"]:10,} {r["boyut"] or "-":>8} '
          f'{r["crc"] or "-":>12} {r["bas_aday"] or "-":>12} '
          f'{r["bas_aday_adres"] or "-":>10}')

json.dump(tablo, open(f'{W}/v420_6b_bolge_tablo.json', 'w'), indent=1)
print(f'→ v420_6b_bolge_tablo.json · {time.time()-t0:.0f} sn')
