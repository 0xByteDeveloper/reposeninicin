#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-16: VERDICT cerrahi müdahale değerlerinin kesin hesabı.

Verdict zinciri (ring #128,096,436-463, mtam6):
  lea esi,[esi-4]           ; ESI 0x10615b67 → 0x10615b63
  mov ecx,[esi]             ; w = [0x10615b63] = 0xe4af1223 (dosya)
  xor ecx,ebx               ; ^ k (=0xf3faa6e0 bizde)
  sub ecx,0x4b994f98
  rol ecx,1
  not ecx
  cmp ecx,0x5c454bb9        ; GEÇİŞ koşulu
  --- OK yolu devamı ---
  neg ecx
  add ecx,0x68d63ccd
  not ecx
  dec ecx
  xor ebx,ecx               ; anahtar güncelle (design verdict değeriyle!)
  add ebp,ecx               ; akış konumu ilerlet
  jmp ebp                   ; OK yolu dispatch

EXP-A (anahtar sapmış, w sağlam): EBX ← k_req = w ^ 0x9d76a9bb
     → zincir doğal olarak 0x5c454bb9 üretir, OK yolu design-anahtarla akar
EXP-B (w patch'lenmiş, anahtar sağlam): ECX ← 0x5c454bb9 cmp'de
     → OK yolu bizim anahtar + design verdict değeriyle akar
"""
M = 0xFFFFFFFF

def rol(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M if n else x

W = 0xe4af1223          # dosya sözcüğü @0x10615b63
K_OURS = 0xf3faa6e0     # bizim verdict anahtarı (tüm ortamlarda değişmez)
HEDEF = 0x5c454bb9      # cmp sabiti
C1 = 0x4b994f98         # sub sabiti

def transform(x):       # (w^k) → cmp değeri
    c = (x - C1) & M
    c = rol(c, 1)
    return c ^ M

# (w ^ k) için gereken değer
# not(rol1(y - C1)) = HEDEF → rol1(y-C1) = ~HEDEF → y-C1 = ror1(~HEDEF) → y = ror1(~HEDEF)+C1
def ror(x, n): n &= 31; return ((x >> n) | (x << (32 - n))) & M if n else x
y_req = (ror((HEDEF ^ M), 1) + C1) & M
print(f"(w ^ k) gereken değer = 0x{y_req:08x}")
print(f"doğrulama: transform(0x{y_req:08x}) = 0x{transform(y_req):08x}  hedef=0x{HEDEF:08x} "
      f"{'✓' if transform(y_req) == HEDEF else '✗'}")

k_req = W ^ y_req
print(f"\nEXP-A: k_required = W ^ y_req = 0x{W:08x} ^ 0x{y_req:08x} = 0x{k_req:08x}")
print(f"  bizim anahtar = 0x{K_OURS:08x}  Δk = 0x{k_req ^ K_OURS:08x}")
print(f"  EBX ← 0x{k_req:08x} (xor ecx,ebx'den ÖNCE)")

# OK yolu devam değerleri (design verdict değeriyle)
ec = HEDEF
ec = (-ec) & M
ec = (ec + 0x68d63ccd) & M
ec = ec ^ M
ec = (ec - 1) & M
print(f"\nOK yolu güncelleme değeri (design): xor/add ebp değeri = 0x{ec:08x}")
print(f"  EXP-A sonrası anahtar: 0x{(k_req ^ ec):08x}")
print(f"  EXP-B sonrası anahtar: 0x{(K_OURS ^ ec):08x}")

# EXP-B: cmp'de ECX ← 0x5c454bb9 (zf=1 kurmak yerine talimatı atla + bayraklar)
print(f"\nEXP-B: cmp @0x1077055c'de ECX ← 0x{HEDEF:08x} + ZF=1 (talimatı atla)")
