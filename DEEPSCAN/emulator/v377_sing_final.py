#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-3c: SING app-check TAM ÇÖZÜMÜ — v377c verisiyle.

1) hash gövdesi (0x1042f146) EDX durum zinciri: init → final
2) simülasyon doğrulaması (T@0x1048c704, formül biliniyor)
3) cmp kayıtlarında beklenen değer / karşılaştırma
4) uygulama-check'in FAIL nedeni: hangi değer uyuşmadı
"""
import json, struct
from collections import Counter
import pefile

V = '/home/z/my-project/work/v377'
DLL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
BASE = 0x10000000
M = 0xFFFFFFFF
T_BASE = 0x1048c704
R_LO, R_HI = 0x1036b5e0, 0x1036c590

pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
T = list(struct.unpack_from('<256I', data, rva2off(T_BASE - BASE)))

recs = sorted(json.load(open(f'{V}/v377c_eips_log.json')), key=lambda r: r[0])
print(f"eips_log: {len(recs)} kayıt")

# 1) hash gövdesi durum zinciri
govde = [r for r in recs if r[1] == 0x1042f146]
print(f"\nhash gövdesi (0x1042f146) tetiklenme: {len(govde)}")
print(f"ilk tetik: #{govde[0][0]:,}  EDX=0x{govde[0][5]:08x}  ECX=0x{govde[0][2]:08x}  ESI=0x{govde[0][6]:08x}")
print(f"son tetik: #{govde[-1][0]:,}  EDX=0x{govde[-1][5]:08x}  ECX=0x{govde[-1][2]:08x}")
print(f"ilk 6 EDX: {[hex(r[5]) for r in govde[:6]]}")
print(f"son 6 EDX: {[hex(r[5]) for r in govde[-6:]]}")
# ECX = veri işaretçisi — bölge doğrulaması
ecxs = [r[2] for r in govde]
print(f"ECX aralığı: {hex(min(ecxs))}..{hex(max(ecxs))}  (beklenen {hex(R_LO)}..{hex(R_HI)})")
monoton = all(b >= a for a, b in zip(ecxs, ecxs[1:]))
print(f"ECX monoton artan: {monoton}")

# 2) simülasyon: init = ilk EDX, baytlar imajdan
init = govde[0][5]
off = rva2off(R_LO - BASE)
bolge = data[off:off + (R_HI - R_LO + 1)]
s = init
for b in bolge:
    s = ((s >> 8) ^ T[(b ^ s) & 0xFF]) & M
print(f"\nsimülasyon: init=0x{init:08x}, {len(bolge)} bayt → final=0x{s:08x}")
print(f"son gövde EDX (bir önceki durum): 0x{govde[-1][5]:08x}")
# son durumdan bir adım daha (son bayt işlenmemiş olabilir)
s_son = govde[-1][5]
son_bayt = bolge[-1]
bir_adim = ((s_son >> 8) ^ T[(son_bayt ^ s_son) & 0xFF]) & M
print(f"son durum + son bayt: 0x{bir_adim:08x}")

# 3) cmp kayıtları — hash finali civarı ve sabit karşılaştırmaları
cmplog = json.load(open(f'{V}/v377c_cmp_log.json'))
print(f"\ncmp_log: {len(cmplog)} kayıt")
# son hash tetiklemesinden sonraki cmp'ler
son_ins = govde[-1][0]
sonraki = [c for c in cmplog if c[0] > son_ins][:40]
print(f"=== SON HASH TETİĞİ (#{son_ins:,}) SONRASI İLK 25 CMP ===")
for n, a, s_, r in sonraki[:25]:
    print(f"  #{n:,} 0x{a}: {s_}")
    print(f"     EAX={r['EAX']:08x} EBX={r['EBX']:08x} ECX={r['ECX']:08x} EDX={r['EDX']:08x} ESI={r['ESI']:08x} EDI={r['EDI']:08x} EBP={r['EBP']:08x}")

# 0x6a8864dd sabiti taşıyan cmp'ler (hash gövdesindeki şüpheli sabit)
print("\n=== 0x6a8864dd sabitli cmp'ler ===")
for n, a, s_, r in cmplog:
    if '6a8864dd' in s_.lower():
        print(f"  #{n:,} 0x{a}: {s_}  [EDX={r['EDX']:08x} ECX={r['ECX']:08x} EAX={r['EAX']:08x}]")

# genel: sabit ile cmp yapan talimatların histogramı (anlamlı sabitler)
sabitler = Counter()
for n, a, s_, r in cmplog:
    parts = s_.split(',')
    if len(parts) == 2 and parts[1].strip().startswith('0x'):
        try:
            v = int(parts[1].strip(), 16)
            if v > 0x1000:
                sabitler[(s_, v)] += 1
        except ValueError:
            pass
print(f"\n=== büyük sabitli cmp/test (en sık 12) ===")
for (s_, v), c in sabitler.most_common(12):
    print(f"  {c:3d}× {s_}")
