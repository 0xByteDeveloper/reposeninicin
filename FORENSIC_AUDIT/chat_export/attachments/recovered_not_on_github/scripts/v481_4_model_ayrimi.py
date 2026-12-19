#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — Model ayrımı: saf ikame mi, sub+XOR mu?
Kanıt 1: CYCLE-literal koşuları .data içinde — bağlamlarıyla
Kanıt 2: doc'un doğrulama tabloları (0x1018076c, 0x101859ac) gerçek baytları
Kanıt 3: S(rakam)=CYCLE hipotezi — '0'..'9' → 32 16 14 06 22 26 34 36 + devamı?
"""
import struct, json, re
from collections import Counter, defaultdict

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]

# tüm CYCLE rotasyonları
rots = [bytes(CYCLE[i:]+CYCLE[:i]) for i in range(8)]

# ---- Kanıt 1: CYCLE-literal koşuları (>=6 bayt) ----
print("=== KANIT 1: CYCLE-literal koşuları (>=6B) — ilk 30 ===")
bulunan = []
for i in range(len(dd) - 6):
    for r, rot in enumerate(rots):
        if dd[i:i+6] == rot[:6]:
            # koşu uzunluğu
            L = 6
            while i+L < len(dd) and dd[i+L] == CYCLE[(i - 0 + L + r) % 8 - ((i+L)%8 - i%8) if False else (r + L) % 8]:
                L += 1
            # düzelt: koşu rot[(i+k)%8] diye gidiyor; rot = CYCLE kaydırılmış r
            # koşu baytı k için: CYCLE[(r+k)%8]; i'nin kendisi faz r'de başlıyor
            L = 6
            while i+L < len(dd) and dd[i+L] == CYCLE[(r + L) % 8]:
                L += 1
            bulunan.append((i, r, L))
            break
print(f"toplam koşu: {len(bulunan)}")
for (off, r, L) in bulunan[:30]:
    va = DVA + off
    önce = dd[max(0,off-12):off]
    koşu = dd[off:off+L]
    sonra = dd[off+L:off+L+12]
    print(f"  {hex(va)} faz={r} uzunluk={L} önce={önce.hex()} [CYCLE] sonra={sonra.hex()}")

# ---- Kanıt 2: doc'un iki tablosu ----
print("\n=== KANIT 2: doc doğrulama tabloları ===")
for hedef in (0x1018076c, 0x101859ac):
    off = hedef - DVA
    print(f"\n--- tablo {hex(hedef)} (.data+{hex(off)}) ---")
    for r in range(16):
        va = DVA + off - 32 + r*16
        row = dd[off-32+r*16: off-16+r*16]
        h = ' '.join(f'{b:02x}' for b in row)
        a = ''.join(chr(b) if 0x20 <= b < 0x7f else '·' for b in row)
        print(f"  {va:08x} {h}  {a}")

# ---- Kanıt 3: S(rakam)=CYCLE hipotezi ----
# Eğer S('0'..'9') = 8-döngü + 2 daha: hangi 2 bayt? deneme: '8','9' → ?
# Önce: CYCLE-literal koşularının ÖNCESİ/SONRASI bu hipotezle rakam olmalı
print("\n=== KANIT 3: hipotez testi — koşu bağlamı rakam-mı? ===")
# S adayı: '0'->32 '1'->16 '2'->14 '3'->06 '4'->22 '5'->26 '6'->34 '7'->36
S_aday = {ord('0'):0x32, ord('1'):0x16, ord('2'):0x14, ord('3'):0x06,
          ord('4'):0x22, ord('5'):0x26, ord('6'):0x34, ord('7'):0x36}
Sters = {v:k for k,v in S_aday.items()}
uyum = 0; toplam = 0
for (off, r, L) in bulunan[:200]:
    önce = dd[max(0,off-8):off]
    sonra = dd[off+L:off+L+8]
    for b in list(önce)+list(sonra):
        if b in Sters:
            uyum += 1
        toplam += 1
print(f"koşu çevresi baytların {uyum}/{toplam} tanesi S⁻¹'de (rakam-adayı)")

# ---- Kanıt 4: 33 11 23 biriminin geçtiği yerler (ilk 12) ----
print("\n=== KANIT 4: '33 11 23' (371×) bağlamları ===")
say = 0
for m in re.finditer(re.escape(bytes.fromhex('331123')), dd):
    if say >= 12: break
    off = m.start()
    va = DVA + off
    ctx = dd[off-16:off+19]
    print(f"  {hex(va)} {ctx.hex()}")
    say += 1

# ---- Kanıt 5: en sık birimlerin S_aday ile çözümü ----
print("\n=== KANIT 5: sık birimler S_aday tersiyle ===")
birimler = ['331123','22263d','14062b','32161d','34363b','211521','1123',
            '170e02072e02273e020737171123','11233533112327331123',
            '3311233533112327331123','0e0223222e0235343e0233321e02']
for bh in birimler:
    b = bytes.fromhex(bh)
    coz = ''.join(chr(Sters.get(x, 0x3f)) if x in Sters else '?' for x in b)
    print(f"  {bh} ({len(b)}B) → S_aday⁻¹: {coz!r}")
