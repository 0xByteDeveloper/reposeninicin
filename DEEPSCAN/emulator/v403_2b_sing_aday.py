#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-2b: SING OK-hedef adaylarının SİSTEMATİK tüketimi.
Evrenler: (a) REGRING iniş-evreni (343 dispatch kaydından tekil inişler);
(b) host-bölge taraması; (c) imaj geneli tarama → her T bir EBX_req verir.
AYRIMCI SİNYAL AVI: EBX_req değerinin bilinen sabitlerle eşleşmesi
(tasarım anahtarı 'anlamlı' bir değer olabilir — süpürme anahtarı, hash,
boru sabitleri, MOB tasarım anahtarı ailesi...)."""
import json
from collections import Counter

M32 = 0xFFFFFFFF
W = 0x328c1d26
C1, C2, C3 = 0x3e3939ae, 0x1c005f1f, 0x69c66569
EBP = 0x105229b9
EBX_DOGAL = 0x8128c1fc

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x
def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x
def ebx_tersten(delta_hedef, w=W):
    x = ror(delta_hedef, 24)
    x = (x - C3) & M32
    x ^= C2
    x = (x - C1) & M32
    return w ^ x

# ---- evren (a): REGRING iniş siteleri ----
sd = json.load(open('/home/z/my-project/work/v380/v402_sing_dispatch.json'))
inis_sayac = Counter(e['inis'] for e in sd)
print(f"REGRING: {len(sd)} dispatch, {len(inis_sayac)} tekil iniş")
print("en sık 12 iniş:")
for t, n in inis_sayac.most_common(12):
    print(f"  0x{t:08x} × {n}")

# ---- bilinen sabit kümesi (ayrımcı sinyal adayları) ----
BILINEN = {
    0x2175a4ab: 'SING süpürme anahtarı',
    0x8128c1fc: 'SING zehir-k (doğal verdict anahtarı)',
    0xef340745: 'MOB süpürme anahtarı',
    0x79d9bb98: 'MOB tasarım anahtarı',
    0xf3faa6e0: 'MOB zehir (doğal verdict)',
    0x8a231d78: 'Δk_MOB',
    0x3e3939ae: 'boru C1', 0x1c005f1f: 'boru C2', 0x69c66569: 'boru C3',
    0x328c1d26: 'SING w-slot değeri',
    0xe4af1223: 'MOB w-slot değeri',
    0x5c454bb9: 'MOB cmp sabiti',
    0x8ab6b572: 'MOB el-sıkışma anahtarı',
    0x28381adf: 'MOB hash2',
    0x0702c7c1: 'host-VIP(0x042bb869) EBX_req',
}

# ---- (a) iniş-evreni adayları ----
print("\n=== (a) REGRING İNİŞ EVRENİ → EBX_req ===")
bulunan_sinyal = []
for t, n in inis_sayac.most_common():
    d = (t - EBP) & M32
    k = ebx_tersten(d)
    etiket = BILINEN.get(k, '')
    if etiket:
        bulunan_sinyal.append((t, n, k, etiket))
    if n >= 3:  # sık inişleri yaz
        isaret = f'  ★ {etiket}' if etiket else ''
        print(f"  T=0x{t:08x} (×{n}) → EBX_req=0x{k:08x}{isaret}")

# ---- (b) host-bölge taraması: hangi T, EBX_req'i bilinen sabite getirir? ----
print("\n=== (b) TERS TARAMA: bilinen sabit → gereken T ===")
for sabit, ad in BILINEN.items():
    # EBX_req = sabit için δ ve T hesapla
    x = ((W ^ sabit) + C1) & M32
    x ^= C2
    d = rol((x + C3) & M32, 24)
    T = (EBP + d) & M32
    print(f"  EBX=0x{sabit:08x} ({ad:36s}) → δ=0x{d:08x} → T=0x{T:08x}")

# ---- (c) MOB-ok-yapısı analogu: SING'de de 'verdict borusu içinde gömülü
#         tasarım ara-değeri' var mı? Boru ara-adımlarını yaz ----
print("\n=== (c) BORU ARA-ADIMLARI (gömülü sabit avı) ===")
for ad, ebx in (('doğal', EBX_DOGAL),):
    x = (W ^ ebx) & M32
    print(f"  {ad}: w⊕EBX=0x{x:08x}")
    x1 = (x + C1) & M32
    print(f"    +C1 → 0x{x1:08x}")
    x2 = x1 ^ C2
    print(f"    ⊕C2 → 0x{x2:08x}   ← 'ara-değer' (MOB'daki cmp noktası)")
    x3 = (x2 + C3) & M32
    print(f"    +C3 → 0x{x3:08x}")
    d = rol(x3, 24)
    print(f"    rol24 → δ=0x{d:08x}")
    # ara-değerin 'güzel' olup olmadığı
    for sabit, sad in BILINEN.items():
        if x2 == sabit or x1 == sabit or x3 == sabit:
            print(f"    ★ EŞLEŞME: {sad}")

# ---- (d) SING zincir tohumu: v401b keylog'dan zincir-başı analizi ----
print("\n=== (d) SING ZİNCİR YAPISI (v401b keylog — MOB analojisi) ===")
kl = json.load(open('/home/z/my-project/work/v379/v401b_keylog.json'))
print(f"v401b: {len(kl)} kayıt #{kl[0][0]:,} → #{kl[-1][0]:,}")
# verdict anahtarına giden son segment: ESI küçük adımlar
VERDICT_INSN = 141_307_692
seg = [r for r in kl if VERDICT_INSN - 30_000 <= r[0] <= VERDICT_INSN + 20]
print(f"verdict ±pencere: {len(seg)} kayıt")
# yürüyüş segmentlerini bul (ESI ±1/±4)
def segmentler(kayitlar):
    segs, cur = [], [kayitlar[0]]
    for i in range(1, len(kayitlar)):
        d = kayitlar[i][3] - kayitlar[i-1][3]
        if d in (-1, -4, 1, 4) and kayitlar[i][0] - kayitlar[i-1][0] < 500:
            cur.append(kayitlar[i])
        else:
            if len(cur) >= 8:
                segs.append(cur)
            cur = [kayitlar[i]]
    if len(cur) >= 8:
        segs.append(cur)
    return segs
segs = segmentler(seg)
for s in segs[-8:]:
    yon = '↑' if s[-1][3] > s[0][3] else '↓'
    print(f"  #{s[0][0]:>11,}→#{s[-1][0]:>11,} ({len(s):>3} adım) ESI 0x{min(r[3] for r in s):08x}-0x{max(r[3] for r in s):08x} {yon} EBX 0x{s[0][2]:08x}→0x{s[-1][2]:08x}")

# SING tohumu: son segmentin İLK kaydı — EBX=ESI (adres) mi?
if segs:
    s = segs[-1]
    print(f"\n  son segment ilk 6 kayıt:")
    for r in s[:6]:
        print(f"    #{r[0]:>11,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}  EBP=0x{r[4]:08x}")
    # tohum bağlantısı: EBX==ESI (adres-tohum) kayıtları
    for r in s[:30]:
        if r[2] == r[3]:
            print(f"    ★ ADRES-TOHUM: #{r[0]:,} EBX=ESI=0x{r[2]:08x} (yazar 0x{r[1]:08x})")
            break
