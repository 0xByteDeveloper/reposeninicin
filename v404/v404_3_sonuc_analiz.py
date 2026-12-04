#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-3: v404a SONUÇ ANALİZİ — tohum-kayması öngörü karşılaştırması.
Öngörü (v404_1c): PATCH [0x106d4d51]=0x49c181da → tohum 0x10615fe1
→ ilk akış adımı inişi 0x4b5e8d5a (EŞLENMEMİŞ) → FETCH-UNMAPPED @~#128,056,268.
Bu script: gerçek koşunun crash noktasını, tohum değerini ve ilk dispatch'i
çıkarır; öngörüyle adres+talimat-no düzeyinde karşılaştırır."""
import json
import os
import re

WORK = '/home/z/my-project/work'

print("=== 1) v404a KOŞU SONUCU (log özet) ===")
log = open(f'{WORK}/v378/log/v404a.log').read()
for kalip in ('bitti: insn', 'crash=', 'KOŞU-SONU', 'PATCH UYGULANDI',
              'KEYLOG:', 'REGRING:', 'EIPS:'):
    for line in log.splitlines():
        if kalip in line:
            print('  ', line.strip())
            break

print("\n=== 2) KEYLOG — tohum doğrulaması ===")
kl_yol = f'{WORK}/v378/v404a_keylog.json'
if os.path.exists(kl_yol):
    kl = json.load(open(kl_yol))
    print(f"  {len(kl)} EBX değişimi")
    # tohum penceresi: #128,056,200-128,056,300
    for r in kl:
        if 128_056_200 <= r[0] <= 128_056_260:
            isaret = ''
            if r[0] == 128_056_235:
                isaret = '  ← TOHUM YÜKLEMESİ (mov ebx,esi)'
            print(f"  #{r[0]:,}  EBX←0x{r[2]:08x}  yazar 0x{r[1]:08x}  ESI=0x{r[3]:08x}{isaret}")
    # doğal ile karşılaştır: doğalda #128,056,235'te EBX=0x10615fe0
    tohumlar = [r for r in kl if 128_056_230 <= r[0] <= 128_056_240]
    if tohumlar:
        print(f"\n  TOHUM DEĞERİ: 0x{tohumlar[-1][2]:08x} "
              f"(öngörü: 0x10615fe1 — "
              f"{'BİREBİR ✓' if tohumlar[-1][2] == 0x10615fe1 else 'FARKLI ✗'})")

print("\n=== 3) OLAY RİNGİ — sapma noktası ===")
ring_yol = f'{WORK}/v378/v404a_olay_ring.txt'
if os.path.exists(ring_yol):
    satirlar = open(ring_yol).read().splitlines()
    print(f"  ring: {len(satirlar)} satır")
    # doğal zincirle karşılaştır: doğal #128,056,248 mov ecx,[esi] @0x10bb22a0
    # sapma = doğal EIP dizisinden ilk farklı talimat
    dogal = []
    try:
        for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
            m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
            if m:
                dogal.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
    except FileNotFoundError:
        pass
    D = {n: (a, t) for n, a, t in dogal}
    print("  v404a ring (son 30 talimat — crash öncesi):")
    for s in satirlar[-30:]:
        print('   ', s)
    # ilk fark analizi
    fark = None
    for line in satirlar:
        m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
        if not m:
            continue
        n, a, t = int(m.group(1)), int(m.group(2), 16), m.group(3)
        if n in D and D[n] != (a, t):
            fark = (n, a, t, D[n])
            break
    print("\n  DOĞALDAN İLK FARK:")
    if fark:
        n, a, t, (da, dt) = fark
        print(f"    #{n:,}: v404a 0x{a:08x}: {t}")
        print(f"            doğal 0x{da:08x}: {dt}")
    else:
        print("    (ring'de doğal ile örtüşen fark YOK — tamamen farklı yol ya da ring penceresi dışı)")

print("\n=== 4) REGRING — ilk dispatch analizi ===")
rr_yol = f'{WORK}/v378/v404a_regring.json'
if os.path.exists(rr_yol):
    rr = json.load(open(rr_yol))
    M = {r[0]: r for r in rr}
    print(f"  {len(rr)} kayıt")
    # ilk dispatch: jmp ebp / push ebp;ret — tohum yüklemeden sonra
    for n in sorted(M):
        if n < 128_056_240:
            continue
        r = M[n]
        mn = r[2].strip()
        if mn in ('jmp ebp', 'push ebp') and n > 128_056_240:
            # iniş = sonraki/2-sonraki talimat
            nn = n + 1 if (n + 1) in M else n + 2
            inis = int(M[nn][1], 16) if nn in M else -1
            print(f"  İLK DISPATCH: #{n:,} 0x{int(r[1],16):08x}: {mn} → 0x{inis:08x}")
            print(f"  ÖNGÖRÜ: 0x4b5e8d5a — "
                  f"{'BİREBİR ✓✓✓' if inis == 0x4b5e8d5a else 'FARKLI ✗'}")
            break
    # crash öncesi son 12 talimat
    print("\n  REGRING sonu (crash penceresi):")
    for n in sorted(M)[-12:]:
        r = M[n]
        g = r[3]
        print(f"    #{n:,} 0x{int(r[1],16):08x}: {r[2]:30s} ECX=0x{g[2]:08x} EDX=0x{g[3]:08x}")

print("\n=== 5) HÜKÜM ===")
print("  (otomatik doldurulacak — yukarıdaki sonuçlara göre)")
