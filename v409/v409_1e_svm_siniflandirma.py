#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1e: GERÇEK SVM AKIŞ SINIFLANDIRMASI.
Ayrım kriterleri:
  (a) SVM çifti: 1-bayt okuma @a hemen ardından 4-bayt okuma @a+1 (bitişik)
      — polimorfik okuyucu EIP'ler;
  (b) CRC süpürmesi: okuyucu EIP = 0x10721d6d (MOB) — bayt-bayt ardışık
      veri + ayrı tablo bölgesi (4-bayt);
  (c) diğer (tablo/başlık okumaları).
Çıktı: saf SVM akış listesi (bölge, çift sayısı, insn aralığı, okuyucu EIP seti).
"""
import json
from collections import defaultdict

def R(x):
    return int(x, 16) if isinstance(x, str) else x

def siniflandir(diz, tag, lo, hi, crc_eip):
    op = json.load(open(f'{diz}/{tag}_oku_pencere.json'))
    faz = [x for x in op if lo <= x[0] <= hi]
    crc_oku = [x for x in faz if x[4] == crc_eip]
    svm_oku = [x for x in faz if x[4] != crc_eip]
    print(f'=== {tag} [{lo:,},{hi:,}]: {len(faz)} okuma ===')
    print(f'  CRC-motoru ({crc_eip}) okuması: {len(crc_oku)}')
    # CRC veri bölgeleri (CRC motorunun okuduğu adresler)
    crc_ad = defaultdict(int)
    for x in crc_oku:
        crc_ad[R(x[1])] += 1
    # SVM çiftleri: svm_oku içinde (1B@a, 4B@a+1) bitişik
    ciftler = []
    i = 0
    okuma_sira = svm_oku
    while i < len(okuma_sira) - 1:
        a, b = okuma_sira[i], okuma_sira[i+1]
        if a[2] == 1 and b[2] == 4 and R(b[1]) == R(a[1]) + 1:
            ciftler.append((a, b))
            i += 2
        else:
            i += 1
    print(f'  SVM (bayt,dword) bitişik çifti: {len(ciftler)}')
    # çiftleri bölgelere kümele (bitişik çift zinciri)
    akislar = []
    for a, b in ciftler:
        ad = R(a[1])
        if akislar and 0 <= ad - akislar[-1]['son'] <= 64:
            u = akislar[-1]
            u['son'] = ad + 4
            u['n'] += 1
            u['insn_son'] = b[0]
            u['eip'].add(a[4])
        else:
            akislar.append(dict(bas=ad, son=ad + 4, n=1,
                                insn_ilk=a[0], insn_son=b[0], eip={a[4]}))
    print(f"  {'akış':<26} {'çift':>4} {'bayt':>5} {'insn ilk-son':>26} okuyucu EIP")
    for u in akislar:
        print(f"  0x{u['bas']:08x}-0x{u['son']:08x} {u['n']:>4} "
              f"{u['son']-u['bas']+1:>5} #{u['insn_ilk']:>9,}-#{u['insn_son']:>9,} "
              f"{len(u['eip'])} farklı EIP")
    return akislar, crc_ad

print('################ MOB ################')
mob_akis, mob_crc = siniflandir('/home/z/my-project/work/v390', 'v409k1',
                                 400000, 840000, '0x10721d6d')
print()
print('################ SING ################')
sing_akis, sing_crc = siniflandir('/home/z/my-project/work/v391', 'v409s1',
                                   150000, 551238, '0x106ff6a6')
