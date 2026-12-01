#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2k: hash2 formül çözümü (gözlemlerden) + verdict transform disassembly.

Veri: v377b kdf_reads (1653 veri baytı + 1653 tablo erişimi) + cmp_log (EDX durum dizisi)
Amaç: state' = F(state, byte) formülünü kesinleştir → hash2 offline hesaplanabilir.
Sonra: 0x1060b37c..0x1077055c arası ECX hesap zinciri.
"""
import json, struct
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V = '/home/z/my-project/work/v377'
DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
M = 0xFFFFFFFF
T_BASE = 0x10572628

pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

T = list(struct.unpack_from('<256I', data, rva2off(T_BASE - BASE)))
print(f"T[0..5]: {[hex(x) for x in T[:6]]}")
# T kimliği: CRC tablosu ^ K?
tab = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    tab.append(c)
ks = {T[i] ^ tab[i] for i in range(256)}
print(f"T[i]^CRC[i]: {[hex(k) for k in ks]} → {'KEYED CRC-SBOX, K=' + hex(ks.pop()) if len(ks)==1 else 'başka yapı'}")

kr = json.load(open(f'{V}/v377b_kdf_reads.json'))
veri = [r for r in kr if r[3] == 0x105824db]
tbl  = [r for r in kr if r[3] == 0x105824ee]
print(f"veri: {len(veri)}, tablo: {len(tbl)}")

# eşleştirme: her veri baytı ile ONDAN SONRAKİ ilk tablo erişimi
tbl.sort(key=lambda r: r[0])
veri.sort(key=lambda r: r[0])
import bisect
tbl_ins = [r[0] for r in tbl]
ciftler = []
for r in veri:
    pos = bisect.bisect_left(tbl_ins, r[0])
    if pos < len(tbl):
        ciftler.append((r[1], r[2] & 0xFF, tbl[pos][1], tbl[pos][2]))
print(f"çiftler: {len(ciftler)}; ilk 6 (bayt_adresi, bayt, tablo_adresi, tablo_değeri):")
for c in ciftler[:6]:
    print(f"  [0x{c[0]:08x}] bayt=0x{c[1]:02x} → T_[0x{c[2]:08x}]=0x{c[3]:08x} (idx={(c[2]-T_BASE)//4})")

# indeks kuralı: idx == bayt mı? (ilk bayt)
uyum_idx_bayt = sum(1 for c in ciftler if (c[2]-T_BASE)//4 == c[1])
print(f"\nidx == bayt: {uyum_idx_bayt}/{len(ciftler)}")

# formül testi: durum dizisi cmp_log'dan (kuyruk 18 adım)
# EDX: db4a93ad(bayt@0x1071a654) → 150167da(@55) → 4b11d520(@56) → ...
# veri baytları:
bayt = {r[1]: r[2] & 0xFF for r in veri}
tail_states = [0xdb4a93ad, 0x150167da, 0x4b11d520, 0x88434b33, 0x265173e7, 0x7e972dce,
               0xa5742246, 0xd41e44c0, 0xae05740e, 0x78a9ccd6, 0x6fc8de2d, 0xf6d6ee85,
               0x00f6d6ee, 0xdcd6fb19, 0xbd6124e7, 0x04664731, 0x8d0c6bb2, 0xca37cee1]
tail_addrs = list(range(0x1071a654, 0x1071a666))
FINAL_RAW = 0xd7c7e520

print("\n=== FORMÜL TESTLERİ (kuyruk dizisiyle) ===")
def test(formul, ad):
    ok = 0
    for i in range(len(tail_states)-1):
        s, s2 = tail_states[i], tail_states[i+1]
        b = bayt[tail_addrs[i]]
        try:
            if formul(s, b) == s2:
                ok += 1
        except Exception:
            pass
    print(f"  {ad}: {ok}/{len(tail_states)-1}")
    return ok

test(lambda s, b: ((s >> 8) ^ T[(b ^ s) & 0xFF]) & M, "state' = (s>>8) ^ T[(b^s)&0xFF]")
test(lambda s, b: ((s >> 8) ^ T[b & 0xFF]) & M, "state' = (s>>8) ^ T[b]")
test(lambda s, b: T[(b ^ s) & 0xFF], "state' = T[(b^s)&0xFF]")
test(lambda s, b: ((s << 8) ^ T[(b ^ (s >> 24)) & 0xFF]) & M, "state' = (s<<8) ^ T[b^(s>>24)]")
test(lambda s, b: ((s >> 8) ^ T[(b + s) & 0xFF]) & M, "state' = (s>>8) ^ T[(b+s)&0xFF]")
test(lambda s, b: ((s >> 8) ^ T[b] ^ b) & M, "state' = (s>>8) ^ T[b] ^ b")

# tablo erişim adreslerinden idx dizisi → (idx ^ bayt) == state düşük baytı mı?
idx_uyum = 0
toplam = 0
for c in ciftler:
    idx = (c[2]-T_BASE)//4
    # bu çiftin state'i bilinmiyor (sadece kuyruk için biliyoruz) — kuyrukta test et
for i, a in enumerate(tail_addrs[:-1]):
    b = bayt[a]
    # tablo erişimi bu adrese ait olanı bul
    uygun = [c for c in ciftler if c[0] == a]
    if uygun:
        idx = (uygun[0][2]-T_BASE)//4
        s = tail_states[i]
        if idx == ((b ^ s) & 0xFF):
            idx_uyum += 1
        elif idx == (b & 0xFF):
            print(f"  NOT: idx==bayt @0x{a:08x} (idx={idx}, bayt={b}, state={s:08x})")
        toplam += 1
print(f"\nkuyrukta idx == (bayt^state)&0xFF: {idx_uyum}/{toplam}")

# === VERDICT TRANSFORM DISASSEMBLY ===
md = Cs(CS_ARCH_X86, CS_MODE_32)
print("\n=== 0x1060b356 (hash2 final) sonrası + 0x1077055c öncesi ===")
for va, n in [(0x1060b356, 14), (0x10770530, 16)]:
    off = rva2off(va - BASE)
    if off is None: continue
    ins = list(md.disasm(data[off:off+n*7], va))
    print(f"--- 0x{va:08x} ---")
    for t in ins[:n]:
        print(f"  0x{t.address:08x}: {t.mnemonic:9s} {t.op_str}")
