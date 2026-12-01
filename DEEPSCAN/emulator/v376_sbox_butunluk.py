#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-C: Tablo bütünlüğü — çatlak-geri-alma araştırmasının kalbi.

Hipotezler:
  H1: .retard1'deki anahtarlı SBOX'lar bozulmuş (crack SBOX girdisini
      değiştirmiş) → T[j]^K ile karşılaştır → sapmaları BUL, orijinali GERİ AL
  H2: Tablolar sağlam → deltalar tasarım-değeri → çatlak başka yerde
Test edilen tablolar (MOB):
  - Ana SBOX @0x1075d7e0 (K=0x23824EDA, 197-segment taramasında kullanılan)
  - Tablo-1 @0x106cf710 (K3=0xd3406c50, tur-1 çeki E-tablosu, 60 giriş SBOX-vari)
  - Tablo-2 @0x106d1ee0 (K2=0xf974f27c, tur-2 bölge)
  + .retard1 içindeki TÜM 1024-baytlık blokların SBOX-olanları (100 CRC tablosu)
"""
import struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'

def crc_table():
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (0xEDB88320 ^ (c >> 1)) if (c & 1) else (c >> 1)
        tbl.append(c)
    return tbl
T = crc_table()
Tset = {v: i for i, v in enumerate(T)}

def sbox_test(vals):
    """vals: dword listesi → (en iyi K, eşleşme sayısı, perm)"""
    histo = Counter()
    for v in vals:
        for j in range(256):
            histo[v ^ T[j]] += 1
    K, c = histo.most_common(1)[0]
    perm = [Tset.get(v ^ K) for v in vals]
    return K, c, perm

def load(path, rva, n):
    pe = pefile.PE(path); data = open(path, 'rb').read()
    def rva2off(r):
        for s in pe.sections:
            if s.VirtualAddress <= r < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                o = s.PointerToRawData + (r - s.VirtualAddress)
                if o < s.PointerToRawData + s.SizeOfRawData:
                    return o
        return None
    off = rva2off(rva)
    return struct.unpack_from(f'<{n}I', data, off), data, rva2off

print("=" * 76)
print("TEST 1 — MOB Ana SBOX @0x1075d7e0 (K=0x23824EDA bekleniyor), 256 giriş")
print("=" * 76)
vals, data, rva2off = load(MOB, 0x75D7E0, 256)
K, c, perm = sbox_test(list(vals))
print(f"en iyi K=0x{K:08x}, eşleşme={c}/256")
beklenenK = 0x23824EDA
print(f"beklenen K=0x{beklenenK:08x} ile eşleşme: {sum(1 for v in vals if (v ^ beklenenK) in Tset)}/256")
if c == 256:
    print("→ SBOX TAMAMEN SAĞLAM (perm izomorfik)")
    duz = [Tset.get(v ^ K) for v in vals]
    print(f"   perm özdeşlik mi (T[i]^K sıralı)?: {duz == list(range(256))}")
    sapma = [(i, duz[i]) for i in range(256) if duz[i] != i]
    print(f"   kimlikten sapma sayısı: {len(sapma)} (ilk 10: {sapma[:10]})")
else:
    print("→ SBOX'TA SAPMA VAR! — giriş giriş liste:")
    for i, v in enumerate(vals):
        j = Tset.get(v ^ K)
        if j is None:
            print(f"   SBOX[{i:3d}] = 0x{v:08x}  SAPMA (T[j]^K değil!)")

print()
print("=" * 76)
print("TEST 2 — MOB Tablo-2 @0x106d1ee0, TAM 256 giriş")
print("=" * 76)
vals2, _, _ = load(MOB, 0x6D1EE0, 256)
K2, c2, perm2 = sbox_test(list(vals2))
print(f"en iyi K2=0x{K2:08x}, eşleşme={c2}/256")
if c2 < 256:
    print("SAPMALAR (tur-2 çeki bölgesi!):")
    for i, v in enumerate(vals2):
        if Tset.get(v ^ K2) is None:
            print(f"   T2[{i:3d}] = 0x{v:08x}  SAPMA — beklenen T[?]^K2 değil")
    # perm yapısından tahmin: perm2'nin örüntüsünü çöz, eksik girişleri TAHMİN ET
    print(f"perm2 (ilk 80): {perm2[:80]}")
else:
    print("→ sağlam; perm2 örüntüsü:", perm2[:40])

print()
print("=" * 76)
print("TEST 3 — MOB Tablo-1 @0x106cf710: 60 giriş sonrası nedir?")
print("=" * 76)
vals1, _, _ = load(MOB, 0x6CF710, 256)
K3, c3, perm3 = sbox_test(list(vals1))
print(f"en iyi K3=0x{K3:08x}, eşleşme={c3}/256")
print(f"perm3 (ilk 64): {perm3[:64]}")
print(f"perm3 (64-128): {perm3[64:128]}")
# örüntü tahmini: blok sırası 0,3,2,5,4,7,6,9,8,... mi?
# konum p → blok: p==0→0; p tek ise... p1→3, p2→2, p3→5, p4→4 → blok(p) = p+1 if p tek else p-1 (p>=1)
tahmin = [0, 1, 2, 3]
for p in range(1, 64):
    blok = (p + 1) if (p % 2 == 1) else (p - 1)
    tahmin.extend([4 * blok + k for k in range(4)])
uyum = sum(1 for a, b in zip(perm3, tahmin) if a == b)
print(f"\nörtüşme tahmin-gerçek (ilk 256 konum): {uyum}/256")
sapma_idx = [i for i, (a, b) in enumerate(zip(perm3, tahmin)) if a != b]
print(f"örtüşmeyen konumlar: {sapma_idx[:40]}")
for i in sapma_idx[:20]:
    print(f"  konum {i}: gerçek T-idx={perm3[i]}, tahmin={tahmin[i]}, değer=0x{vals1[i]:08x}, "
          f"tahmin-değer=0x{(T[tahmin[i]] ^ K3) if tahmin[i] is not None else 0:08x}")

print()
print("=" * 76)
print("TEST 4 — MOB .retard1 TÜM 1024-bayt blok SBOX taraması (kaç SBOX, kaç sağlam)")
print("=" * 76)
pe = pefile.PE(MOB); data = open(MOB, 'rb').read()
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.retard1':
        base_off = s.PointerToRawData
        base_rva = s.VirtualAddress
        uzun = s.SizeOfRawData
        print(f".retard1: RVA 0x{base_rva:x}, dosya 0x{base_off:x}, {uzun:,} bayt")
saglam, bozuk, aday = 0, 0, []
for off in range(base_off, base_off + uzun - 1024, 1024):
    blok = struct.unpack_from('<256I', data, off)
    histo = Counter()
    for v in blok:
        for j in range(256):
            histo[v ^ T[j]] += 1
    K, c = histo.most_common(1)[0]
    if c >= 250:
        saglam += 1
    elif c >= 100:
        bozuk += 1
        aday.append((hex(0x10000000 + base_rva + (off - base_off)), c, hex(K)))
print(f"SBOX-vari blok (>=250/256): {saglam}, kısmi (100-249): {bozuk}")
for a in aday[:20]:
    print(f"  KISMİ: @RVA {a[0]} eşleşme={a[1]}/256 K={a[2]}")
