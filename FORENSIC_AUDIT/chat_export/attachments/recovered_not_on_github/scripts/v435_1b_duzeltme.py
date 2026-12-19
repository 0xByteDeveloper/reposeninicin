#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-1b: ETİKET DÜZELTMESİ + NİHAİ SONUÇLAR.
D-ekseni etiket kayması: iz-başı yapay yürüyüş (@101.000.001) + başlangıç
blok hesabı → +23 kayma. Çıkarılan A değerleri kronolojik b120-b147.
Bu betik:
  1) A değerlerini doğru bloklara eşler → çizelge karşılaştırması;
  2) ÖNCÜL öngörüleri (v435_pre_ongoru) ile b142-b147 karşılaştırması;
  3) b141 komit crc'sinin ÖNCÜL öngörüsüyle (0xd222926e) karşılaştırması;
  4) çapa sonuçları + Y395 bütçe kalibrasyonu (yeni rekor 59.653).
Çıktı: v435_1b_duzeltme.json (v435_1 sonucuna işlenir)
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


TABLO_B120 = 0x1074848f
d1 = json.load(open(f'{W}/v435_1_b141_test.json'))
PRE = json.load(open(f'{W}/v435_pre_ongoru.json'))

# ---- 1) A-etiket düzeltmesi ----
bantlar = [t for t in d1['tablo_ekseni']['bantlar'] if 'A' in t]
print(f'çıkarılan A bantları: {len(bantlar)} (kronolojik)')
# yapay yürüyüş bantara girmiş mi? — çıkarılan listede A_b120'den başlıyor
# mu? ilk değeri kontrol:
ilk_A = int(bantlar[0]['A'], 16)
tablo_b120 = struct.unpack('<I', oku(TABLO_B120, 4))[0]
print(f"ilk çıkarılan A: {ilk_A:#010x} · tablo b120: {tablo_b120:#010x} "
      f"{'✓ (b120 baslangicli)' if ilk_A == tablo_b120 else '✗'}")

kayma = bantlar[0]['blok'] - 120      # etiket kayması
dogru = []
for t in bantlar:
    gercek_blok = t['blok'] - kayma
    tablo_ad = TABLO_B120 + 12 * (gercek_blok - 120)
    tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
    A = int(t['A'], 16)
    uyum = A == tablo_A
    ongoru = None
    if gercek_blok >= 142:
        ong = PRE['ongoruler']['cizelge_ileri_b142_b148'].get(str(gercek_blok))
        ongoru = ong is not None and int(ong['A'], 16) == A
    dogru.append({'blok': gercek_blok, 'A': t['A'], 'tablo_A': hex(tablo_A),
                  'uyum': uyum,
                  'oncul_uyum': ongoru if gercek_blok >= 142 else None})
    isaret = '✓' if uyum else '✗✗✗'
    ek = f" · ÖNCÜL {'✓' if ongoru else '✗'}" if gercek_blok >= 142 else ''
    print(f"  b{gercek_blok}: A={A:#010x} ↔ tablo={tablo_A:#010x} {isaret}{ek}")

tam = sum(1 for x in dogru if x['uyum'])
oncul = [x for x in dogru if x['blok'] >= 142]
oncul_tam = sum(1 for x in oncul if x['oncul_uyum'])
print(f"\nA-çizelge (doğru etiketle): {tam}/{len(dogru)} · "
      f"ÖNCÜL (b142+): {oncul_tam}/{len(oncul)}")

# ---- 2) b141 komit crc vs ÖNCÜL ----
d0 = d1['donguler'][0]
crc_ongoru = PRE['ongoruler']['b141_yasa_crc']
print(f"\nb141 komit: @{d0['commit_insn']:,} · crc gerçek {d0['commit_crc']} · "
      f"ÖNCÜL öngörü {crc_ongoru} · "
      f"{'✓✓ BİREBİR' if d0['commit_crc'] == crc_ongoru else '✗'}")
print(f"b141 komit konumu: gerçek {d0['commit_insn']:,} · öngörü "
      f"{PRE['ongoruler']['b141_komit_insn']:,} · "
      f"{'✓' if d0['commit_insn'] == PRE['ongoruler']['b141_komit_insn'] else '✗'}")

# ---- 3) çapa sonuçları ----
print('\nçapalar:')
for ad, c in d1['capalar'].items():
    print(f"  {ad}: {c}")

# ---- 4) Y395 bütçe kalibrasyonu (V436) ----
son = d1['donguler'][-1]
print(f"\nson blok (b147): gövde {son['boyut']:,} — YENİ REKOR (önceki 45.024)")
b147_commit_denklem = son['yuruyus_basi'] + 16 * son['boyut'] + 5
print(f"b147 komit (denklem): {b147_commit_denklem:,}")
b148_yuruyus = b147_commit_denklem + 39_494
print(f"b148 yürüyüş-başı: {b148_yuruyus:,}")
# yeni rekorla b148 komiti en kötü:
b148_komit_enkoti = b148_yuruyus + 16 * son['boyut'] + 5
butce = b148_komit_enkoti + 50_000
print(f"b148 komit (en kötü, rekor gövde): {b148_komit_enkoti:,}")
print(f"V436 bütçe önerisi (Y385 üst-seviye): {butce:,} → {butce/1e6:.2f}M")

json.dump({
    'a_cizelge_dogru': {'tam': tam, 'toplam': len(dogru), 'bantlar': dogru},
    'oncul_b142_arti': {'tam': oncul_tam, 'toplam': len(oncul)},
    'b141_oncul': {
        'komit_ongoru': PRE['ongoruler']['b141_komit_insn'],
        'komit_gercek': d0['commit_insn'],
        'komit_uyum': d0['commit_insn'] == PRE['ongoruler']['b141_komit_insn'],
        'crc_ongoru': crc_ongoru, 'crc_gercek': d0['commit_crc'],
        'crc_uyum': d0['commit_crc'] == crc_ongoru},
    'y395_kalibrasyon': {
        'yeni_rekor_govde': son['boyut'],
        'b147_komit_denklem': b147_commit_denklem,
        'b148_yuruyus': b148_yuruyus,
        'b148_komit_enkoti': b148_komit_enkoti,
        'v436_butce': butce},
}, open(f'{W}/v435_1b_duzeltme.json', 'w'), indent=1)
print(f'→ v435_1b_duzeltme.json ({time.time()-t0:.0f} sn)')
