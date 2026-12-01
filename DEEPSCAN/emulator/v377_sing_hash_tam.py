#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-3b: SING app-check hash'inin TAM rekonstrüksiyonu.

Bilinen: gövde 0x1042f146: state = (state>>8) ^ T[(data[i]^state)&0xFF]
         T @0x1048c704 (SBOX), döngü jmp 0x1038b798.
Çıkacak: SBOX kimliği (VMP CRC tablosu ^ K?), hash'lenen bayt akışı,
         init state, beklenen değer, karşılaştırma konumu.
"""
import json, struct, zlib
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
BASE = 0x10000000
M = 0xFFFFFFFF

pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
def img(va, n=4):
    off = rva2off(va - BASE)
    return data[off:off+n] if off is not None else None

kr = json.load(open('/home/z/my-project/work/v376/spiv1_kdf_reads.json'))

# 1) hash döngüsü bayt akışı (EIP 0x1042f146, movzx esi,[ecx] — value=dword, bayt=value&0xFF)
HASH_EIP = 0x1042f146
akis = [(r[1], r[2] & 0xFF) for r in kr if r[3] == HASH_EIP]
print(f"hash döngüsü bayt okuma: {len(akis)}")
addrs = [a for a, v in akis]
# süreklilik analizi
delikler = [(hex(a), hex(b)) for a, b in zip(addrs, addrs[1:]) if b - a != 1]
print(f"ilk 10 adres: {[hex(a) for a in addrs[:10]]}")
print(f"son 5 adres: {[hex(a) for a in addrs[-5:]]}")
print(f"ardışık-olmayan adım sayısı: {len(delikler)} (ilk 8: {delikler[:8]})")
toplam_uzunluk = addrs[-1] - addrs[0] + 1
print(f"kapsanan aralık: {hex(addrs[0])}..{hex(addrs[-1])} = {toplam_uzunluk} bayt, {len(addrs)} okuma")

# 2) SBOX kimliği
T = list(struct.unpack_from('<256I', img(0x1048c704, 1024), 0))
# standart CRC-32 tablosu (reflected, polinom 0xEDB88320)
CT = []
c = 0
tab = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    tab.append(c)
print(f"\nSBOX T[0..3]: {[hex(x) for x in T[:4]]}")
print(f"CRC tablosu [0..3]: {[hex(x) for x in tab[:4]]}")
# K türet: T[i] ^ tab[i] sabit mi?
ks = {T[i] ^ tab[i] for i in range(256)}
print(f"T[i]^CRC[i] kümesi: {[hex(k) for k in ks]} ({'SABIT K = VMP CRC-SBOX!' if len(ks)==1 else 'farklı yapı'})")
if len(ks) == 1:
    K = ks.pop()
    print(f"  K = 0x{K:08x}  (bilinen SING K'si 0x50B04C5C ile eşit: {K == 0x50B04C5C})")

# 3) imgedeki gerçek baytlar vs okunan baytlar (deşifre edilmiş mi?)
uyus, farkli = 0, 0
for a, v in akis[:1500]:
    b = img(a, 1)
    if b is None: continue
    if b[0] == v: uyus += 1
    else: farkli += 1
print(f"\nokunan bayt == imaj baytı: {uyus}/{uyus+farkli}")

# 4) hash hesabı — init adaylarıyla
def h(akk, state):
    s = state
    for b in akk:
        s = (s >> 8) ^ T[(b ^ s) & 0xFF]
    return s & M

baytlar = [v for a, v in akis]
adaylar = [0x6a8864dd, 0, 0xFFFFFFFF, 0x50B04C5C, 0xef340745]
print("\n=== FİNAL HASH ADAYLARI (T ile, ham akış) ===")
for st in adaylar:
    print(f"  init 0x{st:08x} → final 0x{h(baytlar, st):08x}")

# ters sorgu: hangi init 0x6a8864dd finalini verir? (affine: CRC(state0=0) tabanı + katkı)
# CRC-32 affine: final = f(0_init_contrib) ^ g(state0) — g'yi tek-bayt çöz: boş akışta final=state0
# g(state0) için akışa 0 bayt koyarsak final = state0. Ama boş olmayan akışta g hesaplanabilir:
# her bayt adımı: s' = (s>>8) ^ T[(b^s)&0xFF]. s'in düşük baytı T indeksine girer.
# T tablosu CRC olduğundan: s' = (s>>8) ^ T[(b^s)&0xFF] == crc32_step. Standart zlib ile:
# zlib.crc32(bytes, init) tam bu işlemi yapar (init'i doğrudan ver):
def h_zlib(akk, init):
    return zlib.crc32(bytes(akk), init) & M
print("\n=== zlib.crc32 doğrulaması (T gerçek CRC tablosuysa birebir olmalı) ===")
for st in adaylar[:3]:
    a1, a2 = h(baytlar, st), h_zlib(baytlar, st)
    print(f"  init 0x{st:08x}: T-tabanlı 0x{a1:08x} vs zlib 0x{a2:08x} eşit={a1==a2}")

# 5) hash sonrası okumalar — karşılaştırma/beklenen değer avı
son_hash_idx = max(i for i, r in enumerate(kr) if r[3] == HASH_EIP)
print(f"\n=== SON HASH OKUMASINDAN SONRAKİ 25 İMAJ OKUMASI ===")
for r in kr[son_hash_idx+1:son_hash_idx+26]:
    print(f"  #{r[0]:,} [0x{r[1]:08x}] = 0x{r[2]:08x} @EIP 0x{r[3]:08x}")

# 6) döngü başı 0x1038b798 disassembly (init yükleme + sayaç + çıkış/cmp)
md = Cs(CS_ARCH_X86, CS_MODE_32)
for va in (0x1038b798, 0x1042f170):
    off = rva2off(va - BASE)
    if off is None:
        print(f"\n0x{va:08x}: imajda yok"); continue
    ins = list(md.disasm(data[off:off+120], va))
    print(f"\n=== 0x{va:08x} çevresi ===")
    for t in ins[:24]:
        print(f"  0x{t.address:08x}: {t.mnemonic:8s} {t.op_str}")
