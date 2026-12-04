#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1: Δk'in zincir-öncesi girişi — v400b geniş keylog analizi.
Süpürme-sonu (#120,489,888) → zincir-başı (#128,056,717) arasındaki
TAM EBX evrimi: nerede değişiyor, operand ne, kaynak sınıflandırma.

Bilinen sabitler (V401/V402):
  süpürme anahtarı : 0xef340745 (süpürme boyunca sabit)
  zincir-başı (A1) : 0xefe87a30  @#128,056,717
  zehir (doğum)    : 0xf3faa6e0
  tasarım anahtarı : 0x79d9bb98
  Δk               : 0x8a231d78
API çağrıları (pencere içi):
  #120,550,965 GMFNW-1 · #127,477,355 GMFNW-2 · #128,029,202 GPWS
  #128,042,713 GWOI
EIPS kümeleri (V402): 120.5M×2, 120.8M×8, 121.3M×7, 121.9M×7, 122.9M×4,
  123.0M×4, 123.2M×2
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v400b_keylog.json'))
print(f"v400b keylog: {len(kl)} kayıt  #{kl[0][0]:,} → #{kl[-1][0]:,}")

SUPURME_SONU = 120_489_888
ZINCIR_BASI = 128_056_717
API_ANLAR = [(120_550_965, 'GMFNW-1'), (127_477_355, 'GMFNW-2'),
             (128_029_202, 'GPWS'), (128_042_713, 'GWOI')]

# ---- 1) EBX'in süpürme-sonundaki değeri ve ilk değişimler ----
print("\n=== 1) SÜPÜRME-SONU ÇEVRİMİ ===")
seg = [r for r in kl if r[0] <= SUPURME_SONU + 5_000]
print(f"süpürme-sonu ±5K içinde {len(seg)} kayıt")
for r in seg[:12]:
    print(f"  #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}")

# ---- 2) pencereyi aşamalara böl: sabit dilimler ----
print("\n=== 2) EBX DEĞİŞİM ZAMAN ÇİZELGESİ (aşama özeti) ===")
pencere = [r for r in kl if SUPURME_SONU <= r[0] <= ZINCIR_BASI + 10_000]
print(f"pencere [{SUPURME_SONU:,} → {ZINCIR_BASI+10_000:,}]: {len(pencere)} değişim")

# aşama sınırları: API çağrıları + EIPS kümeleri
asinirlar = [(SUPURME_SONU, API_ANLAR[0][0], 'S→GMFNW-1'),
             (API_ANLAR[0][0], API_ANLAR[1][0], 'GMFNW-1→GMFNW-2'),
             (API_ANLAR[1][0], API_ANLAR[2][0], 'GMFNW-2→GPWS'),
             (API_ANLAR[2][0], API_ANLAR[3][0], 'GPWS→GWOI'),
             (API_ANLAR[3][0], ZINCIR_BASI, 'GWOI→zincir-başı'),
             (ZINCIR_BASI, ZINCIR_BASI + 10_000, 'zincir A1..')]
for lo, hi, ad in asinirlar:
    k = [r for r in kl if lo <= r[0] < hi]
    if not k:
        print(f"  {ad:22s} #{lo:>11,}-#{hi:>11,}: 0 değişim (SABİT)")
        continue
    farkli = len(set(r[2] for r in k))
    print(f"  {ad:22s} #{lo:>11,}-#{hi:>11,}: {len(k):>6} değişim, {farkli:>5} tekil EBX")

# ---- 3) İLK değişim: süpürme anahtarından ne zaman ayrılıyor? ----
print("\n=== 3) SÜPÜRME ANAHTARINDAN AYRILMA ===")
SUP = 0xef340745
ayrilis = None
onceki = SUP
for i, r in enumerate(kl):
    if r[0] < SUPURME_SONU:
        onceki = r[2]
        continue
    if r[2] != SUP:
        ayrilis = (i, r, onceki)
        break
if ayrilis:
    i, r, onceki = ayrilis
    print(f"İLK AYRILIŞ: #{r[0]:,}  EBX 0x{onceki:08x} → 0x{r[2]:08x}")
    print(f"  yazar EIP 0x{r[1]:08x}  ESI=0x{r[3]:08x}  EBP=0x{r[4]:08x}")
    print(f"  Δxor = 0x{(r[2] ^ onceki) & M32:08x}")
    # önceki 5 ve sonraki 10 kayıt
    print("  bağlam (önce 3 / sonra 8):")
    for j in range(max(0, i - 3), min(len(kl), i + 9)):
        rr = kl[j]
        isaret = ' <<<' if j == i else ''
        print(f"    #{rr[0]:>11,}  EBX←0x{rr[2]:08x}  yazar 0x{rr[1]:08x}  ESI=0x{rr[3]:08x}{isaret}")
else:
    print("süpürme-sonu penceresinde EBX hâlâ 0xef340745 — ayrılış daha sonra")

# ---- 4) zincir-başına kadar değer dizisi (makro görünüm) ----
print("\n=== 4) MAKRO EBX EVRİMİ (her aşamada ilk/son değer) ===")
for lo, hi, ad in asinirlar:
    k = [r for r in kl if lo <= r[0] < hi]
    if not k:
        print(f"  {ad:22s}: (değişim yok)")
        continue
    print(f"  {ad:22s}: ilk 0x{k[0][2]:08x} → son 0x{k[-1][2]:08x}  ({len(k)} kayıt)")

# ---- 5) en sık yazar-EIP'ler (hangi kod bölgesi anahtarı eviriyor) ----
print("\n=== 5) EN SIK 16 YAZAR-EIP (pencere) ===")
c = Counter((r[1] >> 8) << 8 for r in pencere)  # 256-byte blok bazında
for e, n in c.most_common(16):
    print(f"  0x{e:08x}± : {n:>6} değişim")
