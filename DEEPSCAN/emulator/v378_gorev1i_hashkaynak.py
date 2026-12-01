#!/usr/bin/env python3
"""V378 Görev 1i: kör penceredeki hash hesaplamaları NEYİ hash'liyor?
SBOX erişimlerinin (0x10572628 tablosu) çevresindeki VERİ okumalarından
hash'lenen bölgeleri çıkar → anahtar zincirinin ÇEVRESEL girdi kaynakları."""
import json, struct
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
SBOX_LO, SBOX_HI = 0x10572628, 0x10572628 + 1024

kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))

# SBOX erişimlerini bul (adres SBOX aralığında)
sbox_erisim = [r for r in kr if SBOX_LO <= r[1] < SBOX_HI]
print(f"SBOX erişimi: {len(sbox_erisim):,} (kör pencere)")

# SBOX okuyucu EIP'ler
okuyucular = Counter(r[3] for r in sbox_erisim)
print("SBOX okuyucu EIP'ler:")
for e, n in okuyucular.most_common(8):
    print(f"  0x{e:08x}: {n:,}")

# Hash döngülerinin VERİ okumaları: SBOX erişimine komşu (±50 kayıt) okumalar,
# SBOX olmayan adresler = hash'lenen veri
veri_okuma = Counter()
veri_adr_ornek = defaultdict(list)
sirali = kr
for i, r in enumerate(sirali):
    if not (SBOX_LO <= r[1] < SBOX_HI):
        continue
    # aynı hash döngüsündeki veri okuması: ±3 kayıt içinde, SBOX dışı
    for j in range(max(0, i-3), min(len(sirali), i+4)):
        rr = sirali[j]
        if not (SBOX_LO <= rr[1] < SBOX_HI):
            sayfa = (rr[1] >> 16) << 16
            veri_okuma[sayfa] += 1
            if len(veri_adr_ornek[sayfa]) < 3:
                veri_adr_ornek[sayfa].append((rr[0], rr[1], rr[2] & M32))

print("\n=== HASH'LENEN VERİ SAYFALARI (SBOX komşuluğu) ===")
for p, n in veri_okuma.most_common(15):
    ornek = veri_adr_ornek[p][0]
    print(f"  0x{p:08x}: {n:,} okuma — örnek #{ornek[0]:,} @0x{ornek[1]:08x} = 0x{ornek[2]:08x}")

# Zaman dağılımı: hash döngüleri ne zaman çalıştı?
print("\n=== SBOX ERİŞİM ZAMAN DAĞILIMI (1M talimat kovaları) ===")
zaman = Counter((r[0] // 1000000) for r in sbox_erisim)
for m in sorted(zaman):
    print(f"  #{m}M: {zaman[m]:,}")

# GetModuleFileNameW sonrası (#127,477,355) hash var mı? (path hash kontrolü)
gmfn = [r for r in sbox_erisim if r[0] > 127477355]
print(f"\nGetModuleFileNameW(#127,477,355) sonrası SBOX erişimi: {len(gmfn):,}")
if gmfn:
    print(f"  ilk: #{gmfn[0][0]:,}  son: #{gmfn[-1][0]:,}")

# anti-sandbox (#128,029,202+) sonrası
anti = [r for r in sbox_erisim if r[0] > 128029202]
print(f"anti-sandbox(#128,029,202) sonrası SBOX erişimi: {len(anti):,}")
