#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 AŞAMA-2h: İKİ VARYANTIN TAM ÖLÇEK DOĞRULAMASI.
A1 (ana, %81): final = 0x4fea55aa − fetched
X2 (istisna, %19): final = ((ror17(−fetched) − 1) ^ 0x271E77E2)
Ters çözümle fetched çıkar → iz-ECX-kümesinde görünmeli.
Ek kanıt: fetched = mem[EBP−4] — dword fetch adresi doğrulanabilir.
Çıktı: v429_3g_varyant_final.json
"""
import gzip
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
K = 0x4fea55aa
XOR_SABIT = 0x271E77E2
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

def rol(v, n): n &= 31; return ((v << n) | (v >> (32 - n))) & M32

def x2_ters(final):
    t3 = final ^ XOR_SABIT
    t2 = (t3 + 1) & M32
    t1 = rol(t2, 17)            # ror17'nin tersi = rol17
    return (-t1) & M32          # neg'in tersi

print('iz yükleniyor...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
atesler = [i for i in range(len(satirlar) - 1) if satirlar[i][1] in ADD_SITELERI]
print(f'{len(satirlar):,} satır · {len(atesler)} ateşleme')

dagilim = Counter()
site_dagilimi = {}
for i_add in atesler:
    n, eip, r = satirlar[i_add]
    ecx_final = r[2]
    i_f = None
    for j in range(i_add - 1, max(0, i_add - 90), -1):
        if satirlar[j+1][2][7] - satirlar[j][2][7] == 4:
            i_f = j
            break
    if i_f is None:
        dagilim['fetch_yok'] += 1
        continue
    ecx_kumesi = {satirlar[j][2][2] for j in range(i_f, i_add + 1)}
    aday_f_A1 = (K - ecx_final) & M32
    aday_f_X2 = x2_ters(ecx_final)
    if aday_f_A1 in ecx_kumesi:
        dagilim['A1_ana'] += 1
        site_dagilimi.setdefault(hex(eip), Counter())['A1'] += 1
    elif aday_f_X2 in ecx_kumesi:
        dagilim['X2_istisna'] += 1
        site_dagilimi.setdefault(hex(eip), Counter())['X2'] += 1
    else:
        dagilim['cozumlenemedi'] += 1
        site_dagilimi.setdefault(hex(eip), Counter())['?'] += 1

toplam = sum(v for k, v in dagilim.items() if k != 'fetch_yok')
print(f'\nSONUÇ: {toplam}/{len(atesler)} çözüldü')
for k, v in dagilim.most_common():
    print(f'  {k}: {v} ({100*v/max(1,toplam):.1f}%)')
print('\nsite × varyant:')
for site, c in sorted(site_dagilimi.items()):
    print(f'  {site}: {dict(c)}')

json.dump({'dagilim': dict(dagilim),
           'site_varyant': {s: dict(c) for s, c in site_dagilimi.items()},
           'formuller': {
               'A1_ana': 'final = 0x4fea55aa − fetched (not,add K,neg,dec,neg)',
               'X2_istisna': 'final = (ror17(−fetched) − 1) ^ 0x271E77E2 '
                             '(neg,ror17,dec,xor sabit)'}},
          open(f'{W}/v429_3g_varyant_final.json', 'w'), indent=1)
print('→ v429_3g_varyant_final.json')
