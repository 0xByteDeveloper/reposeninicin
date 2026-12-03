#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0g: GÜRÜLTÜ KALİBRASYONU (20 kontrol SEED) + FAZLALIK YOĞUNLUK HARİTASI.
Soru: doğru-SEED 167 kısa isabet vs kontrol ~109 — fazlalık (~58) nerede?
Yöntem: 20 farklı SEED ile aynı tarama → kısa-isabet sayısı dağılımı (Poisson
bant) + 64KB kova yoğunluk haritası: doğru-SEED kısa isabetleri − beklenen.
"""
import json, re, statistics
from collections import Counter, defaultdict
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData
lo, hi = roff, roff + rsz


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed):
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(68))


KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')
KOVA = 65536


def tara_kisa(KEY):
    """kısa (<=5) isabetleri kova-haritasıyla döndür"""
    kova = Counter()
    n = 0
    for off in range(lo, hi - 8):
        dl = []
        for i in range(66):
            d = KEY[i] ^ data[off + i]
            if d == 0:
                if 4 <= len(dl) <= 5 and KELIME.match(bytes(dl)):
                    kova[(off - roff) // KOVA] += 1
                    n += 1
                break
            if not (0x20 < d < 0x7f):
                break
            dl.append(d)
    return n, kova


KEY_dogru = key_stream(SEED)
n_dogru, kova_dogru = tara_kisa(KEY_dogru)
print(f"doğru-SEED kısa isabet: {n_dogru}")

# 20 kontrol SEED
import random
random.seed(42)
kontroller = []
kova_beklenen = defaultdict(float)
for t in range(20):
    sk = random.getrandbits(32)
    n_k, kova_k = tara_kisa(key_stream(sk))
    kontroller.append(n_k)
    for k, v in kova_k.items():
        kova_beklenen[k] += v / 20
ort = statistics.mean(kontroller)
sd = statistics.stdev(kontroller)
print(f"kontrol (20 SEED): ort={ort:.1f} sd={sd:.1f} min={min(kontroller)} max={max(kontroller)}")
print(f"fazlalık: {n_dogru} - {ort:.1f} = {n_dogru-ort:.1f} ({(n_dogru-ort)/sd:.1f}σ)")

# kova fark haritası — fazlalık nerede?
uzun_va = sorted(int(e[0], 16) for e in env if len(e[2]) > 5)
farklar = []
for k in sorted(set(list(kova_dogru.keys()) + list(kova_beklenen.keys()))):
    g = kova_dogru.get(k, 0)
    b = kova_beklenen.get(k, 0)
    fark = g - b
    if fark > 1.5:
        kova_va0 = BASE + rva + k * KOVA
        # bu kovada kaç uzun isim var?
        n_uzun = sum(1 for v in uzun_va if kova_va0 <= v < kova_va0 + KOVA)
        farklar.append((k, g, round(b, 1), round(fark, 1), n_uzun))
farklar.sort(key=lambda x: -x[3])
print(f"\n{'kova':>5} {'VA-taban':>12} {'gözlenen':>9} {'beklenen':>9} {'fark':>6} {'uzun-isim':>10}")
for k, g, b, f, nu in farklar[:20]:
    print(f"{k:5d} 0x{BASE + rva + k*KOVA:08x} {g:9d} {b:9.1f} {f:6.1f} {nu:10d}")
top_fark = sum(f[3] for f in farklar)
print(f"\nfark>1.5 olan kovalardaki toplam fazlalık: {top_fark:.1f} / {n_dogru-ort:.1f}")

json.dump({'dogru': n_dogru, 'kontrol_ort': ort, 'kontrol_sd': sd,
           'kontroller': kontroller, 'fark_kovalari': farklar},
          open('/home/z/my-project/work/v380/v391_gurultu_kalibrasyon.json', 'w'), indent=1)
print("→ work/v380/v391_gurultu_kalibrasyon.json")
