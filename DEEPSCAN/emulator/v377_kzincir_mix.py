#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-2a: ANAHTAR-ZİNCİRİ MODELLEMESİ — 1. faz: karışma noktası keşfi.

Soru: 197 segment hash'i EBX rolling-key zincirine NEREDE ve NASIL karışıyor?
Yöntem: keylog (163.730 EBX güncellemesi) deltaları ↔ segment hash değerleri
        (final / raw / transformlu) eşleşmesi — XOR ve ADD hipotezleriyle.
"""
import json
from collections import Counter, defaultdict

V = '/home/z/my-project/work/v375'
M = 0xFFFFFFFF

kl = json.load(open(f'{V}/mkey12_keylog.json'))
kt = json.load(open(f'{V}/kontrol_tablosu.json'))
segs = kt['segments']
print(f"keylog: {len(kl)} güncelleme  [{kl[0][0]:,} .. {kl[-1][0]:,}]")
print(f"segment: {len(segs)}")

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M if n else x
def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M if n else x

# segment değer sözlükleri — birden çok temsille ara
FIN = {int(s['final'], 16): i for i, s in enumerate(segs)}          # final = ~crc
RAW = {int(s['raw'], 16): i for i, s in enumerate(segs)}            # raw (init'e göre?)
NOTF = {(~int(s['final'], 16)) & M: i for i, s in enumerate(segs)}  # crc (final değil)
ROL1 = {rol(int(s['final'], 16), 1): i for i, s in enumerate(segs)}
ROR1 = {ror(int(s['final'], 16), 1): i for i, s in enumerate(segs)}
TBL = [('final', FIN), ('raw', RAW), ('crc(~final)', NOTF), ('rol1(final)', ROL1), ('ror1(final)', ROR1)]

# deltalar
xor_d = []   # (i, X)
add_d = []
for i in range(1, len(kl)):
    a, b = kl[i-1][2], kl[i][2]
    xor_d.append((i, (a ^ b) & M))
    add_d.append((i, (b - a) & M))

print(f"\n=== 1) SEGMENT HASH ARAMA (XOR ve ADD deltalarında) ===")
toplam_eslesme = 0
for ad, tbl in TBL:
    x_hit = [(i, X, tbl[X]) for i, X in xor_d if X in tbl]
    a_hit = [(i, X, tbl[X]) for i, X in add_d if X in tbl]
    if x_hit or a_hit:
        print(f"  {ad}: XOR {len(x_hit)}, ADD {len(a_hit)} eşleşme")
        for h in (x_hit + a_hit)[:8]:
            print(f"    zincir#{h[0]} (insn#{kl[h[0]][0]:,}) delta=0x{h[1]:08x} → segment {h[2]}")
    toplam_eslesme += len(x_hit) + len(a_hit)
print(f"  TOPLAM: {toplam_eslesme}")

# 2) EBX zincirinde segment hash'lerinin KENDİSİ görünüyor mu? (delta değil)
print(f"\n=== 2) EBX DEĞERLERİ olarak segment hash ===")
ebx_vals = defaultdict(list)
for i, e in enumerate(kl):
    ebx_vals[e[2]].append(i)
for ad, tbl in [('final', FIN), ('crc', NOTF)]:
    hits = [(v, tbl[v], ebx_vals[v][:3]) for v in tbl if v in ebx_vals]
    print(f"  {ad}: {len(hits)} hash değeri EBX'te göründü")
    for v, si, idxs in hits[:8]:
        print(f"    seg{si} 0x{v:08x} @zincir {idxs}")

# 3) w-k verdict çiftlesi: son deltalar
print(f"\n=== 3) ZİNCİR SONU ===")
for i in range(max(0, len(kl)-12), len(kl)):
    e = kl[i]
    print(f"  #{e[0]:,} 0x{e[1]:08x} EBX=0x{e[2]:08x} ESI=0x{e[3]:08x} EBP=0x{e[4]:08x}")

# 4) Δk = 0x8a231d78'ın delta olarak nerede geçtiği (v375 bulgusu tekrar + yeni pencere)
print(f"\n=== 4) Δk ve yakınları ===")
DK = 0x8a231d78
tam = [(i, X) for i, X in xor_d if X == DK]
print(f"  XOR delta == Δk: {len(tam)}")
tam2 = [(i, X) for i, X in add_d if X == DK]
print(f"  ADD delta == Δk: {len(tam2)}")
# Δk'nin parçaları: 14 bit — iki yarı?
yari1, yari2 = DK & 0xFFFF, DK >> 16
print(f"  Δk yarısı: 0x{yari1:04x}, 0x{yari2:04x}")
for hedef, ad in [(yari1, 'alt16'), (yari2, 'üst16')]:
    hits = [(i, X) for i, X in xor_d if (X & 0xFFFF) == hedef or (X >> 16) == hedef]
    print(f"  {ad} eşleşen delta: {len(hits)}")
    for i, X in hits[:5]:
        print(f"    zincir#{i} (insn#{kl[i][0]:,}) X=0x{X:08x}")

# 5) yazar EIP'lerin segment hash bölgesinde mi? (hash döngüsü ailesi)
print(f"\n=== 5) YAZAR EIP'ler — hash döngüsü ailesiyle kesişim ===")
HASH_AILE = [0x10b51143]  # prolog
writers = Counter(e[1] for e in kl)
print(f"  benzersiz yazar: {len(writers)}")
# hash döngüsü içi instruction'lar: v375_hash_dongu.py'den bilinen adresler
# (prolog 0x10b51143, epilog 0x106141e0, SBOX okuma bölgesi)
