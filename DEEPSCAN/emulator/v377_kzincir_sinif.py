#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2d: 163.730 EBX güncellemesinin TAM kaynak sınıflaması.

Sınıflar:
  A) küçük sabit (≤0x400, 4-katı ağırlıklı) → VM bytecode operandı (tasarım)
  B) orta (0x400..0x10000)
  C) büyük rastgele (>0x10000) → hash-türeli / slot-okuma adayları ← ZEHİR ADAYI
Ek: yazar EIP × sınıf kesişimi, büyük deltaların zamansal dağılımı,
    yığın okuma değeriyle birebir eşleşen deltalar (karışma kanıtı).
"""
import json
from collections import Counter, defaultdict
import bisect

V = '/home/z/my-project/work/v375'
M = 0xFFFFFFFF

kl = json.load(open(f'{V}/mkey12_keylog.json'))
okuma = json.load(open(f'{V}/mkey12_olay_okuma.json'))

N = len(kl)
recs = []
for i in range(1, N):
    a, b = kl[i-1][2], kl[i][2]
    recs.append(dict(i=i, insn=kl[i][0], eip=kl[i][1], ebx=b, X=(a ^ b) & M,
                     A=(b - a) & M, esi=kl[i][3], ebp=kl[i][4]))

def sinif(X):
    if X <= 0x400:
        return 'A_kucuk'
    if X <= 0x10000:
        return 'B_orta'
    return 'C_buyuk'

c = Counter(sinif(r['X']) for r in recs)
print("=== SINIF DAĞILIMI (XOR delta) ===")
for k, v in c.most_common():
    print(f"  {k}: {v} ({100*v/len(recs):.1f}%)")

# A sınıfı değer kümesi (bytecode operand tekrarları)
a_vals = Counter(r['X'] for r in recs if r['X'] <= 0x400)
print(f"\nA-sınıfı benzersiz değer: {len(a_vals)}, en sık 15: {a_vals.most_common(15)}")

# C sınıfı büyük deltaların zamansal dağılımı
buyuk = [r for r in recs if r['X'] > 0x10000]
print(f"\n=== C-BÜYÜK DELTALAR: {len(buyuk)} ===")
print(f"aralık: #{buyuk[0]['insn']:,} .. #{buyuk[-1]['insn']:,}")
# 500k-lık kovalara dağılım
kovalar = Counter((r['insn'] - 123_200_000) // 100_000 for r in buyuk)
print("100k'lık kova dağılımı (pencere başından):")
for k in sorted(kovalar):
    print(f"  +{k*100_000//1000}k: {kovalar[k]}")

# C sınıfı yazar EIP'ler
cyaz = Counter(r['eip'] for r in buyuk)
print(f"\nC-sınıfı benzersiz yazar EIP: {len(cyaz)} (toplam {sum(cyaz.values())})")

# === YIĞIN OKUMA EŞLEŞMESİ: X_i == okunan değer? (karışma noktası kanıtı) ===
print("\n=== YIĞIN OKUMA ↔ DELTA EŞLEŞMESİ ===")
okuma_ins = [int(r[0]) for r in okuma]
okuma_val = {}
for r in okuma:
    okuma_val.setdefault(int(r[0]), []).append((int(r[1], 16), int(r[2], 16), int(r[3], 16)))

# hızlı küme: son 20 okuma değerini tut
eslesen = []
ok_idx_by_ins = {int(r[0]): j for j, r in enumerate(okuma)}
j = 0
for r in recs:
    # r.insn'e kadar olan okumaları tara (ilerleyen j)
    while j < len(okuma) and okuma_ins[j] <= r['insn']:
        j += 1
    # son 8 okuma içinde X veya A eşleşmesi ara
    for k2 in range(max(0, j-8), j):
        v = int(okuma[k2][2], 16)
        if v == r['X'] and v > 0x10000:
            eslesen.append((r, 'XOR', okuma[k2]))
            break
        if v == r['A'] and v > 0x10000:
            eslesen.append((r, 'ADD', okuma[k2]))
            break

print(f"delta == yakın-yığın-okuma-değeri: {len(eslesen)}")
for r, tip, o in eslesen[:25]:
    print(f"  #{r['insn']:,} 0x{r['eip']:08x} {tip} X=0x{r['X']:08x} ← okuma "
          f"#{int(o[0]):,} [0x{int(o[1],16):08x}]@0x{int(o[3],16):08x}")

# eşleşmelerin yazar-EIP dağılımı
if eslesen:
    cy = Counter(e[0]['eip'] for e in eslesen)
    print(f"\nbenzersiz yazar: {len(cy)}; en sık: {[(hex(a), b) for a, b in cy.most_common(8)]}")

json.dump([{'insn': r['insn'], 'eip': r['eip'], 'X': r['X'], 'A': r['A']}
           for r in buyuk], open('/home/z/my-project/work/v376/v377_buyuk_deltalar.json', 'w'))
print(f"\nbüyük deltalar → work/v376/v377_buyuk_deltalar.json")
