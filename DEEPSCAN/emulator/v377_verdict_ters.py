#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2i: VERDICT TERSİNE ÇEVRME — k zehirlenmiş mi, w mi?

Bilinen (mtam6):
  w_ours  = 0x28381adf  (hash2 final, 0x10719ff1+0x675)
  k_ours  = 0xf3faa6e0  (EBX, hash2 ve cmp anında sabit)
  ECX_cmp = 0x688735a8  (hesaplanan taraf)
  sabit   = 0x5c454bb9  (beklenen)

Model (V375): transform(w,k) = ~(rol1((w ^ k) - 0x4b994f98))
Doğrula: transform(w_ours,k_ours) == ECX_cmp?
Ters: tasarım değerleri — A) k_design (w doğru), B) w_design (k doğru)
Ek: hash2 bölgesinin statik CRC'si (UNPACKED imaj) == w_ours?
"""
import struct, zlib
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
M = 0xFFFFFFFF

w_ours = 0x28381adf
k_ours = 0xf3faa6e0
ECX_cmp = 0x688735a8
BEKLENEN = 0x5c454bb9

def rol(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M if n else x
def ror(x, n): n &= 31; return ((x >> n) | (x << (32 - n))) & M if n else x

def transform(w, k):
    return (~(rol(1, ((w ^ k) - 0x4b994f98) & M))) & M if False else \
           (~rol(((w ^ k) - 0x4b994f98) & M, 1)) & M

print("=== 1) MODEL DOĞRULAMASI ===")
t = transform(w_ours, k_ours)
print(f"transform(w_ours, k_ours) = 0x{t:08x}")
print(f"ECX_cmp                   = 0x{ECX_cmp:08x}  eşit={t == ECX_cmp}")

# alternatif dönüşümler (model tutmazsa)
if t != ECX_cmp:
    print("\nmodel tutmadı — alternatifler:")
    alt = {
        'rol1 sonra not, fark önce': (~rol(((w_ours - k_ours) & M), 1)) & M,
        'not sonra rol1': rol((~(w_ours ^ k_ours)) & M, 1),
        'xor sadece': (w_ours ^ k_ours) & M,
        'rol1((w^k))': rol(w_ours ^ k_ours, 1),
        'not(rol1(w^k))': (~rol(w_ours ^ k_ours, 1)) & M,
        'rol1((w^k)-0x4b994f98) (not yok)': rol(((w_ours ^ k_ours) - 0x4b994f98) & M, 1),
        '(w^k)-0x4b994f98': ((w_ours ^ k_ours) - 0x4b994f98) & M,
        'w+k': (w_ours + k_ours) & M,
        'not(w)+k': ((~w_ours & M) + k_ours) & M,
        'not(rol1(w-k))': (~rol((w_ours - k_ours) & M, 1)) & M,
    }
    for ad, v in alt.items():
        print(f"  {ad:32s} = 0x{v:08x} {'<< EŞİT!' if v == ECX_cmp else ''}")

print("\n=== 2) TASARIM DEĞERLERİ (tersine çevirme) ===")
# transform(w,k) = BEKLENEN çözümü:
#   ~rol1((w^k) - C) = B  →  rol1((w^k) - C) = ~B  →  (w^k) - C = ror1(~B)  →  w^k = ror1(~B) + C
C = 0x4b994f98
xor_req = (ror((~BEKLENEN) & M, 1) + C) & M
print(f"w ^ k (tasarım) = ror1(~0x{BEKLENEN:08x}) + 0x{C:08x} = 0x{xor_req:08x}")
k_design_A = w_ours ^ xor_req   # hipotez A: w doğru, k zehirlenmiş
w_design_B = k_ours ^ xor_req   # hipotez B: k doğru, w zehirlenmiş
print(f"  hipotez A: k_design = 0x{k_design_A:08x}  (k_ours=0x{k_ours:08x}, Δk={k_ours ^ k_design_A:08x})")
print(f"  hipotez B: w_design = 0x{w_design_B:08x}  (w_ours=0x{w_ours:08x}, Δw={w_ours ^ w_design_B:08x})")

# V375'in eski bulgusuyla karşılaştır: k_req=0x79d9bb98, Δk=0x8a231d78
print(f"  V375 k_req=0x79d9bb98 ile k_design_A eşit mi: {k_design_A == 0x79d9bb98}")
print(f"  V375 Δk=0x8a231d78 ile yeni Δk eşit mi: {(k_ours ^ k_design_A) == 0x8a231d78}")

print("\n=== 3) HASH2 STATİK DOĞRULAMA (UNPACKED imaj) ===")
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
ptr, ln = 0x10719ff1, 0x675
off = rva2off(ptr - BASE)
bolge = data[off:off+ln]
crc = zlib.crc32(bolge, 0) & M
print(f"bölge 0x{ptr:08x}+{ln}: zlib.crc32 = 0x{crc:08x}")
print(f"hash2-FİNAL EDX(raw)    = 0xd7c7e520  eşit={crc == 0xd7c7e520}")
print(f"final(~raw)             = 0x{crc ^ M:08x}  (w_ours=0x{w_ours:08x} eşit={crc ^ M == w_ours})")

# hash2 bölgesi ilk/son baytlar
print(f"ilk 16 bayt: {bolge[:16].hex()}")
print(f"son 16 bayt: {bolge[-16:].hex()}")

# E-tablosu ile bölge ilişkisi: 0x10719ff1 nerede? E-tablo 0x106cf710.
print(f"\nE-tablosu 0x106cf710; hash2 bölgesi 0x10719ff1 (fark: 0x{0x10719ff1-0x106cf710:x})")
print(f"X-fetch tablosu 0x1071a6xx — hash2 sonu 0x1071a666 (bitişik!)")
