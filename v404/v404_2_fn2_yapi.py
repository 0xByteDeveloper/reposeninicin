#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-2: fn2 (0x106e4c96) senaryolarının İMAJ YAZMALARI — yapı çözümleme.
v403d'de fn2/fn2-eax-edi senaryoları 0x106e4c6e-0x106e4c9e bölgesine 12'şer
dword yazdı (2 dalga). Değerler: 0x46, self-pointer, user32.dll ptr (0x1058d892),
hash2 (0x28381adf), δ (0xf36f0eea), yığın ptr (0x2f7218), 0x6cce46ee/0xce46ee68...
Bu yapı ne? (bağlam-kayıt? linked-list düğümü? TEB-benzeri?)
Ayrıca: fn1'in LoadLibraryA çağrı dizisi ve 0x2f6f54 isim-tamponu analizi.
"""
import json
import struct

WORK = '/home/z/my-project/work'

# ---- 1) imaj yazmalarını logdan çıkar (v403d) ----
print("=== 1) v403d İMAJ YAZMALARI (0x106e4c bölgesi) — ham sıra ===")
yazmalar = []
for line in open(f'{WORK}/v378/log/v403d.log'):
    if '#128,' not in line or 'sz=4' not in line:
        continue
    parts = line.strip().split()
    try:
        insn = int(parts[0].lstrip('#').replace(',', ''))
        addr = int(parts[1], 16)
        val = int(parts[3].split('=')[1], 16)
        eip = int(parts[5].split('=')[1], 16)
    except (IndexError, ValueError):
        continue
    if 0x106e4c60 <= addr <= 0x106e4ca0:
        yazmalar.append((insn, addr, val, eip))
print(f"{len(yazmalar)} yazma")
for (n, a, v, e) in yazmalar:
    print(f"  #{n:,}  [0x{a:08x}] = 0x{v:08x}  (yazar 0x{e:08x})")

# ---- 2) yapı yorumu: dalga-1 (fn2) vs dalga-2 (fn2-eax-edi) ----
print("\n=== 2) YAPI YORUMU ===")
d1 = [(a, v) for (n, a, v, e) in yazmalar if n < 128_180_000]
d2 = [(a, v) for (n, a, v, e) in yazmalar if n >= 128_180_000]
for ad, dalga in (('fn2 (dalga-1)', d1), ('fn2-eax-edi (dalga-2)', d2)):
    print(f"  {ad}: {len(dalga)} dword")
    base = min(a for a, v in dalga) if dalga else 0
    for a, v in sorted(dalga):
        ofset = a - base
        yorum = ''
        if v == 0x1058d892:
            yorum = ' ← user32.dll (isim-envanteri!)'
        elif v == 0x28381adf:
            yorum = ' ← hash2 (el-sıkışma EDX değeri!)'
        elif v == 0xf36f0eea:
            yorum = ' ← δ (el-sıkışma ECX değeri!)'
        elif 0x2f6000 <= v < 0x2f8000:
            yorum = ' ← VM yığını işaretçisi'
        elif 0x10000000 <= v < 0x10c03000:
            yorum = ' ← imaj-içi adres'
        elif v == 0x46:
            yorum = ' ← 70 (=0x46; frame boyutu 0x44+? / API arg sayısı?)'
        print(f"    +0x{ofset:02x} [0x{a:08x}] = 0x{v:08x}{yorum}")

# ---- 3) 0x106e4c96 çevresinin dosya içeriği (yapı öncesi hali) ----
print("\n=== 3) [0x106e4c60, 0x106e4cb0) DOSYA BAYTLARI ===")
PACKED = open(f'{WORK}/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000
def rva2off(rva):
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None
off = rva2off(0x6e4c60)
print('  ', PACKED[off:off+0x50].hex())

# ---- 4) fn1 LoadLibraryA çağrılarının yığın içeriği karşılaştırması ----
print("\n=== 4) fn1 LoadLibraryA ÇAĞRI YIĞINLARI (senaryo farkları) ===")
api = json.load(open(f'{WORK}/v378/v403d_api_insn.json'))
ll = [r for r in api if r[1] == 'LoadLibraryA']
for r in ll:
    n, fname, d, args = r
    print(f"  #{n:,}: yığın {[hex(a) for a in args]}")
# 4. dword (derinlik) senaryoya göre değişiyor mu?
print("  (3. yığın slotu = hesap — senaryoya göre değişir)")

# ---- 5) el-sıkışma sözleşmesiyle karşılaştırma ----
print("\n=== 5) EL-SIKIŞMA SÖZLEŞMESİ (referans) ===")
hr = json.load(open(f'{WORK}/v378/v403d_host_rapor.json'))
print(f"  EAX=0x0 EBX=0x8ab6b572 ECX=0xf36f0eea(δ) EDX=0x28381adf(hash2)")
print(f"  ESI=0x10615b63(verdict w-slot) EDI=0x2f7104(iş-listesi)")
print(f"  yığın: [ESP]=0x0, [ESP+4]=0x1058d892(user32.dll!), ...")
print("  → fn2'nin yazdığı yapı = el-sıkışma BAĞLAMININ kopyası!")
print("    (user32.dll + hash2 + δ + yığın ptr — hepsi sözleşmede var)")
