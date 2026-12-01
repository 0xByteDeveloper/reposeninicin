#!/usr/bin/env python3
"""V378 Görev 1h: v378a kör pencere analizi.
(1) #123.23M-#128.058M arası imaj okumalarının bölge/kayıt dağılımı — anahtara ne besleniyor?
(2) walk girdi akışı: 0x10615f1e flip'i çöküşüne kadar ne oldu?
(3) keylog: walk başlangıcındaki anahtar durumu + flip sonrası ilk değişimler."""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
print(f"kdf_reads: {len(kr):,} kayıt #{kr[0][0]:,}..#{kr[-1][0]:,}")
print(f"keylog: {len(kl):,} kayıt #{kl[0][0]:,}..#{kl[-1][0]:,}")

# 1) Bölge dağılımı (64KB sayfalar) — kör pencerede
sayfa = Counter(((r[1] >> 16) << 16) for r in kr)
print("\n=== KDF OKUMA SAYFALARI (kör pencere #123.23M-#128.06M) ===")
for p, n in sayfa.most_common(20):
    print(f"  0x{p:08x}: {n:,}")

# 2) Zaman-bölge matrisi: hangi fazda hangi bölge okundu?
# Fazlar: kontrol-sonrası (#123.23M-#127M), son-faz (#127M-#128.057M), walk (#128.058M+)
fazlar = [(123230000, 127000000, 'kontrol-sonrası'), (127000000, 128057000, 'son-faz')]
matris = defaultdict(Counter)
for r in kr:
    for lo, hi, ad in fazlar:
        if lo <= r[0] < hi:
            matris[ad][((r[1] >> 16) << 16)] += 1
            break
print("\n=== FAZ × SAYFA MATRİSİ ===")
for faz in ['kontrol-sonrası', 'son-faz']:
    print(f"\n{faz}:")
    for p, n in matris[faz].most_common(12):
        print(f"  0x{p:08x}: {n:,}")

# 3) walk akışı: 0x10615xxx okumaları zaman sırası (flip sonrası)
walk = [r for r in kr if 0x10615000 <= r[1] < 0x10620000]
print(f"\n=== WALK BÖLGESİ OKUMALARI: {len(walk)} ===")
print("ilk 8:")
for r in walk[:8]:
    print(f"  #{r[0]:,} 0x{r[1]:08x} = 0x{r[2]&M32:08x} (okuyucu 0x{r[3]:08x})")

# 4) keylog son kayıtlar (çöküş öncesi — flip'in anahtara etkisi)
print(f"\n=== KEYLOG SON 12 (çöküş @#128,058,031) ===")
for r in kl[-12:]:
    print(f"  #{r[0]:,}: yazar=0x{r[1]:08x} EBX←0x{r[2]:08x} ESI=0x{r[3]:08x} EBP=0x{r[4]:08x}")

# 5) v377b ile walk-öncesi anahtar karşılaştırması:
# v377b'de #128,058,017 civarı EBX neydi? v378a'da aynı talimatlarda ne?
vb = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
print("\n=== v378a vs v377b: walk penceresi (#128,057,900-#128,058,100) EBX ===")
for etiket, log in [('v378a', kl), ('v377b', vb)]:
    pencere = [r for r in log if 128057900 <= r[0] <= 128058100]
    print(f"{etiket}: {len(pencere)} kayıt")
    for r in pencere[:6]:
        print(f"  #{r[0]:,}: EBX←0x{r[2]:08x} (yazar 0x{r[1]:08x})")
