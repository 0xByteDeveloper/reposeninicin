#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1b: SVM akışının SEMANTİK KANITI — üç bağımsız test.

TEST 1 (ESİ-İLERLEME): decoded_dword == ESI_{sonraki kayıt} − ESI_{bu kayıt}
        (işaretli 32-bit göreli geçiş — V377 VIP decoder aynası)
TEST 2 (ANAHTAR-EVRİMİ): k_{sonraki} == k_bu ^ decoded (bayt: yalnız BL; dword: tam)
TEST 3 (BAYT-ANLAMİ): decoded_bayt ∈ [0,61] — dağılım + EBP ilerlemesiyle bağ
"""
import json

sonuclar = json.load(open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json'))
okpreg = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere_reg.json'))
regmap = {int(r[0]): r for r in okpreg}

# ESI/EBP değerlerini ekle
for s in sonuclar:
    r = regmap[s['insn']]
    s['esi'] = int(r[6], 16)
    s['ebp'] = int(r[8], 16)

print("=== TEST 1: ESI-İLERLEME (decoded_dword == ESI' − ESI) ===")
def isaretli(x):
    return x - 0x100000000 if x >= 0x80000000 else x

esi_tam = 0
esi_top = 0
kayit_eksi_1 = None
for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if s['bits'] == 32:
        beklenen = isaretli(s['decoded'])
        gercek = nxt['esi'] - s['esi']
        esi_top += 1
        if beklenen == gercek:
            esi_tam += 1
        elif esi_top - esi_tam <= 12:
            print(f"  #{s['insn']:,} @{s['addr']} dec=0x{s['decoded']:08x} "
                  f"({isaretli(s['decoded']):+,}) ama ESI Δ={gercek:+,}")
print(f"ESI-ilerleme: {esi_tam}/{esi_top} = %{100*esi_tam/max(esi_top,1):.1f}")

print("\n=== TEST 2: ANAHTAR-EVRİMİ (k' = k ^ decoded) ===")
k_tam, k_top = 0, 0
hatalar = []
for i, s in enumerate(sonuclar[:-1]):
    nxt = sonuclar[i + 1]
    if not s.get('dec_reg'):
        continue
    if s['dec_reg'].replace(' ', '') == 'bl,al':
        beklenen = s['ebx'] ^ (s['decoded'] & 0xFF)
    else:
        beklenen = s['ebx'] ^ s['decoded']
    k_top += 1
    if beklenen == nxt['ebx']:
        k_tam += 1
    elif len(hatalar) < 10:
        hatalar.append((s, nxt, beklenen))
print(f"anahtar-evrimi: {k_tam}/{k_top} = %{100*k_tam/max(k_top,1):.1f}")
for s, nxt, bek in hatalar:
    print(f"  #{s['insn']:,} ({s['eip']}, {s['bits']}b, dec=0x{s['decoded']:x}) "
          f"beklenen k'=0x{bek:08x}, gerçek 0x{nxt['ebx']:08x}, Δ=0x{bek^nxt['ebx']:08x}")

print("\n=== TEST 3: BAYT SEMANTİĞİ ===")
baytlar = [s for s in sonuclar if s['bits'] == 8]
from collections import Counter
dag = Counter(s['decoded'] for s in baytlar)
print(f"bayt decoded: {len(baytlar)} kayıt, {len(dag)} tekil değer, aralık "
      f"{min(dag)}-{max(dag)}")
print("değer dağılımı (sık → seyrek):", dag.most_common(20))
dordun_kati = sum(1 for v in baytlar if v['decoded'] % 4 == 0)
print(f"4'ün katı: {dordun_kati}/{len(baytlar)} = %{100*dordun_kati/len(baytlar):.0f}")

# EBP ilerleme kontrolü
print("\n=== EBP İLERLEMESİ (kayıt çerçevesi) ===")
ebp_deltalar = Counter()
for i, s in enumerate(sonuclar[:-1]):
    ebp_deltalar[sonuclar[i+1]['ebp'] - s['ebp']] += 1
print("EBP delta dağılımı:", ebp_deltalar.most_common(10))

# (dword,bayt) çiftlerinin ESI zinciri: akışın kendini izlemesi
print("\n=== İLK 24 KAYDIN ESI ZİNCİRİ ===")
for s in sonuclar[:24]:
    print(f"  #{s['insn']:,} [{s['bits']:2d}b] @{s['addr']} ESI=0x{s['esi']:08x} "
          f"EBP=0x{s['ebp']:08x} dec=0x{s['decoded']:x}")

json.dump(sonuclar, open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json', 'w'), indent=1)
