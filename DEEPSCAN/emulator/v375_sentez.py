#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-8: mtam6 mega-veri sentezi — kontrol zincirinin TAM veri akışı.

Kaynaklar: mtam6_eips_log.json (19 EIP × yazmaçlar), mtam6 VADDLOG (tam zincir),
metin2-mobware-v3.dll (blob/E-dizisi), mseg/mepi (segment CRC'leri).
"""
import json, struct, re
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V = '/home/z/my-project/work/v375'
V374 = '/home/z/my-project/work/v374'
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

C = 0x18ac6eeb
def F1(v, k):   # X1 sitesi dönüşümü
    a = (v ^ k) & M
    a = rol(a, 1); a = bswap(a); a = rol(a, 3); a = bswap(a); a = ror(a, 1)
    return (a + C) & M
def F1inv(x):
    a = (x - C) & M
    a = rol(a, 1); a = bswap(a); a = ror(a, 3); a = bswap(a); a = ror(a, 1)
    return a

E = [img_dword(0x106CF710 + 4 * i) for i in range(64)]

# ---- EIPS kayıtlarını yükle ----
recs = json.load(open(f'{V}/mtam6_eips_log.json'))
print(f"EIPS kayıtları: {len(recs)}")
# format: (insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP)
from collections import defaultdict
per_eip = defaultdict(list)
for r in recs:
    per_eip[r[1]].append(r)

FETCH = {0x10be1192: 'X1-fetch', 0x105b8810: 'X2-fetch', 0x107352e4: 'X3-fetch',
         0x10741c42: 'X4-fetch', 0x10b66d03: 'X5-fetch'}
VADD = {0x1055129c: 'vAdd-a', 0x10b8f6bb: 'vAdd-b', 0x1076243e: 'vAdd-c', 0x1056fc23: 'vAdd-d'}

print("\n=== 1) X-FETCH BAĞLAMLARI (ilk tetiklenmeler, #123.21M-123.22M) ===")
fetches = []
for eip, ad in FETCH.items():
    if eip not in per_eip: continue
    # pencere başındaki ilk kayıtlar (kontrol fazı)
    early = [r for r in per_eip[eip] if r[0] < 123_225_000][:3]
    for r in early:
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        V_addr = EBP
        if 0x10000000 <= EBP < 0x11000000:
            V_val = img_dword(EBP); kaynak = f'İMAJ(blob) @0x{EBP:08x}'
        elif 0x2f6000 <= EBP < 0x2f8000:
            V_val = None; kaynak = f'YIĞIN slot @0x{EBP:08x} (değer yazma halkasından)'
        else:
            V_val = None; kaynak = f'BİLİNMEYEN @0x{EBP:08x}'
        print(f"  {ad} #{insn:,}: EBP=0x{EBP:08x} EBX(key)=0x{EBX:08x} EDI=0x{EDI:08x} ESI=0x{ESI:08x} — {kaynak} V={V_val and hex(V_val)}")
        fetches.append((ad, insn, EBP, EBX, V_val))

print("\n=== 2) CHECK vAdd'LARI (EDX=E[i], EAX=X_i) ===")
for eip, ad in VADD.items():
    if eip not in per_eip: continue
    early = [r for r in per_eip[eip] if r[0] < 123_225_000][:4]
    for r in early:
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        print(f"  {ad} #{insn:,}: EDX=0x{EDX:08x} EAX=0x{EAX:08x} EBX=0x{EBX:08x} ESI=0x{ESI:08x}")

print("\n=== 3) İKİNCİ HASH (setup @0x105fddf4: EAX=uzunluk, ECX=veri; final @0x1060b356: EDX=raw) ===")
for r in per_eip.get(0x105fddf4, [])[:6]:
    insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    print(f"  setup #{insn:,}: EAX(len)=0x{EAX:x}({EAX}) ECX(ptr)=0x{ECX:08x} EDX=0x{EDX:08x} EDI=0x{EDI:08x}")
for r in per_eip.get(0x10bca98a, [])[:6]:
    insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    print(f"  len-load #{insn:,}: EAX=0x{EAX:08x} ECX=0x{ECX:08x} EDI=0x{EDI:08x}")
for r in per_eip.get(0x1060b356, [])[:6]:
    insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    print(f"  FİNAL #{insn:,}: EDX(rawCRC2)=0x{EDX:08x} → final=0x{(EDX^M):08x} ECX=0x{ECX:08x} EDI=0x{EDI:08x} EBX=0x{EBX:08x}")

print("\n=== 4) VERDICT (cmp @0x1077055c: ECX=karşılaştırılan) ===")
for r in per_eip.get(0x1077055c, [])[:8]:
    insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    print(f"  verdict #{insn:,}: ECX(cmp-değeri)=0x{ECX:08x} sabit=0x5c454bb9 eşit={ECX==0x5c454bb9} EBX=0x{EBX:08x}")

print("\n=== 5) TSC DEPOLARI (0x1076bc3e/0x106df3c6: EDX=TSC_hi, EAX=TSC_lo) ===")
for site in (0x1076bc3e, 0x106df3c6):
    for r in per_eip.get(site, [])[:8]:
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        print(f"  0x{site:08x} #{insn:,}: TSC=0x{EDX:08x}_{EAX:08x} EDI=0x{EDI:08x} ESI=0x{ESI:08x}")

print("\n=== 6) PING-PONG (0x10bb70ac / 0x1077af2f) ===")
for site in (0x10bb70ac, 0x1077af2f):
    for r in per_eip.get(site, [])[:6]:
        insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
        print(f"  0x{site:08x} #{insn:,}: EAX=0x{EAX:08x} ECX=0x{ECX:08x} EDX=0x{EDX:08x} EBX=0x{EBX:08x}")

print("\n=== 7) EPILOG (0x106141e0, ilk 3 + son 2) ===")
eps = per_eip.get(0x106141e0, [])
for r in eps[:3] + eps[-2:]:
    insn, _, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = r
    print(f"  epilog #{insn:,}: ECX(raw)=0x{ECX:08x} EAX(end)=0x{EAX:08x}")
