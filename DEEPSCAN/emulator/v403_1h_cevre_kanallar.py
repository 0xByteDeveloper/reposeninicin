#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-1h: ÇEVRE KANALLARININ TAM KAPANMASI.
(a) GMFNW dönüş değeri (EAX=uzunluk) — REGRING'de çağrı-sonrası tüketim
(b) GWOI bayrak tamponu [0x2f6e0c,+12) — yazıldıktan sonra okundu mu?
(c) GPWS dönüş değeri (EAX=1) — REGRING'de tüketim
(d) IsWow64Process / GetModuleHandleA / LocalAlloc dönüşleri (erken çağrılar)"""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

rr = json.load(open(f'{WORK}/v378/v403a_regring.json'))
M = {r[0]: r for r in rr}
sr = json.load(open(f'{WORK}/v378/v403a_son_okuma.json'))

def cevre(n_lo, n_hi, ad, maks=24):
    print(f"\n=== {ad} ===")
    k = 0
    for n in range(n_lo, n_hi):
        if n in M:
            r = M[n]
            g = r[3]
            print(f"#{n:,} {r[1]:>10s}: {r[2]:30s} EAX=0x{g[0]:08x} EBX=0x{g[1]:08x} "
                  f"ECX=0x{g[2]:08x} EDX=0x{g[3]:08x}")
            k += 1
            if k >= maks:
                break

# (a) GMFNW-2 @#127,477,355 — dönüş sonrası
cevre(127_477_355, 127_477_400, "GMFNW-2 SONRASI (dönüş değeri tüketimi)")

# (c) GPWS @#128,029,202 — dönüş sonrası
cevre(128_029_202, 128_029_240, "GPWS SONRASI")

# GWOI @#128,042,713 — dönüş sonrası
cevre(128_042_713, 128_042_750, "GWOI SONRASI")

# (b) GWOI bayrak tamponu okumaları — tüm koşu
print("\n=== GWOİ BAYRAK TAMPONU [0x2f6e0c,0x2f6e18) OKUMALARI ===")
gwoi_oku = [r for r in sr
            if 0x2f6e0c <= int(r[1], 16) < 0x2f6e18 and r[0] > 128_042_713]
print(f"  GWOI-sonrası okuma: {len(gwoi_oku)}")
for r in gwoi_oku[:8]:
    print(f"    #{r[0]:,}  [0x{int(r[1],16):08x}] = 0x{int(r[3],16):08x}")

# tüm koşuda o bölge okumaları (yazı ÖNCESİ VM kullanımı hariç)
tum = [r for r in sr if 0x2f6e0c <= int(r[1], 16) < 0x2f6e18]
print(f"  toplam (tüm koşu): {len(tum)} — son 5:")
for r in tum[-5:]:
    print(f"    #{r[0]:,}  [0x{int(r[1],16):08x}] = 0x{int(r[3],16):08x}")

# (d) erken API'lerin dönüş tüketimi — REGRING dışı; ama img2/keylog ile dolaylı.
# GMFNW-1 @#120,550,965: REGRING penceresi dışı — v403b fark koşusu kapsayacak.
print("\n=== ÖZET: ÇEVRE KANAL DURUMU ===")
print("  GMFNW-1/2 yol İÇERİĞİ: tampon HİÇ okunmadı (563K okuma kaydında 0) → ÖLÜ")
print("  GMFNW-2 dönüş (uzunluk): yukarıdaki talimat dizisinde görülecek")
print("  GPWS dönüş (1): yukarıda")
print("  GWOI bayrakları: yukarıda")
