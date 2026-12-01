#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-D: Segment-beklenen hash eşleştirmesi → BOZUK SEGMENTLERİN TESPİTİ.

Bilinen:
  - 197 segment, rawCRC = zlib.crc32(dosya baytları) — 197/197 emulator ile aynı
  - final_j = not(rawCRC_j)
  - E-tablo-1 @0x6cf710: ilk 60 giriş SBOX-vari (K3=0xd3406c50), 60+ = ?
Hipotez: E-tablosunun bir bölümü segment-beklenen hash'leri içeriyor.
Eşleşme: -E[i] == final_j → segment j DOĞRU (design: H+E=0).
Eşleşmeyen segmentler = çatlak adayları → CRC tersine çevirme ile kurtarma.
"""
import struct, json
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
M = 0xFFFFFFFF
pe = pefile.PE(MOB); data = open(MOB, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            o = s.PointerToRawData + (rva - s.VirtualAddress)
            if o < s.PointerToRawData + s.SizeOfRawData:
                return o
    return None

def crc_table():
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (0xEDB88320 ^ (c >> 1)) if (c & 1) else (c >> 1)
        tbl.append(c)
    return tbl
T = crc_table(); Tset = {v: i for i, v in enumerate(T)}

E = list(struct.unpack_from('<512I', data, rva2off(0x6CF710)))
kt = json.load(open('/home/z/my-project/work/v375/kontrol_tablosu.json'))
segs = kt['segments']
print(f"segment: {len(segs)}, E: {len(E)}")

# 1) -E[i] == final_j çapraz eşleşme
final2seg = {}
for s in segs:
    final2seg.setdefault(int(s['final'], 16), []).append(s['idx'])
raw2seg = {}
for s in segs:
    raw2seg.setdefault(int(s['raw'], 16), []).append(s['idx'])

eslesen_seg, eslesmeyen_seg = set(), []
for i in range(512):
    neg = (-E[i]) & M
    for j in final2seg.get(neg, []):
        eslesen_seg.add(j)
print(f"\n[1] -E[i] == final_j eşleşen segment: {len(eslesen_seg)}/197")
print(f"    eşleşen idx: {sorted(eslesen_seg)[:40]}")
eslesmeyen = [s['idx'] for s in segs if s['idx'] not in eslesen_seg]
print(f"    EŞLEŞMEYEN (bozuk aday): {eslesmeyen[:60]}")

# alternatif: E[i] == final_j (işaretsiz)
eslesen2 = set()
for i in range(512):
    for j in final2seg.get(E[i], []):
        eslesen2.add(j)
print(f"\n[2] E[i] == final_j eşleşen: {len(eslesen2)}/197 (idx: {sorted(eslesen2)[:20]})")
# alternatif: -E[i] == raw_j
eslesen3 = set()
for i in range(512):
    for j in raw2seg.get((-E[i]) & M, []):
        eslesen3.add(j)
print(f"[3] -E[i] == raw_j eşleşen: {len(eslesen3)}/197")

# 4) E-tablo 60+ girişlerinin doğası: SBOX-vari mi, segment-final mi?
K3 = 0xd3406c50
print("\n[4] E[60..511] analizi:")
for bas in range(60, 300, 40):
    parca = E[bas:bas+40]
    sbox_olan = sum(1 for v in parca if (v ^ K3) in Tset)
    finaller = sum(1 for v in parca if v in final2seg or ((-v) & M) in final2seg)
    print(f"  E[{bas}-{bas+39}]: SBOX-vari={sbox_olan}/40, segment-final-vari={finaller}/40")

# 5) belki beklenen değerler başka tabloda: E-tablo-2 bölgesi 0x6d1ee0+84*4 sonrası
print("\n[5] 0x6d1ee0+336 (0x6d2030) sonrası 128 dword — segment final eşleşmesi:")
vals2 = list(struct.unpack_from('<128I', data, rva2off(0x6D1EE0 + 84*4)))
finaller2 = sum(1 for v in vals2 if v in final2seg or ((-v) & M) in final2seg)
print(f"  eşleşen: {finaller2}/128")
print(f"  ilk 16: {[f'{v:08x}' for v in vals2[:16]]}")

# 6) TÜM .retard1'i segment-final değerleri için tara (-E formunda)
print("\n[6] Tüm dosyada segment final'lerinin geçtiği konumlar (beklenen-tablo avı):")
ara = set()
for s in segs[:8]:
    ara.add((-int(s['final'], 16)) & M)
    ara.add(int(s['final'], 16))
konumlar = {}
for hedef in ara:
    b = struct.pack('<I', hedef)
    i = data.find(b)
    while i != -1:
        for s2 in pe.sections:
            if s2.PointerToRawData <= i < s2.PointerToRawData + s2.SizeOfRawData:
                va = 0x10000000 + s2.VirtualAddress + (i - s2.PointerToRawData)
                konumlar.setdefault(f"{hedef:08x}", []).append(hex(va))
                break
        i = data.find(b, i + 1)
for k, v in list(konumlar.items())[:16]:
    print(f"  0x{k}: {v[:6]}")
