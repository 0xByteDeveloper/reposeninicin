#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-1b: v401a EIPS ANALİZİ — kesin segment tablosu + karışım cebiri.
Kanallar:
  A) EIPS 0x10b51143 (segment-başı: eax=start, edx=len) → 197 segment (V377 çapraz)
  B) EIPS 0x106141e9 (mağaza: ecx=CRC, ebp=hücre) → makinenin KENDİ CRC'leri
     ↔ statik hesap (dosya baytları) → içerik=bellek doğrulaması 197/197?
  C) (CRC, EBX) çiftleri → segment→anahtar karışım cebiri:
     EBX_{i+1} ^ EBX_i == CRC_i? · EBX evrimi segment mağazalarına tepki veriyor mu?
  D) verdict zinciri değerleri (0x1060b378/0x10bee879/0x1077055a/0x106abd42).
"""
import json, sys
from collections import Counter

W = '/home/z/my-project/work/v378'
eips = json.load(open(f'{W}/v401a_eips_log.json'))
print(f"v401a EIPS kaydı: {len(eips)}")
c = Counter(r[1] for r in eips)
print("EIP dağılımı:", {hex(k): v for k, v in sorted(c.items())})

baslar = [r for r in eips if r[1] == 0x10b51143]
magaza = [r for r in eips if r[1] == 0x106141e9]
print(f"\nA) segment-başı kaydı: {len(baslar)} · mağaza kaydı: {len(magaza)}")

# B) mağaza CRC'leri ↔ statik hesap
statik = json.load(open('/home/z/my-project/work/v380/v401_segment_crc197.json'))
statik_sira = [(s, l, int(cv, 16)) for _, s, l, cv in
               [(r[0], int(r[1], 16), r[2], r[3]) for r in statik]]
# statik dosya insn-sıralı zaten; EIPS mağazaları da insn-sıralı
eslesen = farkli = 0
karsilastirma = []
for i, r in enumerate(magaza):
    insn, _, eax, ebx, ecx, edx, esi, edi, ebp, esp = r
    crc_makine = ecx
    hucre = ebp
    if i < len(statik_sira):
        st, ln, crc_statik = statik_sira[i]
        es = (crc_makine == crc_statik)
        if es: eslesen += 1
        else: farkli += 1
        karsilastirma.append((i, insn, st, ln, crc_makine, crc_statik, es, hucre))
print(f"\nB) makine-CRC ↔ statik-CRC: {eslenen if False else eslesen}/{len(karsilastirma)} eşleşme")
for i, insn, st, ln, cm, cs, es, hucre in karsilastirma[:6]:
    print(f"  seg{i}: 0x{st:08x} ({ln}B) makine=0x{cm:08x} statik=0x{cs:08x} {'✓' if es else '*** FARKLI ***'}")
if farkli:
    print("  FARKLI olanlar:")
    for i, insn, st, ln, cm, cs, es, hucre in karsilastirma:
        if not es:
            print(f"  seg{i}: 0x{st:08x} ({ln}B) makine=0x{cm:08x} statik=0x{cs:08x} Δ=0x{cm^cs:08x}")

# hücreler
hucreler = Counter(r[8] for r in magaza)
print(f"\nmağaza hücreleri: { {hex(k): v for k, v in hucreler.items()} }")

# C) karışım cebiri: mağaza anlarında EBX
print("\nC) segment mağazalarında EBX (ilk 12 + son 6):")
for i, r in enumerate(magaza):
    if i < 12 or i >= len(magaza) - 6:
        insn, _, eax, ebx, ecx, edx, esi, edi, ebp, esp = r
        print(f"  seg{i:>3} #{insn:>12,} CRC=0x{ecx:08x} EBX=0x{ebx:08x}")
# EBX ardışık farklar ↔ CRC ilişkisi
xor_es = add_es = 0
for i in range(len(magaza) - 1):
    ebx1, ebx2 = magaza[i][3], magaza[i+1][3]
    crc_i = magaza[i][4]
    if (ebx1 ^ ebx2) == crc_i: xor_es += 1
    if ((ebx1 + crc_i) & 0xFFFFFFFF) == ebx2: add_es += 1
print(f"\n  EBX_{i+1} = EBX_i ⊕ CRC_i: {xor_es}/{len(magaza)-1} · EBX+CRC: {add_es}/{len(magaza)-1}")

# D) verdict zinciri
print("\nD) verdict zinciri kayıtları:")
for site, ad in ((0x1060b378, 'w-yükle'), (0x10bee879, 'sub'), (0x1077055a, 'not/cmp'),
                 (0x106abd42, 'zehir-yazıcı')):
    kay = [r for r in eips if r[1] == site]
    print(f"  0x{site:08x} ({ad}): {len(kay)} kayıt")
    for r in kay[:4]:
        print(f"    #{r[0]:,} eax=0x{r[2]:08x} ebx=0x{r[3]:08x} ecx=0x{r[4]:08x} edx=0x{r[5]:08x} esi=0x{r[6]:08x}")

json.dump(magaza, open('/home/z/my-project/work/v380/v401a_magaza_ebps.json', 'w'))
json.dump(baslar, open('/home/z/my-project/work/v380/v401a_baslar_eax_edx.json', 'w'))
print("\n→ v401a_magaza_ebps.json · v401a_baslar_eax_edx.json")
