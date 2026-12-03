#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1i: SING TERMİNAL TABLOSU — kayıt hizası + alan çözümü + MOB ile yapı
karşılaştırması. MOB'da [0x52][p][p][0xBE][0x52][32-bit serbest][24-bit] + zaman
damgaları bulundu. SING sabitleri farklı (0x70, 0xD1) — aynı yapı mı?
"""
import struct, datetime
from collections import Counter
import pefile

SING = '/home/z/my-project/work/binaries/Singularity_final.dll'
data = open(SING, 'rb').read()
pe = pefile.PE(SING)
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.UzA2':
        o, z, rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

T0, T1 = 0x10bee200, 0x10bf6200
bolge = data[o + (T0 - 0x10000000 - rva): o + (T1 - 0x10000000 - rva)]
print(f"SING terminal: {T0:#x}-{T1:#x} · {len(bolge)} bayt")

# ---- 1) en iyi kayıt fazı (12 deneme) ----
en_iyi = None
for faz in range(12):
    skor = 0
    for pos in range(12):
        c = Counter(bolge[i] for i in range(faz + pos, len(bolge), 12))
        oran = c.most_common(1)[0][1] / (len(bolge) // 12)
        if oran > 0.5:
            skor += oran
    if en_iyi is None or skor > en_iyi[0]:
        en_iyi = (skor, faz)
print(f"en iyi faz: {en_iyi[1]} (skor {en_iyi[0]:.2f})")
faz = en_iyi[1]

# ---- 2) pozisyon histogramları (bu fazla) ----
print("\npozisyon baskınlıkları:")
sabitler = {}
for pos in range(12):
    c = Counter(bolge[i] for i in range(faz + pos, len(bolge), 12))
    deger, adet = c.most_common(1)[0]
    oran = adet / (len(bolge) // 12)
    if oran > 0.5:
        sabitler[pos] = deger
    print(f"  pos {pos:2d}: {deger:#04x} ×{adet} ({oran:.0%})"
          + (f"  ← SABİT" if oran > 0.5 else ""))
print(f"sabit pozisyonlar: {[(p, hex(v)) for p, v in sorted(sabitler.items())]}")

# ---- 3) MOB kayıt düzenine çevir: [tag][p][p][tag][tag][32b serbest][24b] ----
# MOB (align2): b0=0x52, b3=0xBE, b4=0x52 → B-alanı = bytes 1-4 (0x52BExxxx)
# SING sabitlerini MOB düzenine göre yorumla
print("\n=== SING kayıtları (ilk 16, MOB düzeni eşlemesiyle) ===")
n = len(bolge) // 12
ornek = []
for i in range(min(n, 16)):
    r = bolge[i*12 + faz:(i+1)*12 + faz]
    ornek.append(' '.join(f'{b:02x}' for b in r))
    print(f"  {T0 + i*12 + faz:#x}: {ornek[-1]}")

# ---- 4) zaman damgası testi: sabitlerden u32 üret ----
# sabit pozisyonları u32 içinde hizala: ardışık 4 pozisyon p..p+3
print("\n=== ZAMAN DAMGASI ADAYLARI (sabit içeren u32'ler) ===")
for p0 in range(12):
    parca = bytes(bolge[i*12 + faz + p0] for i in range(min(n, 2000)))
    if len(set(parca)) < 3:  # çok tekdüze → sabit alan
        print(f"  pos {p0}-{p0+3}: baytlar tekdüze ({Counter(parca).most_common(2)}) — sabit")

# sabit pozisyonları içeren u32 değerleri topla (tüm hizalama ofsetleri)
print("\nu32 histogramı (faz+hizalı, en sık 6):")
c32 = Counter()
for i in range(n - 1):
    for p0 in range(0, 9):
        v = struct.unpack_from('<I', bolge, i*12 + faz + p0)[0]
        c32[v] += 1
for v, adet in c32.most_common(6):
    ek = ''
    if 1200000000 < v < 1800000000:
        try:
            ek = f" = {datetime.datetime.utcfromtimestamp(v)} UTC"
        except Exception:
            pass
    print(f"  {v:#010x} ×{adet}{ek}")

# ---- 5) MOB ile yapı-kimliği: sabit desen pozisyon aralıkları ----
print("\n=== AİLE KARŞILAŞTIRMASI ===")
print("  MOB sabitleri: b0=0x52, b3=0xBE, b4=0x52 (aralıklar: 0,3,4)")
print(f"  SING sabitleri: {[(p, hex(v)) for p, v in sorted(sabitler.items())]}")
fark = sorted(set(p for p, _ in sabitler.items()))
print(f"  SING sabit pozisyon aralıkları: {fark}")
