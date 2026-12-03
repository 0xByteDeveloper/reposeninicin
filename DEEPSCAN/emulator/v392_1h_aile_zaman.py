#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1h: TERMİNAL TABLO AİLE TESTİ + ZAMAN DAMGASI HİPOTEZİ.
B alanı 0x52BExxxx = Aralık 2013 UNIX zaman damgası olabilir.
KESİN TEST: SING'in terminal tablosundaki sabit:
  - 0x52BE ise → aile etiketi (yapısal tag)
  - farklıysa (ör. 0x58BE) → zaman damgası (yapım anına bağlı)
Ayrıca: B monotonluğu, PE TimeDateStamp karşılaştırması, A alan dağılımı.
"""
import struct, datetime
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'
BASE = 0x10000000

for yol, ad in ((MOB, 'MOB'), (SING, 'SING')):
    pe = pefile.PE(yol)
    print(f"{ad} PE TimeDateStamp: {datetime.datetime.utcfromtimestamp(pe.FILE_HEADER.TimeDateStamp)} "
          f"({pe.FILE_HEADER.TimeDateStamp:#x})")

print()

def terminal_bul(yol, ad):
    """bölüm sonlarından geriye 12-period'lu yapıyı bul"""
    data = open(yol, 'rb').read()
    pe = pefile.PE(yol)
    sonuc = {}
    for s in pe.sections:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        if 'retard' in nm or 'UzA' in nm:
            blok = data[s.PointerToRawData + s.SizeOfRawData - 65536:
                        s.PointerToRawData + s.SizeOfRawData]
            en_iyi = None
            for p in (12, 24, 6):
                esit = sum(1 for i in range(len(blok) - p) if blok[i] == blok[i + p])
                oran = esit / (len(blok) - p)
                if p == 12 and (en_iyi is None or oran > en_iyi[0]):
                    en_iyi = (oran, p)
            if en_iyi and en_iyi[0] > 0.05:
                sonuc[nm] = (s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress, en_iyi[0])
                print(f"{ad} {nm}: 12-period otokorelasyon={en_iyi[0]:.3f} ✓")
            else:
                # yine de baskın bayt kontrolü
                c = Counter(blok)
                print(f"{ad} {nm}: 12-period zayıf · son-64KB baskın baytlar: {c.most_common(4)}")
    return sonuc

mob_tablo = terminal_bul(MOB, 'MOB')
sing_tablo = terminal_bul(SING, 'SING')

# ---- MOB terminal tablo: B monotonluği + zaman damgası yorumu ----
print("\n=== MOB B-ALAN ANALİZİ ===")
data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress
B0 = 0x10bf9709   # align2 başlangıcı
off0 = r1_off + (B0 - BASE - r1_rva)
bolge = data[off0:off0 + (0x10c00320 - B0)]
n = len(bolge) // 12
Bs, As, Cs = [], [], []
for i in range(n):
    r = bolge[i*12:(i+1)*12]
    if r[0] != 0x52 or r[3] != 0xBE or r[4] != 0x52:
        continue
    # B = bytes 1-4 LE
    B = struct.unpack('<I', r[1:5])[0]
    # A = bytes 9-12 (kayıt sonu + sonraki b0)
    nxt = bolge[(i+1)*12] if (i+1)*12 < len(bolge) else 0
    A = r[9] | r[10] << 8 | r[11] << 16 | nxt << 24
    # C = bytes 5-8
    C = struct.unpack('<I', r[5:9])[0]
    As.append(A); Bs.append(B); Cs.append(C)
print(f"temiz kayıt: {len(Bs)}")

# B zaman damgası yorumu
print("\nB ilk 10 (zaman damgası olarak):")
for b in Bs[:10]:
    try:
        print(f"  {b:#010x} = {b} = {datetime.datetime.utcfromtimestamp(b)}")
    except (OSError, OverflowError, ValueError):
        print(f"  {b:#010x} = {b} (zaman dışı)")
print("B son 5:")
for b in Bs[-5:]:
    try:
        print(f"  {b:#010x} = {datetime.datetime.utcfromtimestamp(b)}")
    except (OSError, OverflowError, ValueError):
        print(f"  {b:#010x} = {b} (zaman dışı)")

# monotonluk
artan = sum(1 for i in range(len(Bs)-1) if Bs[i+1] > Bs[i])
azalan = sum(1 for i in range(len(Bs)-1) if Bs[i+1] < Bs[i])
print(f"\nB monotonluk: artan {artan} · azalan {azalan} / {len(Bs)-1}")
print(f"B min={min(Bs):#x} max={max(Bs):#x}")
print(f"B aralığı (sn): {max(Bs)-min(Bs)} = {(max(Bs)-min(Bs))/3600:.1f} saat")

# A dağılımı
print(f"\nA: min={min(As):#x} max={max(As):#x}")
a_ust = Counter(a >> 24 for a in As)
print(f"A üst bayt: {[(hex(k), v) for k, v in a_ust.most_common(5)]}")
a_zaman = [a for a in As if 1200000000 < a < 1800000000]
print(f"A'ların zaman damgası-aralığında olanı: {len(a_zaman)}/{len(As)}")
if a_zaman:
    print(f"  A zaman aralığı: {datetime.datetime.utcfromtimestamp(min(a_zaman))} .. "
          f"{datetime.datetime.utcfromtimestamp(max(a_zaman))}")

# ---- SING terminal tablo sabiti ----
if sing_tablo:
    print("\n=== SING TERMİNAL SABİTİ ===")
    for nm, (o, z, rv, oran) in sing_tablo.items():
        sd = open(SING, 'rb').read()
        # son 32KB'de 12-period hizası bul: en baskın (pos, bayt) çiftleri
        parca = sd[o + z - 32768:o + z]
        for faz in range(12):
            c = Counter(parca[i] for i in range(faz, len(parca), 12))
            deger, adet = c.most_common(1)[0]
            if adet > len(parca) // 12 * 0.3:
                print(f"  {nm} faz {faz}: baskın {deger:#04x} ×{adet} ({adet/(len(parca)//12):.0%})")
