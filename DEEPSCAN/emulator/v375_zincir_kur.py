#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-9: Kontrol zincirinin Python birebir kurulumu + sapma kaynağının izolasyonu.

Bilinenler (mtam6):
  X1..X5 (vAdd işlenenleri), V1..V5 (blob akış değerleri), k1..k5 (EBX fetch anında)
  F1 dönüşümü (X1 sitesi): rol1→bswap→rol3→bswap→ror1→+0x18ac6eeb
  key güncellemesi: xor ebx, X (her decode sonrası)
  verdict: CRC2(blob[0x10719ff1..+1653]) → [slot] → fetch → xor ebx → sub 0x4b994f98
           → rol1 → not → cmp 0x5c454bb9
Hedefler:
  1) F1(V_i ^ k_i) == X_i doğrula (model %100)
  2) k-zincir tutarlılığı: k_{i+1} = k_i ^ X_i ?
  3) verdict dönüşümünü kur: gözlenen 0x688735a8'i üret
  4) CRC2'yi offline hesapla (statik blob!) → eşleşme?
  5) 'doğru' k'yi çöz: verdict'in 0x5c454bb9 olması için gereken anahtar sapması
"""
import json, struct
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V = '/home/z/my-project/work/v375'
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

def img_dword(va):
    off = rva2off(va - BASE)
    return struct.unpack_from('<I', data, off)[0] if off is not None else None

def rol(x, n): n &= 31; return ((x << n) | (x >> (32 - n))) & M if n else x
def ror(x, n): n &= 31; return ((x >> n) | (x << (32 - n))) & M if n else x
def bswap(x): return struct.unpack('<I', struct.pack('>I', x))[0]

def F1(v, k):
    a = (v ^ k) & M
    a = rol(a, 1); a = bswap(a); a = rol(a, 3); a = bswap(a); a = ror(a, 1)
    return (a + 0x18ac6eeb) & M

# --- gözlenen değerler (mtam6) ---
X = {1: 0x2cbf9ddc, 2: 0x5bb8a33e, 3: 0xc2b1f28c, 4: 0xb5b6ba00, 5: 0x2509d76f}
Vf = {1: (0x1071a8c3, 0x72a300dc, 0x10712552),   # (V_addr, V, k) X1-fetch #123216061
      2: (0x1071a894, 0x24d2db3b, 0x2cd33dd1),   # X2-fetch
      3: (0x1071a85c, 0xad9a2e19, 0x98ea9e5d),   # X3-fetch
      4: (0x1071a80e, 0xb5818b14, 0x4a2d5f89),   # X4-fetch
      5: (0x1071a8a9, 0xc85fa8db, 0x2cb38eba)}   # X5-fetch #123216305
E = {0: 0xd3406c50, 1: 0xa4475cc6, 2: 0x3d4e0d7c, 3: 0x4a493dea, 4: 0xdaf6207b}

print("=== 1) F1 dönüşüm doğrulaması: F1(V^k) == X ? ===")
for i in range(1, 6):
    addr, v, k = Vf[i]
    hesap = F1(v, k)
    print(f"  X{i}: F1(V@0x{addr:x} ^ k) = 0x{hesap:08x}  gözlenen=0x{X[i]:08x}  "
          f"{'✓ EŞLEŞTİ' if hesap == X[i] else '✗ (yanlış fetch eşlemesi — V veya k)'}")

# --- fetch eşlemesi düzeltmesi: her X için vAdd'den GERİYE en yakın fetch'i bul ---
print("\n=== 1b) Doğru fetch eşlemesi (vAdd insn'den geriye) ===")
recs = json.load(open(f'{V}/mtam6_eips_log.json'))
FETCH_EIP = {0x10be1192: 1, 0x105b8810: 2, 0x107352e4: 3, 0x10741c42: 4, 0x10b66d03: 5}
VADD_INSN = {1: 123216361, 2: 123216758, 3: 123217236, 4: 123218334, 5: 123218860}
fetches = [r for r in recs if r[1] in FETCH_EIP]
eslesme = {}
for i, vi in VADD_INSN.items():
    adaylar = [r for r in fetches if FETCH_EIP[r[1]] == i and r[0] < vi]
    if adaylar:
        r = max(adaylar, key=lambda r: r[0])   # en yakın önceki fetch
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        v = img_dword(EBP) if 0x10000000 <= EBP < 0x11000000 else None
        eslesme[i] = (r[0], EBP, v, EBX)
        hesap = F1(v, EBX) if v is not None else None
        print(f"  X{i} (vAdd #{vi:,}): fetch #{insn:,} EBP=0x{EBP:08x} V=0x{v:08x} k=0x{EBX:08x} "
              f"→ F1=0x{hesap:08x} hedef=0x{X[i]:08x} {'✓' if hesap == X[i] else '✗'}")

# --- 3) verdict dönüşümü ---
print("\n=== 3) VERDICT dönüşümü ===")
CRC2_final = 0x28381adf
EBX_verdict = 0xf3faa6e0
gorulen = 0x688735a8
# zincir: V=CRC2_final → xor ebx → sub 0x4b994f98 → rol1 → not → cmp
def verdict_deger(V, k):
    c = (V ^ k) & M
    c = (c - 0x4b994f98) & M
    c = rol(c, 1)
    c = c ^ M   # not
    return c
print(f"  verdict_deger(CRC2, EBX) = 0x{verdict_deger(CRC2_final, EBX_verdict):08x}  gözlenen=0x{gorulen:08x} "
      f"{'✓ DOĞRULANDI' if verdict_deger(CRC2_final, EBX_verdict) == gorulen else '✗'}")

# --- 4) CRC2 offline ---
print("\n=== 4) CRC2 offline (blob [0x10719ff1, +0x675)) ===")
def crc_vmp(bs):
    c = 0
    for b in bs:
        esi = (b ^ c) & 0xFF
        # SBOX2 @0x10572628 = tablo ^ K2, K2=0x6426319e → net standart tablo
        c = (c >> 8) ^ SBOX2[esi]
    return c & M
soff = rva2off(0x572628)
SBOX2 = list(struct.unpack_from('<256I', data, soff))
def make_crc_table():
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (0xEDB88320 if c & 1 else 0)
        tbl.append(c)
    return tbl
T = make_crc_table()
K2 = 0x6426319e
sbox2_std = all(SBOX2[i] == (T[i] ^ K2) for i in range(256))
print(f"  SBOX2 == std_tablo ^ 0x{K2:08x}: {sbox2_std}")
start, ln = 0x10719ff1, 0x675
off = rva2off(start - BASE)
bolge = data[off:off+ln]
raw2 = crc_vmp(bolge)
print(f"  Python CRC2(raw) = 0x{raw2:08x}  emülatör(raw) = 0xd7c7e520  "
      f"{'✓ EŞLEŞTİ — hash STATİK blob baytları üzerinden!' if raw2 == 0xd7c7e520 else '✗'}")

# --- 5) doğru anahtar çözümü ---
print("\n=== 5) VERDICT'in geçmesi için gereken anahtar ===")
# verdict_deger(V, k) == 0x5c454bb9 → k çöz
# geriye çöz: not → rol^{-1}=ror1 → +0x4b994f98 → xor V
hedef = 0x5c454bb9
c = hedef ^ M            # not'un tersi
c = ror(c, 1)            # rol1'in tersi
c = (c + 0x4b994f98) & M # sub'ın tersi
k_gerekli = c ^ CRC2_final
print(f"  k_gerekli = 0x{k_gerekli:08x}   bizim k = 0x{EBX_verdict:08x}")
dk = k_gerekli ^ EBX_verdict
print(f"  Δk (XOR) = 0x{dk:08x}  ({bin(dk).count('1')} bit fark)")
dar = (k_gerekli - EBX_verdict) & M
if dar & 0x80000000: dar -= 1 << 32
print(f"  Δk (aritmetik) = {dar:+d}")

# --- 6) X zinciri sapması: k_true_i = Finv(-E[i]) ^ V_i ---
print("\n=== 6) X-için 'doğru' anahtarlar (D_i=0 olacak şekilde) ===")
for i in range(1, 6):
    if i not in eslesme: continue
    insn, addr, v, k_ours = eslesme[i]
    if v is None: continue
    # F1^{-1}(x): (x - C) → rol1 → bswap → ror3 → bswap → ror1  → v^k
    x_hedef = (-E[i-1]) & M
    a = (x_hedef - 0x18ac6eeb) & M
    a = rol(a, 1); a = bswap(a); a = ror(a, 3); a = bswap(a); a = ror(a, 1)
    k_true = a ^ v
    dk = k_true ^ k_ours
    print(f"  X{i}: k_ours=0x{k_ours:08x} k_true(D=0)=0x{k_true:08x} Δk=0x{dk:08x} ({bin(dk).count('1')}bit)")
