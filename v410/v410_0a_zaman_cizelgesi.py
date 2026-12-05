#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-0a — CRC SÜPÜRME ZAMAN ÇİZELGESİ (v408k2 mevcut veriden)
================================================================
Soru (kullanıcı V410 önerisi): "budget ~45M — süpürme bitince (≈#42M) VM
ne yapar?" — ancak v408k2 (113M bütçe) verisi 161 yazımın #840k-#112.87M
arasında yayıldığını gösteriyor. Bu betik:
  1. 161 yazımın insn dağılımını ve gerçek süpürme-sonunu belirler
  2. 62.6M'lik yazımsız boşluğun (#29.3M-#91.9M) kimliğini mevcut
     dökümlerden (son_okuma/son_yazma/sayfa) çıkarır
  3. v410k1/v410k2 IZP pencerelerini tasarlar
Çıktı: work/v392/v410_0a_zaman_cizelgesi.json"""
import json
import os
from collections import Counter

W = '/home/z/my-project/work/v387'   # v408k2 (113M bütçe) çıktıları
OUT = '/home/z/my-project/work/v392'
os.makedirs(OUT, exist_ok=True)

cw = json.load(open(f'{W}/v408k2_crc_write.json'))
insns = sorted(r[0] for r in cw)
rec = {r[0]: r for r in cw}

# --- 1. dağılım ---
bol = {}
onceki = None
for i, t in enumerate(insns):
    bol[i + 1] = t

# boşluk analizi
gaps = []
for a, b in zip(insns, insns[1:]):
    gaps.append((b - a, a, b))
gaps.sort(reverse=True)

# yazımların hangisi boşluk öncesi/sonrası
buyuk_bosluk = gaps[0]
g_irq, g_start, g_end = buyuk_bosluk
oncesi = [t for t in insns if t <= g_start]
sonrasi = [t for t in insns if t >= g_end]
print(f"161 yazım: ilk=#{insns[0]} son=#{insns[-1]}")
print(f"EN BÜYÜK BOŞLUK: {g_irq/1e6:.1f}M insn — yazım#{len(oncesi)} (#{g_start}) ile yazım#{len(oncesi)+1} (#{g_end}) arası")
print(f"  boşluk öncesi: {len(oncesi)} yazım (#840k-#{g_start})")
print(f"  boşluk sonrası: {len(sonrasi)} yazım (#{g_end}-#{insns[-1]})")
print(f"  ikinci büyük boşluk: {gaps[1][0]/1e6:.2f}M (#${gaps[1][1]}→#{gaps[1][2]})")

# bölge uçları (alan6) — boşluk çevresinde ne değişti?
print("\nboşluk çevresi yazımları (insn, crc, bölge-ucu, vm-düğüm):")
for t in oncesi[-3:] + sonrasi[:3]:
    r = rec[t]
    print(f"  #{t}: crc={r[4]} uç={r[5]} düğüm={r[9]}")

# alan anlamları: 12 alanın benzersizlik tarayı
print("\nalan profilleri (161 kayıt):")
for k in range(12):
    vals = [r[k] for r in cw]
    uniq = len(set(map(str, vals)))
    ornek = list(dict.fromkeys(map(str, vals)))[:3]
    print(f"  alan{k}: benzersiz={uniq} örnek={ornek}")

# --- 2. boşluk sırasında ne oldu? (mevcut dökümlerden) ---
# son_okuma / son_yazma: (insn, addr, size, value, eip) biçimi varsayılan — yapına bak
def yukle(ad):
    p = f'{W}/v408k2_{ad}.json'
    if not os.path.exists(p):
        return None
    return json.load(open(p))

okuma = yukle('son_okuma')
yazma = yukle('son_yazma')
print(f"\nson_okuma: {type(okuma)} len={len(okuma) if okuma is not None else 0}")
print(f"son_yazma: {type(yazma)} len={len(yazma) if yazma is not None else 0}")
if okuma:
    print('  okuma ilk kayıt:', okuma[0])
if yazma:
    print('  yazma ilk kayıt:', yazma[0])

# boşluk penceresindeki olaylar
def pencereye(kayit, lo, hi, insn_idx=0):
    if not kayit:
        return []
    return [r for r in kayit if lo <= (r[insn_idx] if isinstance(r[insn_idx], int) else int(r[insn_idx])) <= hi]

if okuma:
    oo = pencereye(okuma, g_start, g_end)
    print(f"\nboşluk içi okuma olayı: {len(oo)}")
    if oo:
        eips = Counter(str(r[-1]) for r in oo)
        print('  en sık okuyucu EIP:', eips.most_common(8))
        addr = Counter(str(r[1]) for r in oo)
        print('  en sık okunan adres:', addr.most_common(8))
if yazma:
    yy = pencereye(yazma, g_start, g_end)
    print(f"boşluk içi yazma olayı: {len(yy)}")
    if yy:
        eips = Counter(str(r[-1]) for r in yy)
        print('  en sık yazıcı EIP:', eips.most_common(8))
        addr = Counter(str(r[1]) for r in yy)
        print('  en sık yazılan adres:', addr.most_common(8))

# son-yazım sonrası (post-sweep) penceresi: #112.87M-113M
post_lo = insns[-1]
if okuma:
    po = pencereye(okuma, post_lo, 113_000_000)
    print(f"\nson-yazım sonrası okuma ({len(po)}):")
    if po:
        eips = Counter(str(r[-1]) for r in po)
        print('  EIP:', eips.most_common(10))
        ad = Counter(str(r[1]) for r in po)
        print('  adres:', ad.most_common(10))
if yazma:
    py = pencereye(yazma, post_lo, 113_000_000)
    print(f"son-yazım sonrası yazma ({len(py)}):")
    if py:
        eips = Counter(str(r[-1]) for r in py)
        print('  EIP:', eips.most_common(10))
        ad = Counter(str(r[1]) for r in py)
        print('  adres:', ad.most_common(10))

# --- 3. koşu penceresi önerisi ---
oneri = {
    'v410k1': {
        'amac': 'süpürme-sonrası tüketici — son yazım #112,868,645 sonrası VM davranışı',
        'butce': 120_000_000,
        'izp': [112_800_000, 114_400_000],
        'izpmax': 1_600_000,
        'crcwrite': '0x106141e9',
        'okp': [0x10550000, 0x10c00320]
    },
    'v410k2': {
        'amac': 'boşluk-girişi — yazım#55 (#29,322,267) sonrası geçiş: VM neye döner?',
        'butce': 30_500_000,
        'izp': [29_310_000, 29_470_000],
        'izpmax': 170_000,
        'crcwrite': '0x106141e9',
        'okp': [0x10550000, 0x10c00320]
    },
    'v410k3_opsiyonel': {
        'amac': 'boşluk-çıkışı — yazım#56 (#91,935,894) öncesi: süpürmeye dönüş nasıl?',
        'butce': 92_500_000,
        'izp': [91_900_000, 92_060_000],
        'izpmax': 170_000
    }
}
json.dump({
    'yazim_ilk': insns[0], 'yazim_son': insns[-1], 'yazim_sayi': len(insns),
    'buyuk_bosluk': {'aralik': g_irq, 'baslangic': g_start, 'bitis': g_end,
                     'oncesi_yazim': len(oncesi), 'sonrasi_yazim': len(sonrasi)},
    'ikinci_bosluk': {'aralik': gaps[1][0], 'baslangic': gaps[1][1], 'bitis': gaps[1][2]},
    'oneri': oneri
}, open(f'{OUT}/v410_0a_zaman_cizelgesi.json', 'w'), indent=1)
print('\n→', f'{OUT}/v410_0a_zaman_cizelgesi.json')
