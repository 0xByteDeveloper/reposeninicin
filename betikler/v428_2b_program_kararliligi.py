#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-2b: ÜRETİCİ PROGRAM KARARLILIĞI — tam EDI akış dizisi karşılaştırması.
Hipotez: GAP-1 ve GAP-2 aynı programı aynı akış konumlarından okuyarak
çalıştırır (talimat-sayısı-özdeş 39.494=39.494); farklı olan yalnız
VM-yığını dinamik durumu (önceki bölge bileşenleri) → çıktı tanımlayıcı.
Testler:
  T1) EDI dizisi (her talimattaki EDI değeri) iki boşlukta satır-satır özdeş mi?
  T2) EIP dizisi iki boşlukta özdeş mi? (kontrol akışı kanıtı)
  T3) EDI akış okuma konumları (mov eax,[edi] siteleri ~9376 eip) — örtüşme
  T4) EBX zinciri (yuvarlanan anahtar) özdeş mi, hangi noktada ayrışıyor?
Çıktı: v428_2b_program_kararliligi.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt'
t0 = time.time()

GAP1 = (100_248_576, 100_288_070)
GAP2 = (100_506_091, 100_545_585)

g1, g2 = [], []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        insn = int(p[0])
        if GAP1[0] <= insn < GAP1[1]:
            g1.append((int(p[1], 16), int(p[3], 16), int(p[4], 16),
                       int(p[7], 16)))  # eip, EBX, ECX, EDI
        elif GAP2[0] <= insn < GAP2[1]:
            g2.append((int(p[1], 16), int(p[3], 16), int(p[4], 16),
                       int(p[7], 16)))
print(f"GAP-1: {len(g1):,} · GAP-2: {len(g2):,} satır ({time.time()-t0:.0f} sn)")

n = min(len(g1), len(g2))
# T1: EDI dizisi
edi_ayni = sum(1 for k in range(n) if g1[k][3] == g2[k][3])
# T2: EIP dizisi (kontrol akışı)
eip_ayni = sum(1 for k in range(n) if g1[k][0] == g2[k][0])
# T4: EBX zinciri
ebx_ayni = sum(1 for k in range(n) if g1[k][1] == g2[k][1])
# ilk ayrışma noktaları
ilk_edi_fark = next((k for k in range(n) if g1[k][3] != g2[k][3]), None)
ilk_ebx_fark = next((k for k in range(n) if g1[k][1] != g2[k][1]), None)
ilk_ecx_fark = next((k for k in range(n) if g1[k][2] != g2[k][2]), None)

print(f"T1) EDI dizisi özdeş: {edi_ayni:,}/{n:,} ({100.0*edi_ayni/n:.2f}%)")
print(f"T2) EIP dizisi özdeş: {eip_ayni:,}/{n:,} ({100.0*eip_ayni/n:.2f}%)")
print(f"T4) EBX zinciri özdeş: {ebx_ayni:,}/{n:,} ({100.0*ebx_ayni/n:.2f}%)")
print(f"ilk ayrışma — EDI: {ilk_edi_fark} · EBX: {ilk_ebx_fark} · ECX: {ilk_ecx_fark}")

# EDI akış okuma konumları: benzersiz EDI değerleri (imaj bandında)
edi_konum1 = sorted({r[3] for r in g1 if 0x10000000 <= r[3] < 0x11000000})
edi_konum2 = sorted({r[3] for r in g2 if 0x10000000 <= r[3] < 0x11000000})
ortak = set(edi_konum1) & set(edi_konum2)
print(f"T3) EDI imaj konumları: GAP-1 {len(edi_konum1)} · GAP-2 {len(edi_konum2)} "
      f"· ortak {len(ortak)}")
print(f"    bantlar: {hex(min(edi_konum1))}-{hex(max(edi_konum1))} · "
      f"{hex(min(edi_konum2))}-{hex(max(edi_konum2))}")

# ECX ayrışma bölgesi ayrıntısı: ilk ayrışmadan sonraki 3 örnek
if ilk_ecx_fark is not None:
    print("\nilk ECX ayrışması:")
    for k in range(ilk_ecx_fark, min(ilk_ecx_fark + 3, n)):
        print(f"  adım {k}: G1 eip={g1[k][0]:#x} ECX={g1[k][2]:#010x} EDX-EDI={g1[k][3]:#x}"
              f" · G2 eip={g2[k][0]:#x} ECX={g2[k][2]:#010x} EDI={g2[k][3]:#x}")

SONUC = {
    'test': 'üretici program kararlılığı (GAP-1 b118 üretimi ↔ GAP-2 b119 üretimi)',
    'talimat_sayisi': {'gap1': len(g1), 'gap2': len(g2), 'ozdes': len(g1) == len(g2)},
    'T1_edi_dizisi': {'ayni': edi_ayni, 'toplam': n,
                      'oransal': round(100.0 * edi_ayni / n, 3)},
    'T2_eip_dizisi': {'ayni': eip_ayni, 'toplam': n,
                      'oransal': round(100.0 * eip_ayni / n, 3)},
    'T4_ebx_zinciri': {'ayni': ebx_ayni, 'toplam': n,
                       'oransal': round(100.0 * ebx_ayni / n, 3)},
    'ilk_ayrisma': {'edi': ilk_edi_fark, 'ebx': ilk_ebx_fark, 'ecx': ilk_ecx_fark},
    'T3_edi_konumlari': {'gap1': len(edi_konum1), 'gap2': len(edi_konum2),
                         'ortak': len(ortak),
                         'bant1': [hex(min(edi_konum1)), hex(max(edi_konum1))],
                         'bant2': [hex(min(edi_konum2)), hex(max(edi_konum2))]},
}
json.dump(SONUC, open(f'{W}/v428_2b_program_kararliligi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\nkaydedildi → v428_2b_program_kararliligi.json ({time.time()-t0:.0f} sn)')
