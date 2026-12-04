#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-2: E-TABLOSU ↔ SEGMENT-CRC KARIŞIM TESTİ.
v377b EIPS çekim kayıtlarından: delta_i = E_i + H_i (add edx,eax; MOB delta[0]
= 0xd3406c50 + 0x2cbf9ddc = 2604 ✓ doğrulandı).
HİPOTEZLER:
  H1: H_i = segment CRC'si (süpürme sırasıyla) → delta = E + CRC
  H2: E_i = -CRC_i^design + D_i (beklenen-CRC tablosu, D=tasarım deltası)
  H3: −E_i, ~E_i, E_i^K vs. 197 CRC arasında üyelik testi
"""
import json, struct

MOB = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
BASE = 0x10000000
TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c
Tset = {v: i for i, v in enumerate(TAB)}

# E-tablo-1 @VA 0x106cf710 → dosya ofseti
off1 = 0x6cf710 - 0x550000 + 0x400
E1 = list(struct.unpack_from('<512I', MOB, off1))
off2 = 0x6d1ee0 - 0x550000 + 0x400
E2 = list(struct.unpack_from('<512I', MOB, off2))
print(f"E-tablo-1: {len(E1)} giriş (ilk: {E1[0]:08x}) · E-tablo-2: {len(E2)} (ilk: {E2[0]:08x})")

# 197 segment CRC (süpürme=insn sırası)
crcs = json.load(open('/home/z/my-project/work/v380/v401_segment_crc197.json'))
print(f"segment CRC: {len(crcs)}")

# ---- H1: H_i (gözlenen) ↔ CRC üyelik ----
# v377b çekim kayıtlarındaki H değerleri (eax @ çekim siteleri)
e = json.load(open('/tmp/v401_repo/DEEPSCAN/v377_artefakt/v377b_eips_log.json'))
CEKIM_SITELERI = {0x1055129c, 0x1056fc23, 0x1076243e, 0x10b8f6bb, 0x105b8810, 0x107352e4, 0x10741c42}
cekimler = [r for r in e if r[1] in CEKIM_SITELERI and 123_215_000 <= r[0] <= 123_230_000]
print(f"\nçekim penceresi kaydı: {len(cekimler)}")
crc_set = {c[3] for c in crcs}
crc_int = [int(c[3], 16) for c in crcs]
crc_set = set(crc_int)
crc_seti = {int(c[3],16): (int(c[1],16), c[2]) for c in crcs}

print(f"\n{'#':>3} {'insn':>12} {'site':>10} {'E(edx)':>10} {'H(eax)':>10} {'delta':>8}  H∈CRC?  E∈CRC?")
for i, r in enumerate(cekimler):
    eax, edx = r[2], r[5]
    delta = (edx + eax) & 0xFFFFFFFF
    isH = 'EVET' if eax in crc_seti else '-'
    isE = 'EVET' if edx in crc_seti else '-'
    # işaretli delta (küçükse)
    ds = delta if delta < 0x80000000 else delta - 0x100000000
    print(f"{i:>3} #{r[0]:>12,} 0x{r[1]:08x} 0x{edx:08x} 0x{eax:08x} {ds:>8}  {isH:>7}  {isE:>5}")

# ---- H3: -E üyelik testi (197 CRC) ----
print("\n−E_i ∈ CRC kümesi testi (tablo-1, ilk 128):")
neg_eslesen = []
for i, v in enumerate(E1[:128]):
    neg = (-v) & 0xFFFFFFFF
    if neg in crc_set:
        neg_eslesen.append((i, neg))
print(f"  eşleşen: {len(neg_eslesen)}")
for i, neg in neg_eslesen[:10]:
    st, ln = crc_seti[neg]
    print(f"  E[{i}] = 0x{E1[i]:08x} → −E = 0x{neg:08x} = CRC(0x{st:08x}, {ln}B)")

# ---- E-tablosunun yapısı: TAB^K permütasyon indeksleri ----
K3 = 0xd3406c50
print("\nE-tablo-1 yapısı (E[i]^K3 = TAB[σ(i)]?):")
sigma = []
for i in range(64):
    v = E1[i] ^ K3
    sigma.append(Tset.get(v, -1))
print("  σ:", sigma[:32])
print("  σ[32:64]:", sigma[32:64])

# ---- CRC zincirleri: H adayları ----
print("\nCRC zincir adayları:")
xor_all = 0
add_all = 0
for c in crc_int:
    xor_all ^= c
    add_all = (add_all + c) & 0xFFFFFFFF
print(f"  ⊕ tümü: 0x{xor_all:08x} · Σ tümü: 0x{add_all:08x} · son: 0x{crc_int[-1]:08x} · ilk: 0x{crc_int[0]:08x}")
# gözlenen H'ler
Hs = [r[2] for r in cekimler]
print(f"  gözlenen H'ler: {[hex(h) for h in Hs]}")
