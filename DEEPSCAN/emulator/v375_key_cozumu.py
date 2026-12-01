#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-5: CHECK↔SEGMENT eşleşmesi + rolling-key sapmasının tam çözümü.

Yöntem (tamamen offline, mvadd halka günlüklerinden):
  X_i = F(V_i ^ k_i),  F: rol1→bswap→rol3→bswap→ror1→+C  (C=0x18ac6eeb)
  V_i = akış slotu değeri (okuma günlüğünden, fetch EIP @mov eax,[ebp])
  k_i = F⁻¹(X_i) ^ V_i   (bizim rolling key)
  k_doğru_i = F⁻¹(-E[i]) ^ V_i  (D_i=0 olacak key)
  Δk_i = k_i ^ k_doğru_i  → key sapması (XOR) ve aritmetik fark
  V_i hangi segment finali? → epilog yazma değerleriyle eşleştir → check↔seg haritası
"""
import json, struct
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V374 = '/home/z/my-project/work/v374'
BASE = 0x10000000
M = 0xFFFFFFFF
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def rol(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M if n else x
def ror(x, n): n &= 31; return ((x >> n) | (x << (32 - n))) & M if n else x
def bswap(x): return struct.unpack('<I', struct.pack('>I', x))[0]

C = 0x18ac6eeb
def F(v, k):
    a = (v ^ k) & M
    a = rol(a, 1); a = bswap(a); a = rol(a, 3); a = bswap(a); a = ror(a, 1)
    return (a + C) & M
def Finv(x):
    a = (x - C) & M
    a = rol(a, 1)      # ror 1'in tersi
    a = bswap(a); a = ror(a, 3); a = bswap(a); a = ror(a, 1)  # rol 3'ün tersi = ror 3
    return a           # bu v^k

# --- doğrulama: F dönüşümünü X1 yazıcısının disasm'inden birebir kurduk ---
# X1=0x2cbf9ddc; V1'i okuma günlüğünden bulacağız → k1 çözülür

R = json.load(open(f'{V374}/mvadd_olay_okuma.json'))
Y = json.load(open(f'{V374}/mvadd_olay_yazma.json'))

# fetch EIP'leri (X yazıcılarından geriye: mov eax,[ebp])
FETCH = {
    'X1': (0x10be1192, 123_216_091),
    'X2': (0x105b8810, 123_216_560),
    'X3': (0x10735327 - 0x0, 123_217_352),   # X3 fetch EIP bilinmiyor — aralık taraması
}
print("=== Fetch EIP okumaları ===")
V1ler = [r for r in R if r[3] == '0x10be1192' and 123_210_000 < r[0] < 123_216_092]
for r in V1ler[-4:]: print(f"  X1-fetch #{r[0]:,} [{r[1]}]={r[2]}")
V2ler = [r for r in R if r[3] == '0x105b8810' and 123_210_000 < r[0] < 123_216_561]
for r in V2ler[-4:]: print(f"  X2-fetch #{r[0]:,} [{r[1]}]={r[2]}")

# X3: #123,217,200-352 arası 0x2f7b50-60 slot okumaları
print("\n=== X3 öncesi akış-slotu okumaları (#123,217,150-352) ===")
v3aday = [r for r in R if 0x2f7b40 <= int(r[1], 16) <= 0x2f7b60 and 123_217_150 < r[0] < 123_217_352]
for r in v3aday: print(f"  #{r[0]:,} [{r[1]}]={r[2]} EIP={r[3]}")

# --- epilog final değerleri → segment haritası ---
prog = json.load(open(f'{V374}/mseg_eiplog.json'))
epi  = json.load(open(f'{V374}/mepi_eiplog.json'))
final2seg = {}
for p, e in zip(prog, epi):
    raw = int(e[4], 16)
    final2seg[raw ^ 0xFFFFFFFF] = (int(p[2], 16), int(p[5], 16), int(e[4], 16))

# E-dizisi
eoff = rva2off(0x6CF710)
E = list(struct.unpack_from('<64I', data, eoff))

# --- analiz ---
Xler = [0x2cbf9ddc, 0x5bb8a33e, 0xc2b1f28c, 0xb5b6ba00, 0x2509d76f]
print("\n=== K çözümü (V biliniyorsa) ===")
Vs = {}
if V1ler: Vs[0] = int(V1ler[-1][2], 16)
if V2ler: Vs[1] = int(V2ler[-1][2], 16)

for i, X in enumerate(Xler):
    satir = f"check{i+1}: X={X:08x}"
    if i in Vs:
        V = Vs[i]
        k_ours = Finv(X) ^ V
        k_true = Finv((-E[i]) & M) ^ V
        seg = final2seg.get(V)
        dk_xor = k_ours ^ k_true
        dk_ar = (k_ours - k_true) & M
        if dk_ar & 0x80000000: dk_ar -= 1 << 32
        satir += (f" V={V:08x} seg={seg and (hex(seg[0]), hex(seg[1]))}"
                  f" k_ours={k_ours:08x} k_true={k_true:08x}"
                  f" Δk_xor={dk_xor:08x} Δk_ar={dk_ar:+d}")
    print(satir)
    # V bilinmese de: k_true - k_ours farkının V'den bağımsız kısmı:
    # X + E[i] = D_i biliniyor; F(V^k) yapısı gereği Δk, V'e bağlı olabilir
print("\nNot: X3/X4/X5 fetch EIP'leri bulununca aynı çözüm uygulanacak.")
