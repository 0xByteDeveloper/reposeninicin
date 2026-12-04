#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1b: zincir-tohumunun izini sürme — 0xefe87a30 nerede doğuyor?
GWOI (#128,042,713) → zincir-başı (#128,056,717) arası 492 değişimin
tam dökümü + tohum kaynak sınıflandırması."""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v400b_keylog.json'))

GWOI = 128_042_713
ZINCIR_BASI = 128_056_717
HEDEF = 0xefe87a30

# ---- 1) 0xefe87a30 ilk kez nerede görünüyor? ----
print("=== 1) 0x%08x İLK GÖRÜNÜM ===" % HEDEF)
ilk = None
for i, r in enumerate(kl):
    if r[2] == HEDEF:
        ilk = i
        break
if ilk is not None:
    r = kl[ilk]
    print(f"  #{r[0]:,}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}  EBP=0x{r[4]:08x}")
    print("  bağlam (önce 5 / sonra 3):")
    for j in range(max(0, ilk - 5), min(len(kl), ilk + 4)):
        rr = kl[j]
        isaret = ' <<<' if j == ilk else ''
        print(f"    #{rr[0]:>11,}  EBX←0x{rr[2]:08x}  yazar 0x{rr[1]:08x}  ESI=0x{rr[3]:08x}{isaret}")
    # aynı değeri ALAN kayıt sayısı (tohum tekrar mı?)
    tekrar = [r for r in kl if r[2] == HEDEF]
    print(f"  toplam {len(tekrar)} kez görüldü; konumlar: {[r[0] for r in tekrar[:8]]}")

# ---- 2) GWOI → zincir-başı: SON 40 değişim (tohumun doğuşu) ----
print("\n=== 2) ZİNCİR-BAŞINA SON 40 DEĞİŞİM ===")
son40 = [r for r in kl if r[0] < ZINCIR_BASI][-40:]
for r in son40:
    print(f"  #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}  EBP=0x{r[4]:08x}")

# ---- 3) zincir-başı değerine GÖTÜREN adım: delta analizi ----
print("\n=== 3) SON 60 DEĞİŞİMİN Δxor OPERANDLARI ===")
son60 = [r for r in kl if r[0] < ZINCIR_BASI][-60:]
for i in range(1, len(son60)):
    onceki, r = son60[i-1], son60[i]
    dx = (r[2] ^ onceki[2]) & M32
    da = (r[2] - onceki[2]) & M32
    print(f"  #{r[0]:>11,}  0x{onceki[2]:08x}→0x{r[2]:08x}  Δxor=0x{dx:08x}  yazar 0x{r[1]:08x}")

# ---- 4) yol-baytları eşleşmesi (GMFNW UTF-16LE dörtlüleri) ----
print("\n=== 4) YOL/GWOI/GPWS ADAY DEĞERLERİ TARAMASI ===")
YOL = "C:\\game\\metin2-mobware-v3.dll"
yol_dwordlar = set()
b = YOL.encode('utf-16-le')
for o in range(0, len(b) - 3, 4):
    yol_dwordlar.add(int.from_bytes(b[o:o+4], 'little'))
# UTF-16 dörtlükleri 2 karakterlik
for o in range(0, len(b) - 3, 2):
    yol_dwordlar.add(int.from_bytes(b[o:o+4], 'little'))
# latin1 dörtlükleri
b1 = YOL.encode('latin1')
for o in range(0, len(b1) - 3):
    yol_dwordlar.add(int.from_bytes(b1[o:o+4], 'little'))
# GWOI bayrakları / GPWS
adaylar = dict()
for v in yol_dwordlar:
    adaylar[v] = 'yol-dword'
adaylar[1] = 'GPWS-ret(1)/WSF_VISIBLE'
adaylar[0x00100001] = 'USEROBJECTFLAGS dwFlags varyant'
adaylar[0x00000001] = 'UOI_FLAGS dwFlags'
adaylar[29] = 'GMFNW-ret uzunluk'
adaylar[260] = 'nSize-2'
adaylar[254] = 'nSize-1'

# tüm pencerede bu değerlerin EBX'e ne zaman girdiğini bul
pencere = [r for r in kl if 120_489_888 <= r[0] <= ZINCIR_BASI]
eslesen = []
for i in range(1, len(pencere)):
    dx = (pencere[i][2] ^ pencere[i-1][2]) & M32
    if dx in adaylar:
        eslesen.append((pencere[i], dx, adaylar[dx]))
print(f"  yol/aday eşleşmeli Δxor: {len(eslesen)}")
for r, dx, ad in eslesen[:25]:
    print(f"    #{r[0]:>11,}  Δxor=0x{dx:08x} ({ad})  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")

# ---- 5) GWOI çağrısı çevresinde EBX (API dönüşü doğrudan mı giriyor?) ----
print("\n=== 5) GWOI ÇAĞRISI ÇEVRESİ (#128,042,713 ±) ===")
cevre = [r for r in kl if GWOI - 800 <= r[0] <= GWOI + 1500]
print(f"  {len(cevre)} değişim")
for r in cevre[:24]:
    print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}")

# ---- 6) zincir-başı ÖNCESİ değerler: 0xefe87a30'a giden makro adımlar ----
print("\n=== 6) SON 492 DEĞİŞİMİN YAZAR-EIP DAĞILIMI ===")
k = [r for r in kl if GWOI <= r[0] < ZINCIR_BASI]
c = Counter(r[1] for r in k)
for e, n in c.most_common(12):
    print(f"  0x{e:08x}: {n}")
print(f"toplam {len(k)} kayıt, {len(c)} tekil yazar")
