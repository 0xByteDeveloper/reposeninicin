#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-12: mkey1 anahtar zinciri analizi — zehirin kaynağını bul.

Bilinen:
  - Anahtar zinciri EBX: 162.848 güncelleme [#123.2M, #128.2M]
  - Verdict'te anahtar = 0xf3faa6e0, olması gereken = 0x79d9bb98
  - Δk = 0x8a231d78 (14 bit)
  - Guard hipotezi: yanlış değer xor'lanmış → Δk zincirde görünür
Analiz:
  1) Zincir sonunu doğrula (0xf3faa6e0)
  2) Ardışık XOR deltaları (X değerleri) — Δk veya yakınları var mı?
  3) Delta dağılımı: XOR-benzerliği (popcount) istatistiği
  4) rdtsc okumaları ile anahtar güncellemelerinin korelasyonu
  5) Yazan EIP dağılımı — guard siteleri aykırı mı?
"""
import json
from collections import Counter

V = '/home/z/my-project/work/v375'
kl = json.load(open(f'{V}/mkey1_keylog.json'))
rd = json.load(open(f'{V}/mkey1_rdtsc.json'))
print(f"EBX değişimi: {len(kl)}, rdtsc: {len(rd)}")
print(f"zincir başı: #\x1b[0m{kl[0][0]:,} EBX=0x{kl[0][2]:08x}")
print(f"zincir sonu: #{kl[-1][0]:,} EBX=0x{kl[-1][2]:08x}")

K_OURS = 0xf3faa6e0
K_REQ = 0x79d9bb98
DK = K_OURS ^ K_REQ
print(f"\nΔk hedef = 0x{DK:08x} ({bin(DK).count('1')} bit)")

# --- 1) son değer doğrulama ---
son = kl[-1][2]
print(f"\n=== 1) SON DEĞER: 0x{son:08x} {'✓ verdict anahtarı' if son == K_OURS else '✗ (verdict sonrası güncellemeler dahil)'}")

# --- 2) deltalar: X_i = EBX_i ^ EBX_{i-1} ---
print("\n=== 2) DELTA (X) ANALİZİ ===")
deltas = []
for i in range(1, len(kl)):
    d = kl[i][2] ^ kl[i-1][2]
    deltas.append((kl[i][0], kl[i][1], d, kl[i][3], kl[i][4]))

# Δk tam eşleşme
tam = [x for x in deltas if x[2] == DK]
print(f"Δk tam eşleşen delta: {len(tam)}")
for t in tam[:10]:
    print(f"  #{t[0]:,} @0x{t[1]:08x} X=0x{t[2]:08x} ESI=0x{t[3]:08x} EBP=0x{t[4]:08x}")

# Δk ile düşük popcount farkı olan deltalar (yakın zehir)
yakin = []
for x in deltas:
    pc = bin(x[2] ^ DK).count('1')
    if pc <= 4:
        yakin.append((pc, x))
yakin.sort(key=lambda a: a[0])
print(f"\nΔk'ye ≤4 bit uzaklıkta delta: {len(yakin)}")
for pc, x in yakin[:15]:
    print(f"  {pc}bit fark #{x[0]:,} @0x{x[1]:08x} X=0x{x[2]:08x}")

# --- 3) delta istatistiği: XOR mu ADD mi? ---
# xor ebx,X: delta = X (XOR)
# mov ebx,X (yeniden atama): delta rastgele
# Anahtar güncellemelerinin popcount dağılımı
pcs = Counter(min(bin(d).count('1'), 32 - bin(d).count('1')) for _, _, d, _, _ in deltas)
print(f"\npopcount(min(d,32-d)) dağılımı (ilk 12): {sorted(pcs.items())[:12]}")

# --- 4) rdtsc korelasyonu ---
print("\n=== 4) RDTSC KORELASYONU ===")
# TSC modeli: 0x1000 + int(insn*4) + insn%7
def tsc_of(insn):
    return 0x1000 + int(insn * 4) + (insn % 7)
tscs = [(n, a, tsc_of(n)) for n, a in rd]
print(f"rdtsc siteleri: {Counter(hex(a) for _, a in rd).most_common()}")
print(f"ilk 5: {[(n, hex(a), hex(t)) for n, a, t in tscs[:5]]}")
# her rdtsc'ten sonraki 30 talimat içindeki EBX değişimi
print("  rdtsc → en yakın EBX değişimi:")
for i, (n, a, t) in enumerate(tscs):
    sonraki = [x for x in deltas if n <= x[0] <= n + 40]
    onceki_tsc = tscs[i-1][2] if i > 0 else None
    dt = t - onceki_tsc if onceki_tsc else 0
    if sonraki and i > 0:
        x = sonraki[0]
        print(f"  #{n:,} @0x{a:08x} TSC=0x{t:x} ΔTSC={dt:,} → #{x[0]:,} @0x{x[1]:08x} X=0x{x[2]:08x}"
              + ("  ← TSC-İLGİLİ!" if x[2] in (t, dt & 0xFFFFFFFF, (t ^ dt) & 0xFFFFFFFF) else ""))

# --- 5) yazan EIP dağılımı ---
print("\n=== 5) YAZAN EIP DAĞILIMI (top 20) ===")
eips = Counter(hex(e) for _, e, _, _, _ in deltas)
for e, n in eips.most_common(20):
    print(f"  {n:6d}x  {e}")

# --- 6) EBX'in 'mov ebx' (atama) ile değiştiği anlar ---
# atama tespiti: delta = yeni ^ eski ama ardışık iki delta XOR'u = X değil...
# basit bulgu: aynı EIP'nin hem çok çalıştığı hem delta ürettiği — decode siteleri
print(f"\ntoplam benzersiz yazan EIP: {len(eips)}")
