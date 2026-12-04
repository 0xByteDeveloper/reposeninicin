#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-2b: SEGMENT-MAĞAZASI → ANAHTAR KARIŞMASI → VERDICT (Görev 2 devam).
A) yaz-pencerede 0x106141e9 (mov [ebp],ecx) TÜM kayıtları — segment-sonu CRC
   değerleri ve hücre adresleri (0x2f7b58 ailesi)
B) keylog EBX değişimleriyle zaman-korelasyonu — segment mağazası anında
   anahtar değişiyor mu? (Y77 'kaynağın kaynağı' kapanışı)
C) EIPS verdict zinciri değerleri: 0x1060b378 (esi → w slotu), 0x10bee879,
   0x1077055a (cmp öncesi ecx) — çalışma-zamanı verdict tablosu
D) EIPS imleç-yörüngesi: son 7.5K baytın kesin sırası (simülasyon sırası için)
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'

eips = json.load(open(f'{WORK}/v378/v400b_eips_log.json'))
yp = json.load(open(f'{WORK}/v378/v400b_yaz_pencere.json'))
kl = json.load(open(f'{WORK}/v378/v400b_keylog.json'))

# A) 0x106141e9 mağazaları
magaza = [r for r in yp if r[4] == '0x106141e9']
print(f'A) 0x106141e9 (mov [ebp],ecx) mağaza sayısı: {len(magaza)}')
for r in magaza:
    print(f'  #{r[0]:,} hücre={r[1]} değer={r[3]}')

# B) mağaza anları ± yakın EBX değişimleri
print(f'\nB) mağaza anlarında EBX (±80 talimat):')
kl_insn = [r[0] for r in kl]
import bisect
for r in magaza:
    n = r[0]
    i = bisect.bisect_left(kl_insn, n - 80)
    yakin = [x for x in kl[i:] if x[0] <= n + 80]
    print(f'  mağaza #{n:,} değer={r[3]}:')
    for x in yakin[:6]:
        print(f'    EBX-değişimi #{x[0]:,} (Δ{x[0]-n:+d}) eip=0x{x[1]:08x} ebx=0x{x[2]:08x}')

# C) verdict zinciri EIPS kayıtları
print(f'\nC) verdict zinciri EIPS kayıtları:')
for site, ad in ((0x1060b378, 'mov ecx,[esi] (w-yükle)'),
                 (0x10bee879, 'sub ecx,0x4b994f98'),
                 (0x1077055a, 'not ecx (cmp öncesi)'),
                 (0x106abd42, 'zehir-yazıcı')):
    kay = [r for r in eips if r[1] == site]
    print(f'  0x{site:08x} {ad}: {len(kay)} kayıt')
    for r in kay[:8]:
        print(f'    #{r[0]:,} eax=0x{r[2]:08x} ebx=0x{r[3]:08x} ecx=0x{r[4]:08x} '
              f'edx=0x{r[5]:08x} esi=0x{r[6]:08x} edi=0x{r[7]:08x}')

# D) imleç yörüngesi (0x105813c2 kayıtları — eax=imleç)
c2s = [r for r in eips if r[1] == 0x105813c2]
print(f'\nD) imleç yörüngesi: {len(c2s):,} adım · ilk 6 + son 6')
for r in c2s[:6] + c2s[-6:]:
    print(f'  #{r[0]:,} eax=0x{r[2]:08x}')
# yörünge kesintileri (segment sıçramaları)
atlama = [(c2s[i - 1], c2s[i]) for i in range(1, len(c2s))
          if abs(c2s[i][2] - c2s[i - 1][2]) > 1]
print(f'  kesinti/sıçrama sayısı: {len(atlama)}')
for a, b in atlama[:10]:
    print(f'    0x{a[2]:08x} → 0x{b[2]:08x} (#{a[0]:,} → #{b[0]:,})')
json.dump([[r[0], r[2], r[4]] for r in c2s],
          open(f'{WORK}/v380/v400_imlec_yorunge.json', 'w'))
print('  yörünge → v400_imlec_yorunge.json')
