#!/usr/bin/env python3
"""V380 Analiz E: döngü çıkışı + geçiş fazı + üretilen tablo.
  E1) tam döngü sayısı ve kesin çıkış anı (yazar dizisi bozulması)
  E2) geçiş fazı profili (#127.2M-#128.05M): ESI bölge, benzersiz yazar, EBX evrimi
  E3) olay_okuma: çevrim-içi yığın OKUMA seti değişmezliği + ilerleyen bölge okunuyor mu
  E4) üretilen tablo: 0x2f71e0-0x2f7400 bölgesine yazılan değerlerin zaman serisi
"""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))   # [insn, addr, value, eip]
yw = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))   # [insn, addr, sz, DEĞER, EIP]
print(f"olay_okuma: {len(yo):,}  #{int(yo[0][0]):,} → #{int(yo[-1][0]):,}")

sf = [r for r in kl if 124_000_000 <= r[0] <= 127_400_000]
eips = [r[1] for r in sf]
hedef = tuple(eips[:300])
periyot = 1096
# E1: kaç tam döngü sonra dizi bozuluyor?
son_tam = 0
k = 1
while k * periyot + 300 <= len(eips):
    if tuple(eips[k*periyot:k*periyot+300]) == hedef:
        son_tam = k
        k += 1
    else:
        break
print(f"E1) tam döngü sayısı (dizi bozulmadan): {son_tam}")
bozulma_insn = sf[son_tam * periyot][0]
print(f"    son tam döngü sonu ≈ #{bozulma_insn:,}")
# döngü başlangıcından geriye: ilk döngü başı
ilk_dongu_basi = sf[0][0] - (sf[periyot][0] - sf[0][0]) * 0  # zaten #124.0M
# gerçek döngü-1'in başı: sabit faz başında (#123.4M) — keylog'dan bul
tumu = [r for r in kl if 123_300_000 <= r[0] <= 127_400_000]
te = [r[1] for r in tumu]
# hedef diziyi tüm keylog'da ara (ilk ve son eşleşme)
eslesme = [i for i in range(len(te) - 300) if tuple(te[i:i+300]) == hedef]
if eslesme:
    print(f"    döngü imzası keylog'da {len(eslesme)} kez: ilk #{tumu[eslesme[0]][0]:,}, son #{tumu[eslesme[-1]][0]:,}")
    gercek_dongu_sayisi = (eslesme[-1] - eslesme[0]) / periyot
    print(f"    gerçek döngü sayısı: {gercek_dongu_sayisi:.1f}")

# E2: geçiş fazı profili
print(f"\nE2) GEÇİŞ FAZI PROFİLİ (50k kova)")
g = [r for r in kl if 127_100_000 <= r[0] <= 128_060_000]
kova = defaultdict(lambda: {'S': 0, 'I': 0, 'diger': 0, 'benzersiz': set(), 'ebx_ilk': None, 'ebx_son': None})
for n, eip, ebx, esi, ebp in g:
    b = n // 50_000
    kv = kova[b]
    if 0x2f0000 <= esi < 0x300000: kv['S'] += 1
    elif 0x10000000 <= esi < 0x11000000: kv['I'] += 1
    else: kv['diger'] += 1
    kv['benzersiz'].add(eip)
    if kv['ebx_ilk'] is None: kv['ebx_ilk'] = ebx
    kv['ebx_son'] = ebx
for b in sorted(kova):
    kv = kova[b]
    n0 = b * 50_000
    print(f"  #{n0:,}: S={kv['S']:4} İ={kv['I']:4} diğer={kv['diger']:3} benzersiz-yazar={len(kv['benzersiz']):4} EBX {kv['ebx_ilk']:#x}→{kv['ebx_son']:#x} {'DEĞİŞTİ' if kv['ebx_ilk']!=kv['ebx_son'] else 'sabit'}")

# E3: çevrim-içi yığın okuma seti değişmezliği
CEV = 33_488
cev1 = (127_118_852, 127_152_340)
cev2 = (127_152_340, 127_185_828)
def okuma_seti(a, b):
    return Counter(int(ad, 16) for insn, ad, v, e in yo if a <= int(insn) < b and 0x2f0000 <= int(ad, 16) < 0x300000)
o1, o2 = okuma_seti(*cev1), okuma_seti(*cev2)
print(f"\nE3) çevrim-1 yığın okuma: {sum(o1.values()):,} okuma, {len(o1)} adres")
print(f"    çevrim-2 yığın okuma: {sum(o2.values()):,} okuma, {len(o2)} adres")
ayni_ad = set(o1) == set(o2)
print(f"    adres SETİ aynı: {ayni_ad}")
fark_ad = set(o1) ^ set(o2)
if fark_ad:
    print(f"    farklı adresler: {[hex(a) for a in sorted(fark_ad)][:20]}")
# okunan ADRESLER hangi aralıkta? üretilen tablo bölgesi (0x2f71e0+) okunuyor mu?
okunan_aralik = (min(o1), max(o1))
print(f"    okuma aralığı: {okunan_aralik[0]:#x} - {okunan_aralik[1]:#x}")
tablo_okuma = [a for a in o1 if 0x2f71e0 <= a <= 0x2f7400]
print(f"    tablo bölgesi (0x2f71e0-0x2f7400) okuma: {len(tablo_okuma)} adres")

# E4: üretilen tablo zaman serisi
print(f"\nE4) ÜRETİLEN TABLO (0x2f71e0-0x2f7400 yazmaları, zaman sırasıyla)")
kayit = [(int(insn), int(ad, 16), int(v, 16)) for insn, ad, sz, v, e in yw if 0x2f71e0 <= int(ad, 16) <= 0x2f7400]
kayit.sort()
print(f"    toplam {len(kayit)} yazma")
for insn, ad, v in kayit[:40]:
    print(f"    #{insn:,}  [{ad:#x}] ← {v:#x}")
