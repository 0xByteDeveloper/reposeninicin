#!/usr/bin/env python3
"""V380 Analiz B (YENİDEN): KÖR PENCERE FAZ HARİTASI — v378a kdf_reads + keylog.
Kör pencere = #123.2M-#128.05M (v378a kdf_reads 167,423 okuma + keylog 159,939 yazar).
Adımlar:
  B1) okuma profili zaman-haritası (200k-insn kovaları × adres-küme)
  B2) keylog ESI dağılımı zamanla (yığın-bölgesi vs imaj-bölgesi yazarları)
  B3) faz sınırları + süreklilik
"""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
print(f"kdf_reads: {len(kr):,} okuma  #{kr[0][0]:,} → #{kr[-1][0]:,}")
print(f"keylog:    {len(kl):,} yazar  #{kl[0][0]:,} → #{kl[-1][0]:,}")

# ---- B1: 200k-insn kovaları × adres-küme profili ----
KOVA = 200_000
kova_okuma = defaultdict(Counter)
for insn, addr, value, eip in kr:
    kume = addr & 0xFFF00000
    kova_okuma[insn // KOVA][kume] += 1

print(f"\n=== B1: OKUMA PROFİLİ ZAMAN-HARİTASI (200k kova, en sık 5 küme) ===")
onceki_imza = None
faz_baslangic = None
for k in sorted(kova_okuma):
    imza = tuple(sorted(kova_okuma[k].items(), key=lambda x: -x[1])[:5])
    imza_k = tuple(x[0] for x in imza)
    toplam = sum(kova_okuma[k].values())
    if imza_k != onceki_imza:
        insn0 = k * KOVA
        if onceki_imza is not None:
            print(f"    ↑ faz değişimi")
        print(f"  kova #{insn0:,}-{insn0+KOVA:,} (toplam {toplam:,}): " +
              ", ".join(f"{a:#x}×{c}" for a, c in imza))
        onceki_imza = imza_k

# ---- B2: keylog ESI dağılımı (yığın 0x2f0000-0x300000 vs imaj) ----
def esi_bolge(esi):
    if 0x2f0000 <= esi < 0x300000: return 'YIĞIN'
    if 0x10000000 <= esi < 0x11000000: return 'İMAJ'
    return f'diğer({esi>>20:#x}x)'

kova_yazar = defaultdict(Counter)
for n, eip, ebx, esi, ebp in kl:
    kova_yazar[n // KOVA][esi_bolge(esi)] += 1

print(f"\n=== B2: KEYLOG ESI BÖLGESİ ZAMAN-HARİTASI (200k kova) ===")
print(f"{'kova':>12} {'YIĞIN':>8} {'İMAJ':>8} {'diğer':>8}")
for k in sorted(kova_yazar):
    c = kova_yazar[k]
    insn0 = k * KOVA
    diger = sum(v for kk, v in c.items() if kk not in ('YIĞIN', 'İMAJ'))
    print(f"#{insn0:>11,} {c.get('YIĞIN',0):>8} {c.get('İMAJ',0):>8} {diger:>8}")

# ESI alt-bölge dağılımı (yığın yazarları hangi aralıkta?)
yigin_esi = [esi for n, eip, ebx, esi, ebp in kl if 0x2f0000 <= esi < 0x300000]
if yigin_esi:
    print(f"\nyığın-ESI yazarları: {len(yigin_esi):,}, aralık {min(yigin_esi):#x} - {max(yigin_esi):#x}")
    print(f"yığın-ESI histogram (4KB sayfa): {Counter(e >> 12 for e in yigin_esi).most_common(8)}")

imaj_esi = [esi for n, eip, ebx, esi, ebp in kl if 0x10000000 <= esi < 0x11000000]
if imaj_esi:
    print(f"imaj-ESI yazarları: {len(imaj_esi):,}, aralık {min(imaj_esi):#x} - {max(imaj_esi):#x}")
    print(f"imaj-ESI histogram (1MB): {Counter(e >> 20 for e in imaj_esi).most_common(8)}")
