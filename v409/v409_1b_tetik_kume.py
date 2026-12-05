#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1b: Tetik adreslerinin bölge-kümelemesi — akış haritası.
MOB v409k1 + SING v409s1: hangi bölgeler, hangi insn aralığında, hangi
desenle (bayt/dword dönüşümlü = SVM akışı imzası) okundu?"""
import json
from collections import defaultdict

def kumele(tet, esik=64):
    """art arda okunan adresleri bölgelere kümele (sıçrama > esik → yeni bölge)"""
    bolge = []
    for t in tet:
        a = int(t[1], 16)
        if bolge and abs(a - bolge[-1]['son']) <= esik:
            b = bolge[-1]
            b['son'] = max(b['son'], a)
            b['ilk'] = min(b['ilk'], a)
            b['n'] += 1
            b['insn_son'] = t[0]
            b['boyut'].append(t[2])
        else:
            bolge.append(dict(ilk=a, son=a, n=1, insn_ilk=t[0], insn_son=t[0],
                              boyut=[t[2]]))
    return bolge

def analiz(tag, diz):
    tet = json.load(open(f'{diz}/{tag}_izp_tetik.json'))
    print(f'=== {tag}: {len(tet)} tetik ===')
    bol = kumele(tet)
    # sadece >=5 okumalı bölgeler
    onemli = [b for b in bol if b['n'] >= 5]
    print(f'bölge (≥5 okuma): {len(onemli)}')
    for b in onemli[:40]:
        # desen: 1/4 dönüşüm oranı
        dort = sum(1 for s in b['boyut'] if s == 4)
        bir = sum(1 for s in b['boyut'] if s == 1)
        desen = 'SVM-akışı(1↔4)' if bir >= 3 and dort >= 3 and abs(bir-dort) <= 3 \
            else ('dword-akışı' if bir == 0 else 'karışık')
        print(f"  0x{b['ilk']:08x}-0x{b['son']:08x} ({b['son']-b['ilk']+1:>5} B) "
              f"×{b['n']:>5} okuma · insn #{b['insn_ilk']:,}-#{b['insn_son']:,} · "
              f"1B:{bir} 4B:{dort} · {desen}")
    return tet, bol

print('################ MOB ################')
tetm, bolm = analiz('v409k1', '/home/z/my-project/work/v390')
print()
print('################ SING ################')
tets, bols = analiz('v409s1', '/home/z/my-project/work/v391')
