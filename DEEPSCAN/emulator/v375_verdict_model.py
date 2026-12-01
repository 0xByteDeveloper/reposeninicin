#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-10: VERDICT modelinin tam doğrulaması + gereken anahtar çözümü.

Bilinen (mtam6 ring #128,096,430-451 — GERÇEK talimat dizisi):
  not edx                    ; final CRC2 = not(raw)
  mov [edi], edx             ; sakla (0x2f7104) — KULLANILMIYOR verdict'te!
  ...
  lea esi, [esi-4]           ; ESI 0x10615b67 -> 0x10615b63 (BLOB akış işaretçisi)
  mov ecx, [esi]             ; w = dword @0x10615b63  (statik akış sözcüğü?)
  xor ecx, ebx               ; ^ key (EBX=0xf3faa6e0)
  sub ecx, 0x4b994f98
  rol ecx, 1
  not ecx
  cmp ecx, 0x5c454bb9        ; VERDICT

Hedefler:
  1) w @0x10615b63 dosyadan oku → model 0x688735a8 üretiyor mu?
  2) k_required = ? (geçiş için)
  3) hash2 init=2 hipotezi (setup EDX=2): CRC2(init=2, dosya baytları) == 0xd7c7e520?
  4) init lineer çözümü (GF(2)) — genel durum
"""
import struct
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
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

def img_bytes(va, n):
    off = rva2off(va - BASE)
    return data[off:off+n] if off is not None else None

def img_dword(va):
    b = img_bytes(va, 4)
    return struct.unpack('<I', b)[0] if b else None

def rol(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M if n else x
def ror(x, n): n &= 31; return ((x >> n) | (x << (32 - n))) & M if n else x

def verdict_transform(w, k):
    c = (w ^ k) & M
    c = (c - 0x4b994f98) & M
    c = rol(c, 1)
    return c ^ M

# --- 1) model doğrulaması ---
w = img_dword(0x10615b63)
k_ours = 0xf3faa6e0
hesap = verdict_transform(w, k_ours)
print("=== 1) VERDICT MODELİ DOĞRULAMASI ===")
print(f"  w = dword @0x10615b63 (dosya) = 0x{w:08x}")
print(f"  transform(w, k=0x{k_ours:08x}) = 0x{hesap:08x}")
print(f"  gözlenen ECX                = 0x688735a8  {'✓✓✓ MODEL %100 DOĞRULANDI' if hesap == 0x688735a8 else '✗'}")

# --- 2) gereken anahtar ---
print("\n=== 2) GEÇİŞ İÇİN GEREKEN ANAHTAR ===")
hedef = 0x5c454bb9
c = hedef ^ M            # not tersi
c = ror(c, 1)            # rol1 tersi
c = (c + 0x4b994f98) & M # sub tersi
k_req = c ^ w
dk = k_req ^ k_ours
print(f"  k_required = 0x{k_req:08x}")
print(f"  k_ours     = 0x{k_ours:08x}")
print(f"  Δk (XOR)   = 0x{dk:08x}  ({bin(dk).count('1')} bit)")
dar = (k_req - k_ours) & M
if dar & 0x80000000: dar -= 1 << 32
print(f"  Δk (arit.) = {dar:+d}")

# --- 3) hash2 init hipotezleri ---
print("\n=== 3) HASH2 İNİT TARAMASI ===")
# standart CRC-32 tablosu (SBOX2 = tablo ^ K2, döngüdeki xor K2 ile iptal → net standart)
T = []
for i in range(256):
    cc = i
    for _ in range(8):
        cc = (cc >> 1) ^ (0xEDB88320 if cc & 1 else 0)
    T.append(cc)

bolge = img_bytes(0x10719ff1, 0x675)
hedef_raw = 0xd7c7e520   # emülatör raw CRC2

def crc_std(bs, init):
    c = init & M
    for b in bs:
        c = (c >> 8) ^ T[(b ^ c) & 0xFF]
    return c & M

for init in (0, 1, 2, 0xFFFFFFFF):
    r = crc_std(bolge, init)
    print(f"  init=0x{init:08x}: raw=0x{r:08x} {'✓ EŞLEŞTİ!' if r == hedef_raw else ''}")

# --- 4) init lineer çözümü: crc(bs, init) = crc(bs,0) ^ L(init) → L'yi çöz ---
print("\n=== 4) İNİT LİNEER ÇÖZÜMÜ (GF(2)) ===")
raw0 = crc_std(bolge, 0)
print(f"  crc(init=0) = 0x{raw0:08x}, hedef = 0x{hedef_raw:08x}, XOR = 0x{raw0^hedef_raw:08x}")
# L bir lineer harita: 32 bilinmeyen → 32 denklem (her bit için bir init-temel vektörü)
# L(e_i) hesapla
cols = []
for bit in range(32):
    cols.append(crc_std(bolge, 1 << bit) ^ raw0)
# Gaussian elimination: sum(x_i * cols[i]) = hedef ^ raw0
rows = []  # her satır: (maske_bitleri, sonuç)
for i in range(32):
    rows.append([cols[i], (hedef_raw ^ raw0) >> i & 1])
# lineer sistem: her bit j için: XOR over i where cols[i] bit j set of x_i = rhs_j
matriks = []
for j in range(32):
    satir = [(cols[i] >> j) & 1 for i in range(32)] + [((hedef_raw ^ raw0) >> j) & 1]
    matriks.append(satir)
# gauss
piv = []
r = 0
for c_i in range(32):
    pivot = None
    for rr in range(r, 32):
        if matriks[rr][c_i]: pivot = rr; break
    if pivot is None: continue
    matriks[r], matriks[pivot] = matriks[pivot], matriks[r]
    for rr in range(32):
        if rr != r and matriks[rr][c_i]:
            for cc in range(c_i, 33):
                matriks[rr][cc] ^= matriks[r][cc]
    piv.append(c_i); r += 1
if any(all(matriks[rr][cc] == 0 for cc in range(32)) and matriks[rr][32] for rr in range(32)):
    print("  ÇÖZÜM YOK — hash2 girdisi dosya baytları DEĞİL (runtime yazma var!)")
else:
    x = [0]*32
    for idx, c_i in enumerate(piv):
        x[c_i] = matriks[idx][32]
    init_coz = sum(bit << i for i, bit in enumerate(x))
    print(f"  init çözümü = 0x{init_coz:08x}  ({init_coz})")
    print(f"  doğrulama: crc(init=çözüm) = 0x{crc_std(bolge, init_coz):08x} hedef=0x{hedef_raw:08x}")
