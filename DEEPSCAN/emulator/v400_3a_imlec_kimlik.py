#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-3a: ŞABLON İMLEC KİMLİĞİ — v399b ring2'den (mevcut veri).
Soru: MOB file-corrupted bloğunu (0x10ba4c6b) okuyan talimatların EIP'si ne?
  ilk okuma #123.269.222 · 252 okuma. İmleç VA'yı nasıl bilir (tarama mı hesap mı)?
  ring2 [0x10ac24a4,0x10c01000) eip'li — blok penceresi içindeki kayıtların
  eip/adr/ins desenleri.
"""
import json
from collections import Counter

d = json.load(open('/home/z/my-project/work/v378/v399b_img2_okuma.json'))
print(f'ring2 kayıt: {len(d):,} · alanlar: insn, addr, boyut, deger, eip')

BLOK = 0x10ba4c6b
pencere = [r for r in d if BLOK - 4 <= int(r[1], 16) < BLOK + 260]
print(f'blok penceresi kayıt: {len(pencere)}')
print('ilk 12:')
for r in pencere[:12]:
    print(f'  #{r[0]:,} addr={r[1]} boy={r[2]} deger={r[3]} eip={r[4]}')
print('son 4:')
for r in pencere[-4:]:
    print(f'  #{r[0]:,} addr={r[1]} boy={r[2]} deger={r[3]} eip={r[4]}')

eipler = Counter(r[4] for r in pencere)
print('eip dağılımı:', eipler.most_common(8))

# ilk okuma ÖNCESI ring2'de ne vardı? (imlecin bloğa nasıl geldiği)
ilk_insn = pencere[0][0]
idx = next(i for i, r in enumerate(d) if r[0] == ilk_insn)
print(f'\nilk blok okuması #{ilk_insn:,} (ring2 indeks {idx})')
print('ÖNCESİ 15 ring2 kaydı (farklı bölge okumaları — VA hesabının okumaları olabilir):')
for r in d[max(0, idx - 15):idx]:
    print(f'  #{r[0]:,} addr={r[1]} boy={r[2]} deger={r[3]} eip={r[4]}')
print('SONRASI 8:')
for r in d[idx + 1:idx + 9]:
    print(f'  #{r[0]:,} addr={r[1]} boy={r[2]} deger={r[3]} eip={r[4]}')

# blok okuma aralığı: talimat/aralık (16 mı — süpürme ile aynı mı yoksa farklı mı)
araliklar = [pencere[i + 1][0] - pencere[i][0] for i in range(min(len(pencere) - 1, 60))]
print('\nilk okuma-aralıkları:', araliklar[:30])
