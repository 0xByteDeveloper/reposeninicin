#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-7: Final-faz izinin DERİN analizi (run_olay_ring.txt — #128.02M→128.14M).
Çıkartılacaklar:
  A) İkinci-hash döngüsünün (0x105824db, 1653×) TAM gövdesi + girişleri + çıkışı
  B) rdtsc sonrası TSC tüketimi (EAX/EDX'yi ne yapıyor)
  C) E[71.5]/E[110] ping-pong karşılaştırması
  D) Çağrı siteleri (call eax hedefleri)
"""
import re

lines = open('/home/z/my-project/work/v375/run_olay_ring.txt').read().splitlines()
kayit = []
for ln in lines[2:]:
    m = re.match(r'#(\d+) 0x([0-9a-f]+): (.*)', ln)
    if m:
        kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
N = len(kayit)
def idx_of_insn(n):
    """insn numarasının index'i (yakınını bul)"""
    lo, hi = 0, N - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if kayit[mid][0] < n: lo = mid + 1
        else: hi = mid
    return lo

# --- A) hash döngüsü gövdesi: 45110 civarı ---
print("=== A) İKİNCİ HASH DÖNGÜSÜ — ilk 45 talimat + döngü çıkışı ===")
for i in range(45098, 45145):
    n, e, t = kayit[i]
    print(f"  [{i}] #{n:,} 0x{e:08x}: {t}")
# döngü bitişi: 0x105824db son görülme
son = max(i for i, (_, e, _) in enumerate(kayit) if e == 0x105824db)
print(f"  ... son iterasyon [{son}] #{kayit[son][0]:,}")
for i in range(son, min(son + 45, N)):
    n, e, t = kayit[i]
    print(f"  [{i}] #{n:,} 0x{e:08x}: {t}")

# --- B) rdtsc tüketicileri ---
print("\n=== B) rdtsc SONRASI 14 TALİMAT (TSC tüketimi) ===")
for i, (n, e, t) in enumerate(kayit):
    if t == 'rdtsc ' and n > 128_100_000:
        print(f"  --- rdtsc @[{i}] #{n:,} 0x{e:08x} ---")
        for j in range(i + 1, min(i + 15, N)):
            nn, ee, tt = kayit[j]
            print(f"      [{j}] #{nn:,} 0x{ee:08x}: {tt}")
        print()
