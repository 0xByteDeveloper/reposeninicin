#!/usr/bin/env python3
"""V378 Görev 1: Zehir döngüsünün (291-iter, #128,059M-#128,066M) GİRDİ KAYNAKLARI.
kdf_reads (imaj okumaları) üzerinden döngünün okuduğu adresler + yazma geçmişi."""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

# 1) kdf_reads'i yükle — döngü penceresi #128,058,000-#128,067,500
kr = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))
print(f"kdf_reads: {len(kr)} kayıt (pencere #{kr[0][0]:,}..#{kr[-1][0]:,})")

LOOP_LO, LOOP_HI = 128058000, 128067500
loop_rd = [r for r in kr if LOOP_LO <= r[0] <= LOOP_HI]
print(f"döngü penceresi okuması: {len(loop_rd)}")

# Okuyucu EIP'ler
eip_sayac = Counter(r[3] for r in loop_rd)
print("\n=== OKUYUCU EIP'ler (döngü penceresi) ===")
for eip, n in eip_sayac.most_common(15):
    print(f"  0x{eip:08x}: {n} okuma")

# Adres aralıkları
adresler = sorted(set(r[1] for r in loop_rd))
print(f"\nokunan BENZERSİZ adres sayısı: {len(adresler)}")
if adresler:
    print(f"aralık: 0x{adresler[0]:08x} .. 0x{adresler[-1]:08x}")

# Adres kümeleri (64KB sayfalarda grupla)
sayfa = Counter((a >> 16) << 16 for a in adresler)
print("\n=== OKUNAN SAYFALAR (64KB) ===")
for p, n in sorted(sayfa.items()):
    print(f"  0x{p:08x}: {n} benzersiz adres")

# 2) Bu adresler runtime'da YAZILMIŞ MI? (olay_yazma = yığın yazmaları... imaj yazmaları ayrı)
# olay_yazma format: [insn, addr(str), size, value(str), eip(str)]
oy = json.load(open(f'{WORK}/v377/v377b_olay_yazma.json'))
print(f"\nolay_yazma: {len(oy)} kayıt — kapsam kontrolü:")
oy_adr = [int(r[1], 16) for r in oy]
img_yazma = [a for a in oy_adr if 0x10000000 <= a < 0x10c10000]
print(f"  imaj bölgesine yazma: {len(img_yazma)} / {len(oy)}")
if img_yazma:
    print(f"  imaj yazma aralığı: 0x{min(img_yazma):08x}..0x{max(img_yazma):08x}")

# 3) Döngü okuma adreslerinin yazma geçmişi (olay_yazma'da var mı?)
adres_kumesi = set(adresler)
yazilan_adresler = defaultdict(list)
for r in oy:
    a = int(r[1], 16)
    if a in adres_kumesi:
        yazilan_adresler[a].append(r)
print(f"\ndöngünün okuduğu adreslerden olay_yazma'da kayıtlı olan: {len(yazilan_adresler)}")
for a, rs in list(yazilan_adresler.items())[:10]:
    print(f"  0x{a:08x}: {len(rs)} yazma, ilki #{rs[0][0]:,} (değer {rs[0][3]})")

json.dump({'loop_reads': loop_rd[:5000]}, open(f'{WORK}/v378/gorev1_dongu_okuma.json', 'w'))
print("\n→ gorev1_dongu_okuma.json yazıldı")
