#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1b: RETARD1 TERMİNAL YAPISI — dump-sonu 960 bayt + dosya-sonu bölgesi.
Bulgu: her iki bölgede de 0x52 baskın bayt, ~4-6 baytlık period. Bu bölge
şifreli akış DEĞİL, yapısal tablo. Sorular:
  S1: desen tam olarak nereden başlıyor (son isim girişinden mi)?
  S2: kayıt boyutu kaç bayt (4/6/12)? Alanları ne?
  S3: değerler neye işaret ediyor (RVA/delta/indeks)?
  S4: aynı desen .retard0'da / SING .UzA2'de de var mı (aile imzası)?
"""
import struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress
    if nm == '.retard0':
        r0_off, r0_sz, r0_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

SON_ISIM_VA = 0x10bf96c6   # SetProcessDPIAware (son çözülen isim)
BASE = 0x10000000

def va2off_r1(va):
    return r1_off + (va - BASE - r1_rva)

# ---- S1: desenin geriye uzanışı — 4 bayt başına 0x52 oranı profili ----
print("=== S1: 0x52 yoğunluğu profili (bölge sonundan geriye 8KB) ===")
bitis = r1_off + r1_sz
for blok in range(16):
    bas = bitis - (blok + 1) * 512
    parca = data[bas:bas + 512]
    n52 = parca.count(0x52)
    va = BASE + r1_rva + (bas - r1_off)
    print(f"  VA {va:#x}: 0x52×{n52:3d}/512  ({'YAPI' if n52 > 40 else 'akış'})")
    if n52 <= 40 and blok > 0:
        pass

# ---- S2: kayıt yapısı — hizalı u16/u32 dizilimi ----
print("\n=== S2: terminal bölge kayıt analizi ===")
# deseni tam bölge: son 'yapı' bloklarını birleştir
# önce kesin başlangıç: geriye 0.52 oranı > %8 olan ilk nokta
baslangic = None
for geri in range(0, 0x8000, 16):
    bas = bitis - geri - 64
    parca = data[bas:bas + 64]
    if parca.count(0x52) < 6:   # %9 eşiğin altı
        baslangic = bitis - geri
        break
if baslangic is None:
    baslangic = bitis - 0x8000
uzunluk = bitis - baslangic
va0 = BASE + r1_rva + (baslangic - r1_off)
print(f"yapı başlangıcı: dosya {baslangic:#x} = VA {va0:#x} · uzunluk {uzunluk} bayt")
print(f"son isim girişine mesafe: {va0 - SON_ISIM_VA} bayt")

bolge = data[baslangic:bitis]
# period analizi: her olası p için, bayt[i]==bayt[i+p] oranı
en_iyi = []
for p in range(2, 25):
    esit = sum(1 for i in range(len(bolge) - p) if bolge[i] == bolge[i + p])
    en_iyi.append((esit / (len(bolge) - p), p))
en_iyi.sort(reverse=True)
print("en yüksek otokorelasyon periodları:", [(f"{o:.2f}", p) for o, p in en_iyi[:5]])

# u16 dizilimi — ilk 64 kelime
w = list(struct.unpack(f'<{len(bolge)//2}H', bolge[:len(bolge)//2*2]))
print("\nilk 72 u16:")
for i in range(0, 72, 12):
    print("  ", [hex(x) for x in w[i:i+12]])

# ---- S3: değer anlamı ----
print("\n=== S3: 0x52XX değerlerinin anlamı ===")
degerler = Counter(x for x in w if (x >> 8) == 0x52)
print("0x52XX dağılımı (ilk 12):", [(hex(k), v) for k, v in degerler.most_common(12)])
# 0x52BE = 21182 — isim tablosu girişleri arasında 21182'ye eşit şeyler var mı?
# belki delta: ardışık isim VA farkları 21182 civarı mı?
# ya da bu değerler RVA-ın bir kısmı: 0x52BE + 0x10550000 = ?
print("0x52BE + 0x10550000 =", hex(0x10550000 + 0x52BE))
print("0x52BE + 0x10000000 =", hex(0x10000000 + 0x52BE))
# u32 olarak dene
u32 = list(struct.unpack(f'<{len(bolge)//4}I', bolge[:len(bolge)//4*4]))
c32 = Counter(u32)
print("en sık u32:", [(hex(k), v) for k, v in c32.most_common(8)])

# ---- S4: aile imzası — .retard0 sonu ve SING .UzA2 sonu ----
print("\n=== S4: aynı desen başka yerde var mı? ===")
for etiket, (off, sz) in {'MOB .retard0 son 2KB': (r0_off, r0_sz),
                          'MOB .retard1 son 960': (bitis-960, 960)}.items():
    parca = data[off + sz - min(sz, 2048):off + sz] if 'retard0' in etiket else data[off:off+sz]
    print(f"  {etiket}: 0x52×{parca.count(0x52)}/{len(parca)}")

sd = open(SING, 'rb').read()
spe = pefile.PE(SING)
for s in spe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm in ('.UzA2', '.UzA1', '.UzA0'):
        parca = sd[s.PointerToRawData + s.SizeOfRawData - 2048:
                   s.PointerToRawData + s.SizeOfRawData]
        print(f"  SING {nm} son 2KB: 0x52×{parca.count(0x52)}/2048 · 0xBE×{parca.count(0xBE)}")

# MOB .retard1 içinde başka 0x52-zengin bölge var mı (1KB blok taraması)
print("\n  MOB .retard1 0x52-blok haritası (1KB blok, >100 olanlar):")
bloklar = []
for i in range(r1_off, r1_off + r1_sz - 1024, 1024):
    n = data[i:i+1024].count(0x52)
    if n > 100:
        va = BASE + r1_rva + (i - r1_off)
        bloklar.append((hex(va), n))
print("   ", bloklar if bloklar else "yok — desen yalnız terminalde")
