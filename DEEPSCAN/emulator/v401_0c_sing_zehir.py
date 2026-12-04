#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-0c: SING ZEHİR ANAHTARI + VERDICT CMP AVI (mevcut v396a/v398c verilerinden).
(a) v396a keylog: #140.9M-141.31M penceresinde EBX değer sınıflaması → verdict
    öncesi sabit-EBX (zehir k_sing) — MOB'taki desen: verdict anında EBX=k_zehir.
(b) v398c cmp_log: imm32'li cmp'ler → MOB deseni (sub C → rol1 → not → cmp SABİT)
    taraması: bir yazmaç değeri ~rol1((x)-C) biçimindeyse ve cmp imm32'si sabitse.
"""
import json
from collections import Counter

# (a) SING zehir: v396a keylog kuyruğu
kl = json.load(open('/home/z/my-project/work/v379/v396a_keylog.json'))
pencere = [r for r in kl if 140_900_000 <= r[0] <= 141_310_000]
print(f"(a) v396a keylog pencere kaydı: {len(pencere):,}")
# EBX değer frekansları (uzun süre sabit kalan = anahtar adayı)
sure = Counter()
onceki = None
for r in pencere:
    ebx = r[2]
    if ebx == onceki:
        continue
    onceki = ebx
    sure[ebx] += 1
print("en sık EBX değerleri (değişim sayısı):")
for v, c in sure.most_common(12):
    print(f"  0x{v:08x}: {c}")
# son 30 değişim
print("\nson 25 EBX değişimi:")
for r in pencere[-25:]:
    print(f"  #{r[0]:,} yazıcı=0x{r[1]:08x} EBX=0x{r[2]:08x} ESI=0x{r[3]:08x}")

# verdict penceresi (#141.29-141.31M) EBX sabiti
v_penc = [r for r in pencere if 141_290_000 <= r[0] <= 141_308_000]
print(f"\nverdict penceresi kayıt: {len(v_penc)}")
for r in v_penc[-12:]:
    print(f"  #{r[0]:,} EBX=0x{r[2]:08x} yazıcı=0x{r[1]:08x}")
