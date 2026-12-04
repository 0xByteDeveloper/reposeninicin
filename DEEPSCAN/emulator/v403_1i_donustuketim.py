#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1i: API DÖNÜŞ DEĞERLERİNİN VM-AKIŞINDA TÜKETİMİ.
GMFNW-2 dönüşü 0x1d → [EBP_A] yuvasına yazıldı, ESI=yuva.
Yuva sonradan okunuyor mu? Okunduysa değer akışta ne oluyor?
Aynı kontrol GPWS (1) ve GWOI (1) dönüşleri için."""
import json

WORK = '/home/z/my-project/work'
rr = json.load(open(f'{WORK}/v378/v403a_regring.json'))
M = {r[0]: r for r in rr}
sr = json.load(open(f'{WORK}/v378/v403a_son_okuma.json'))

# --- EBP_A'ları çıkar: her API çağrısı-sonrası 'mov [ebp],eax' anındaki EBP ---
API_ANLAR = {
    'GMFNW-2': 127_477_358,
    'GPWS': 128_029_206,
    'GWOI': 128_042_717,
}
print("=== DÖNÜŞ DEĞERİ YUVADAN OKUMALARI ===")
for ad, n in API_ANLAR.items():
    r = M.get(n)
    if not r:
        print(f"{ad}: REGRING dışı")
        continue
    ebp_a = r[3][6]
    eax = r[3][0]
    print(f"\n{ad}: #{n:,}  [EBP_A=0x{ebp_a:08x}] = EAX=0x{eax:08x}")
    # bu adresteki OKUMALAR (çağrı-sonrası)
    oku = [x for x in sr if int(x[1], 16) == ebp_a and x[0] > n]
    print(f"  yuva okumaları (sonrası): {len(oku)}")
    for x in oku[:10]:
        print(f"    #{x[0]:,}  değer 0x{int(x[3],16):08x}")
    if not oku:
        # çağrı ÖNCESİ de bak (yuva zaten var mıydı)
        oku_once = [x for x in sr if int(x[1], 16) == ebp_a and x[0] <= n]
        print(f"  yuva okumaları (öncesi): {len(oku_once)}")
        for x in oku_once[:4]:
            print(f"    #{x[0]:,}  değer 0x{int(x[3],16):08x}")

# --- GMFNW-2 sonrası ESI izi: ESI=EBP_A ile başlayan okumalar ---
print("\n=== GMFNW-2 SONRASI ESI/YIĞIN İZİ (ilk 60 talimat) ===")
n0 = API_ANLAR['GMFNW-2']
k = 0
for n in range(n0 + 1, n0 + 80):
    if n in M:
        r = M[n]
        g = r[3]
        if 'esi' in r[2] or 'ebp' in r[2] or '[e' in r[2]:
            print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} ESI=0x{g[4]:08x} "
                  f"EDI=0x{g[5]:08x} EBP=0x{g[6]:08x}")
            k += 1
            if k >= 18:
                break

# --- değer 0x1d ve 0x0000001d'ın anahtar-zincirine girişi: keylog'da düşük bayt izi ---
# (dönüş değerinin XOR'lanıp zincire girmesi halinde delta'da 0x1d görünür)
kl = json.load(open(f'{WORK}/v378/v403a_keylog.json'))
print("\n=== Δxor=0x1d/0x29 İÇEREN EBX DEĞİŞİMİ (GMFNW-2 sonrası) ===")
sayac = 0
for i in range(1, len(kl)):
    if kl[i][0] < n0:
        continue
    dx = (kl[i][2] ^ kl[i-1][2]) & 0xFFFFFFFF
    if dx in (0x1d, 0x29, 0x0000001d, 0x1d1d1d1d):
        print(f"  #{kl[i][0]:,}  Δxor=0x{dx:08x}  yazar 0x{kl[i][1]:08x}")
        sayac += 1
        if sayac >= 8:
            break
if not sayac:
    print("  (yok — dönüş değeri doğrudan anahtar xor'u değil)")
