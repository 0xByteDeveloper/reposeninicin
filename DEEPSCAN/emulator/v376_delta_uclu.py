#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-B: ÜÇ masada kesin delta hesabı + E-tablo SBOX yapı testi.

Bulgular (V376-A'dan):
  MOB tur-1: E-tablo @0x106cf710 (hizalı), 6 çeki #123.216-123.220M
  MOB tur-2: E-tablo @0x106d1eea (hizasız, ofset+2), çeki #127.466M+
  SING tur-1: E-tablo @0x107284aa (hizasız, ofset+2), çeki #135.462M+ (sepi.log)
Çeki semantiği: delta_i = E[i] + H_i  (H ≈ ~E + küçük → delta küçük)
Soru: deltalar tasarım mı, çatlak hasarı mı? → SBOX yapı testi + çapraz DLL.
"""
import re, struct, json
from collections import Counter
import pefile

M = 0xFFFFFFFF
MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SING = '/home/z/my-project/work/binaries/Singularity_final.dll'

def pe_of(path):
    pe = pefile.PE(path); data = open(path, 'rb').read()
    def rva2off(rva):
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                o = s.PointerToRawData + (rva - s.VirtualAddress)
                if o < s.PointerToRawData + s.SizeOfRawData:
                    return o
        return None
    return pe, data, rva2off

# standart CRC-32 tablosu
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

def sgn(x):
    return x - (1 << 32) if x > 0x7FFFFFFF else x

def cekileri_ayrıştır(logpath, esik=None):
    recs = []
    for line in open(logpath):
        m = re.match(r'\[V374-VADDLOG\] #([\d,]+) (0x[0-9a-f]+): add ([a-z]+, [a-z]+) EDX=(0x[0-9a-f]+) EAX=(0x[0-9a-f]+) \[esi\]=(0x[0-9a-f]+) \[esi\+4\]=(0x[0-9a-f]+) esi=(0x[0-9a-f]+)', line)
        if m:
            g = m.groups()
            recs.append((int(g[0].replace(',', '')), int(g[1], 16), g[2],
                         int(g[3], 16), int(g[4], 16), int(g[5], 16), int(g[6], 16), int(g[7], 16)))
    return recs

print("=" * 78)
print("BÖLÜM 1 — E-tablolarının SBOX yapı testi (T[256] standart CRC-32)")
print("=" * 78)
for name, path, rva, n in (('MOB tablo-1', MOB, 0x6CF710, 256),
                            ('MOB tablo-2 bölge', MOB, 0x6D1EE0, 64),
                            ('SING tablo-1 bölge', SING, 0x7284A0, 64)):
    pe, data, rva2off = pe_of(path)
    off = rva2off(rva)
    vals = list(struct.unpack_from(f'<{n}I', data, off))
    # en iyi K: her değer için K=v^T[j] histogramı
    histo = Counter()
    for v in vals:
        for j in range(256):
            histo[v ^ T[j]] += 1
    eniyi = histo.most_common(3)
    print(f"\n{name} @RVA 0x{rva:x}: en iyi K adayları (eşleşme sayısı/{n}):")
    for k, c in eniyi:
        print(f"  K=0x{k:08x}: {c}/{n} giriş T[j]^K'ya eşleşiyor")
    K = eniyi[0][0]
    # permütasyon: E[i] -> T-index
    perm = [Tset.get(v ^ K) for v in vals]
    print(f"  perm ilk 32: {perm[:32]}")
    print(f"  perm son 32: {perm[-32:]}")

print()
print("=" * 78)
print("BÖLÜM 2 — Üç çeki turunun kesin deltaları")
print("=" * 78)

# --- MOB mtam6 ---
recs = cekileri_ayrıştır('/home/z/my-project/work/v375/log/mtam6.log')
ayna = [r for r in recs if r[3] == r[5] and r[4] == r[6]]
pe, data, rva2off = pe_of(MOB)

def tablo_degeri(path, rva, idx):
    pe, data, rva2off = pe_of(path)
    off = rva2off(rva + 4 * idx)
    return struct.unpack_from('<I', data, off)[0]

print("\n--- MOB tur-1 (E-tablo 0x6CF710 hizalı; ayna + EDX=E-tablo değeri) ---")
Eset1 = {tablo_degeri(MOB, 0x6CF710, i): i for i in range(64)}
tur1 = []
for insn, eip, ops, EDX, EAX, s0, s1, esi in ayna:
    if Eset1.get(EDX) is not None and 123_200_000 < insn < 124_000_000:
        delta = (EDX + EAX) & M
        tur1.append((insn, eip, Eset1[EDX], EDX, EAX, sgn(delta)))
        print(f"  #{insn:,} @0x{eip:08x} E[{Eset1[EDX]}]: E=0x{EDX:08x} H=0x{EAX:08x} delta={sgn(delta):+d} (0x{delta:08x})")

print("\n--- MOB tur-2 (E-tablo 0x6D1EEA hizasız; ayna kayıtları #127.4M+) ---")
# hizasız tablo: dword@0x6d1eea+4i
def tablo2_degeri(idx):
    off = rva2off(0x6D1EEA + 4 * idx)
    return struct.unpack_from('<I', data, off)[0]
T2set = {tablo2_degeri(i): i for i in range(64)}
tur2 = []
for insn, eip, ops, EDX, EAX, s0, s1, esi in ayna:
    if T2set.get(EDX) is not None and 127_000_000 < insn < 129_000_000:
        delta = (EDX + EAX) & M
        tur2.append((insn, eip, T2set[EDX], EDX, EAX, sgn(delta)))
        print(f"  #{insn:,} @0x{eip:08x} T2[{T2set[EDX]}]: E=0x{EDX:08x} H=0x{EAX:08x} delta={sgn(delta):+d} (0x{delta:08x})")

# --- SING sepi ---
recs_s = cekileri_ayrıştır('/home/z/my-project/work/v374/log/sepi.log')
ayna_s = [r for r in recs_s if r[3] == r[5] and r[4] == r[6]]
pe_s, data_s, rva2off_s = pe_of(SING)
def tabloS_degeri(idx):
    off = rva2off_s(0x7284AA + 4 * idx)
    return struct.unpack_from('<I', data_s, off)[0]
TSset = {tabloS_degeri(i): i for i in range(64)}
print("\n--- SING tur-1 (E-tablo 0x7284AA hizasız; sepi.log) ---")
turS = []
for insn, eip, ops, EDX, EAX, s0, s1, esi in ayna_s:
    if TSset.get(EDX) is not None:
        delta = (EDX + EAX) & M
        turS.append((insn, eip, TSset[EDX], EDX, EAX, sgn(delta)))
        print(f"  #{insn:,} @0x{eip:08x} ES[{TSset[EDX]}]: E=0x{EDX:08x} H=0x{EAX:08x} delta={sgn(delta):+d} (0x{delta:08x})")

# SING sepi'deki DİĞER vAdd'ler (E-tablo değeri olmayan ayna kayıtları) — bağlam
print("\n--- SING sepi tüm ayna kayıtları (tablo-dışı dahil) ---")
for insn, eip, ops, EDX, EAX, s0, s1, esi in ayna_s:
    delta = (EDX + EAX) & M
    print(f"  #{insn:,} @0x{eip:08x} {ops} EDX=0x{EDX:08x} EAX=0x{EAX:08x} → {sgn(delta):+d}")

print("\n--- ÖZET TABLO ---")
print(f"MOB tur-1 deltaları: {[t[5] for t in tur1]}")
print(f"MOB tur-2 deltaları: {[t[5] for t in tur2]}")
print(f"SING tur-1 deltaları: {[t[5] for t in turS]}")
