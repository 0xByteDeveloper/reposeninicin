#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-A: mtam6 vAdd günlüğünde TAM E-eşleşmeli çeki taraması.

V374 bulgusu: gerçek çeki deseni EDX=H (hesaplanan), EAX=E[i] (beklenen) →
design: H + E[i] = 0. İlk BÜYÜK sapma = crack'in bütünlük zincirindeki
ilk görünür noktası. Ayrıca EDX tarafında E eşleşmesi de taranır.
"""
import re, struct, json
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
M = 0xFFFFFFFF
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            o = s.PointerToRawData + (rva - s.VirtualAddress)
            if o < s.PointerToRawData + s.SizeOfRawData:
                return o
    return None

E = list(struct.unpack_from('<512I', data, rva2off(0x6CF710)))
Eset = {}
for i, v in enumerate(E):
    Eset.setdefault(v, []).append(i)

recs = []
for line in open('/home/z/my-project/work/v375/log/mtam6.log'):
    m = re.match(r'\[V374-VADDLOG\] #([\d,]+) (0x[0-9a-f]+): add ([a-z]+, [a-z]+) EDX=(0x[0-9a-f]+) EAX=(0x[0-9a-f]+) \[esi\]=(0x[0-9a-f]+) \[esi\+4\]=(0x[0-9a-f]+) esi=(0x[0-9a-f]+)', line)
    if m:
        g = m.groups()
        recs.append((int(g[0].replace(',', '')), int(g[1], 16), g[2],
                     int(g[3], 16), int(g[4], 16), int(g[5], 16), int(g[6], 16), int(g[7], 16)))
print(f"vAdd kaydı: {len(recs)}")

# TÜM E-eşleşmeler (EAX veya EDX tarafında)
print("\n=== TÜM E-eşleşmeli vAdd çekileri ===")
ciks = []
for insn, eip, ops, EDX, EAX, s0, s1, esi in recs:
    idxler = Eset.get(EAX) or Eset.get(EDX)
    if not idxler:
        continue
    # EAX tarafındaysa: sum = EDX+EAX (H+E); EDX tarafındaysa: sum = EDX+EAX simetrik
    t = (EDX + EAX) & M
    ts = t - (1 << 32) if t > 0x7FFFFFFF else t
    taraf = 'EAX' if Eset.get(EAX) else 'EDX'
    ciks.append((insn, eip, taraf, Eset.get(EAX) or Eset.get(EDX), EDX, EAX, ts, s0, s1, esi))

print(f"toplam E-eşleşme: {len(ciks)}")
for insn, eip, taraf, idxler, EDX, EAX, ts, s0, s1, esi in ciks:
    isaret = '*** BÜYÜK ***' if abs(ts) >= 100000 else ''
    print(f"  #{insn:,} @0x{eip:08x} [{taraf}=E{idxler[:3]}] EDX=0x{EDX:08x} EAX=0x{EAX:08x} toplam={ts:+d} {isaret}")

# ilk büyük sapma
buyukler = [c for c in ciks if abs(c[6]) >= 100000]
if buyukler:
    c = buyukler[0]
    print(f"\n=== İLK BÜYÜK SAPMA: #{c[0]:,} @0x{c[1]:08x} E{c[3]} toplam={c[6]:+d} ===")
    # önceki/sonraki 5 kayıt (bağlam)
    pos = [i for i, r in enumerate(recs) if r[0] == c[0]][0]
    print("çevre vAdd kayıtları:")
    for r in recs[max(0, pos-4):pos+5]:
        t = (r[3] + r[4]) & M
        ts = t - (1 << 32) if t > 0x7FFFFFFF else t
        print(f"  #{r[0]:,} @0x{r[1]:08x} {r[2]} EDX=0x{r[3]:08x} EAX=0x{r[4]:08x} → {ts:+d}")
else:
    print("\nBÜYÜK sapma yok — tüm E-çekileri küçük toplamlı!")

# Eşik düşür: 1000'den büyükler
print("\n=== |toplam| > 1000 olan çekiler ===")
for insn, eip, taraf, idxler, EDX, EAX, ts, s0, s1, esi in ciks:
    if abs(ts) >= 1000:
        print(f"  #{insn:,} @0x{eip:08x} E{idxler[:3]} toplam={ts:+d}")
