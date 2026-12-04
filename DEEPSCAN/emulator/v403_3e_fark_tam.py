#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-3e: v403a-v403b REGRING TAM FARK ANALİZİ.
İlk fark: #127,916,482'de word-okuma (yol karakteri 'v'/'w' EAX'e).
Soru: fark ne kadar yayılıyor? Anahtar/verdict/olay etkisi yok (keylog birebir)
— kozmetik mi? Kaç talimat fark ediyor, hangi yazmaçlar?"""
import json

WORK = '/home/z/my-project/work/v378'
r1 = json.load(open(f'{WORK}/v403a_regring.json'))
r2 = json.load(open(f'{WORK}/v403b_regring.json'))
print(f"REGRING: {len(r1)} vs {len(r2)}")

farklar = []
n = min(len(r1), len(r2))
for i in range(n):
    if r1[i][3] != r2[i][3] or r1[i][0] != r2[i][0]:
        farklar.append(i)
print(f"yazmaç-farklı kayıt: {len(farklar)} / {n}")
if farklar:
    ilk, son = farklar[0], farklar[-1]
    print(f"ilk fark kayıt #{ilk} (insn {r1[ilk][0]:,}), son fark kayıt #{son} (insn {r1[son][0]:,})")
    print(f"fark penceresi: {r1[son][0] - r1[ilk][0]} talimat")

    # hangi yazmaçlar fark ediyor
    from collections import Counter
    regs = Counter()
    for i in farklar:
        for j in range(8):
            if r1[i][3][j] != r2[i][3][j]:
                regs[j] += 1
    print("yazmaç dağılımı (0=EAX..7=ESP):", dict(regs))

    # ilk 12 farkın dökümü
    print("\nilk 12 fark:")
    for i in farklar[:12]:
        print(f"  #{r1[i][0]:,} {r1[i][1]} {r1[i][2]}")
        print(f"    a: {[hex(x) for x in r1[i][3][:5]]}")
        print(f"    b: {[hex(x) for x in r2[i][3][:5]]}")

    # fark sonrası tekrar aynı mı? (yakınsama)
    if son < n - 1:
        print(f"\nson farktan sonra {n - 1 - son} kayıt birebir aynı (yakınsadı)")

# okuma kanalı: word okuma nerede? hangi adres?
print("\n=== İLK FARKIN KAYNAĞI ===")
i0 = farklar[0]
for i in range(max(0, i0 - 6), i0 + 2):
    print(f"  #{r1[i][0]:,} {r1[i][1]} {r1[i][2]}  EAX=0x{r1[i][3][0]:08x} ECX=0x{r1[i][3][2]:08x} ESI=0x{r1[i][3][4]:08x}")
print(f"  ★ word-okuma [ECX]: ECX=0x{r1[i0-1][3][2]:08x} — GMFNW-2 tamponu 0x2f791c içinde mi?",
      0x2f791c <= r1[i0-1][3][2] < 0x2f791c + 260)
