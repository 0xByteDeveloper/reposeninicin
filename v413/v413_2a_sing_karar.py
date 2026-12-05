#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-2a: SING KARAR PENCERESİ — süpürme sonu → NtRaiseHardError kapısı.
Veri: v412s3 (165M bütçe, doğal akış) — olay_ring.txt (son 120k talimat disasm,
  #141.19M-#141.31M) + olay_okuma (yığın okuma değerleri) + son_yazma.
Soru: son bölge CRC'si (#141.1M civarı) ile kapı (#141,307,785) arasındaki
  ~200k talimatta HANGİ karşılaştırma 'bozuk' hükmünü veriyor?
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'

# 1) API zaman çizelgesi (s3)
api = json.load(open(f'{W}/v412s3_api_insn.json'))
print('v412s3 API çağrıları:')
for r in api:
    print(f'  #{r[0]:,} {r[1]}')

# 2) son CRC yazımı (bölge-197) — olay_yazma ring'inden [0x2f78ec] arayanlar
# olay_okuma: [insn, addr, value, eip]
oku = json.load(open(f'{W}/v412s3_olay_okuma.json'))
print(f'\nolay_okuma: {len(oku):,} kayıt #{oku[0][0]:,}-#{oku[-1][0]:,}')

# 3) ring disasm: karar penceresindeki koşullu dallar + karşılaştırmalar
satirlar = []
with open(f'{W}/v412s3_olay_ring.txt') as f:
    for line in f:
        if not line.startswith('#') or ' OLAY' in line or ' regs' in line:
            continue
        p = line.split(None, 2)
        if len(p) < 3:
            continue
        try:
            eip = int(p[1].rstrip(':'), 16)
        except ValueError:
            continue
        satirlar.append((int(p[0][1:].replace(',', '')), eip, p[2].strip()))
print(f'ring: {len(satirlar)} talimat #{satirlar[0][0]:,}-#{satirlar[-1][0]:,}')

kosullu = [s for s in satirlar if s[2].split()[0] in
           ('je', 'jne', 'jz', 'jnz', 'ja', 'jb', 'jae', 'jbe', 'jg', 'jl', 'jge', 'jle', 'js', 'jns')]
cmps = [s for s in satirlar if s[2].split()[0] in ('cmp', 'test')]
print(f'\nkoşullu dal: {len(kosullu)} · cmp/test: {len(cmps)}')
print('\n--- koşullu dallar (tümü, ilk 25) ---')
for s in kosullu[:25]:
    print(f'  #{s[0]:,} 0x{s[1]:08x}: {s[2]}')
print('\n--- cmp/test (ilk 25) ---')
for s in cmps[:25]:
    print(f'  #{s[0]:,} 0x{s[1]:08x}: {s[2]}')
