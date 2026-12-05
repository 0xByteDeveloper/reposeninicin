#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1c: TAM AKIŞ HARİTASI — oku_pencere'den (adres-pencereli tüm okuma logu)
SVM-fazı akış bölgelerinin zaman çizelgesi. MOB: insn 400k-840k (CRC öncesi);
SING: iz kapsamasına göre. Amaç: SVM fazının kaç akış-bölgesi var, hangi
sırada, akış mı (artan ofset) yoksa geri-yürüyüş mü."""
import json
from collections import defaultdict

def R(x):
    return int(x, 16) if isinstance(x, str) else x

def harita(diz, tag, lo, hi, esik=48):
    op = json.load(open(f'{diz}/{tag}_oku_pencere.json'))
    print(f'=== {tag}: {len(op)} okuma kaydı ===')
    faz = [x for x in op if lo <= x[0] <= hi]
    print(f'faz penceresi [{lo:,},{hi:,}]: {len(faz)} okuma')
    # adres-kümeleme (tetik sırasına göre)
    bolge = []
    for x in faz:
        a = R(x[1])
        if bolge and abs(a - bolge[-1]['son']) <= esik:
            b = bolge[-1]
            b['son'] = max(b['son'], a); b['ilk'] = min(b['ilk'], a)
            b['n'] += 1; b['insn_son'] = x[0]
            b['size'].append(x[2])
        else:
            bolge.append(dict(ilk=a, son=a, n=1, insn_ilk=x[0],
                              insn_son=x[0], size=[x[2]]))
    # SVM-akışı adayları: 1B+4B karışık, ≥8 okuma
    print(f"{'bölge':<26} {'okuma':>6} {'insn aralığı':>26}  1B  4B  desen")
    svm_bolge = []
    for b in bolge:
        if b['n'] < 8:
            continue
        bir = sum(1 for s in b['size'] if s == 1)
        dort = sum(1 for s in b['size'] if s == 4)
        if bir >= 4 and dort >= 6:
            svm_bolge.append(b)
            print(f"0x{b['ilk']:08x}-0x{b['son']:08x} {b['n']:>6} "
                  f"#{b['insn_ilk']:>9,}-#{b['insn_son']:>9,}  {bir:>3} {dort:>3}  akış")
    print(f'\nSVM-akışı bölge sayısı: {len(svm_bolge)}')
    # toplam akış baytı
    top = sum(b['son'] - b['ilk'] + 1 for b in svm_bolge)
    print(f'toplam akış kapsamı: {top:,} bayt')
    return svm_bolge

print('############ MOB (400k-840k — CRC öncesi) ############')
mob = harita('/home/z/my-project/work/v390', 'v409k1', 400000, 840000)
print()
print('############ SING (150k-551k — iz kapsaması) ############')
sing = harita('/home/z/my-project/work/v391', 'v409s1', 150000, 551238)
