#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1c: TERMİNAL TABLO ÇÖZÜMÜ — VA 0x10bf9800..0x10c00320 (26KB+).
Bulgunun takibi: son isim (SetProcessDPIAware @0x10bf96c6) ile bölüm sonu
arasındaki 0x52-zengin yapı. Kayıt formatı + alan anlamları + isim tablosuna
bağlantı. Bu tablo muhtemelen isim-envanterinin İNDİS/manifest yapısı.
"""
import struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

def off2va(o):
    return BASE + r1_rva + (o - r1_off)

def va2off(va):
    return r1_off + (va - BASE - r1_rva)

TABLO_VA0, TABLO_VA1 = 0x10bf9800, 0x10c00320   # vsize sonuna kadar
t0, t1 = va2off(TABLO_VA0), va2off(TABLO_VA1)
bolge = data[t0:t1]
print(f"tablo: VA {TABLO_VA0:#x}-{TABLO_VA1:#x} · {len(bolge)} bayt")

# ---- 1) period analizi (robust) ----
en_iyi = []
for p in range(2, 33):
    esit = sum(1 for i in range(len(bolge) - p) if bolge[i] == bolge[i + p])
    en_iyi.append((esit / (len(bolge) - p), p))
en_iyi.sort(reverse=True)
print("otokorelasyon:", [(f"{o:.3f}", p) for o, p in en_iyi[:6]])

# ---- 2) tablo BAŞI ham baytlar (0x10bf9800) ----
print("\ntablo başı (ilk 128 bayt):")
for i in range(0, 128, 32):
    va = TABLO_VA0 + i
    satir = bolge[i:i+32]
    hexs = ' '.join(f'{b:02x}' for b in satir)
    print(f"  {va:#x}: {hexs}")

# ---- 3) son isim ile tablo arası ----
print("\nson-isim sonrası bölge (0x10bf96d7..0x10bf9800):")
ara = data[va2off(0x10bf96d7):t0]
print(f"  {len(ara)} bayt · sıfır oranı {ara.count(0)/len(ara):.0%}")
print("  ilk 96 bayt:", ara[:96].hex(' '))

# ---- 4) hizalı dword analizi: VA aralıklarına düşen değerler ----
print("\nhizalı u32 değer sınıfları:")
u32 = list(struct.unpack(f'<{len(bolge)//4}I', bolge[:len(bolge)//4*4]))
isim_va = [0x1055068b, 0x10bf96c6]  # isim bölgesi sınır
retard0 = [0x10154000, 0x1054fe0d]
sinif = Counter()
ornek = {}
for v in u32:
    if isim_va[0] <= v <= isim_va[1]:
        k = 'isim-bölgesi VA'
    elif retard0[0] <= v <= retard0[1]:
        k = '.retard0 VA'
    elif 0x10001000 <= v < 0x1010b000:
        k = '.text VA'
    elif v == 0:
        k = 'sıfır'
    elif v < 0x10000:
        k = 'küçük (<64K)'
    else:
        k = 'diğer'
    sinif[k] += 1
    ornek.setdefault(k, []).append(hex(v))
for k, n in sinif.most_common():
    print(f"  {k:18s}: {n:5d}  örnek: {ornek[k][:6]}")

# ---- 5) kayıt hipotezi testleri ----
print("\nkayıt hipotezleri (ilk 40 kayıt örnekleri):")
# H-12: 12 bayt kayıt
print("  12-bayt kayıtlar (u32×3), ilk 8:")
for i in range(8):
    r = bolge[i*12:(i+1)*12]
    print(f"    {TABLO_VA0 + i*12:#x}: " + ' '.join(f'{b:02x}' for b in r),
          ' →', [hex(x) for x in struct.unpack('<3I', r)])
# H-8: 8 bayt kayıt
print("  8-bayt kayıtlar (u32×2), ilk 8:")
for i in range(8):
    r = bolge[i*8:(i+1)*8]
    print(f"    {TABLO_VA0 + i*8:#x}: " + ' '.join(f'{b:02x}' for b in r),
          ' →', [hex(x) for x in struct.unpack('<2I', r)])

# ---- 6) 0x52 konum dağılımı: hangi bayt ofsetlerinde ----
print("\n0x52 baytının kayıt içi konumu (mod 4 / mod 6 / mod 8 / mod 12):")
for m in (4, 6, 8, 12):
    konum = Counter(i % m for i, b in enumerate(bolge[:12288]) if b == 0x52)
    print(f"  mod {m:2d}: {dict(konum.most_common(6))}")

# ---- 7) tablo VA'ları isim tablosuna işaret ediyor mu? ----
# isim VA kümesi (521 kayıt)
import json
isim_set = set()
for satir in open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt'):
    if satir.startswith('0x'):
        isim_set.add(int(satir.split()[0], 16))
print(f"\nisim VA kümesi: {len(isim_set)} kayıt")
isabet = sum(1 for v in u32 if v in isim_set)
print(f"hizalı u32'de isim-VA isabeti: {isabet}")
# hizasız tarama
isabet2 = 0
for i in range(len(bolge) - 4):
    v = struct.unpack_from('<I', bolge, i)[0]
    if v in isim_set:
        isabet2 += 1
print(f"hizasız u32 taramasında isim-VA isabeti: {isabet2}")
