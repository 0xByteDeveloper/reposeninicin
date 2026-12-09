#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-3: Y-TABLOSU b198-b419 — İKİNCİ BÖLGE KOŞULU.

V436-2b: çizelge @0x1074848f, blok başına 12 bayt (A, X, Y haneleri),
b120'den itibaren. Yürüyüş bölgesi b133-b197'yi tüketti (A-çizelge 65/65).
V445 önerisi: 'çizelge b198-b419 girişleri tüketilmedi — ikinci bölge
koşulu var mı?'

BU BETİK:
  1) çizelgeyi b120'den itibaren uçlarına kadar döker (geçerlilik maskesi:
     A hanesi imaj aralığında RVA benzeri mi, X/Y haneleri sıfır-dışı mı);
  2) çizelgenin TOPLAM uzunluğunu belirler (kaç blok girişi var?);
  3) b198-b419 girişlerinin istatistiksel profili (A dağılımı — gerçek
     adres ailesi mi, rastgele mi);
  4) v445u1 izinden: yeni faz (stack-VM + mesaj üretimi) bu çizelge
     bölgesini OKUDU mu? (olay_okuma + iz EIP'leri çapraz);
  5) b133-b197 A-haneleriyle b198+ A-hanelerinin DAĞILIM KARŞILAŞTIRMASI
     (aynı üretici süreç mi — ikinci bölge aynı formülle mi üretilmiş?).

Çıktı: v446_3_y_tablo_b198.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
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


TABLO = 0x1074848f

# ---- 1) çizelge dökümü: b120..b520 (uzun ta) ----
girdiler = []
for k in range(120, 521):
    ad = TABLO + 12 * (k - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    girdiler.append({'blok': k, 'adres': hex(ad), 'A': a, 'X': x, 'Y': y})

# geçerlilik: haneler anahtar-benzeri (0 olmayan, yüksek entropili) mi?
# çizelge dışı veri: ardışık sıfırlar / küçük değerler / tekrar desenleri
def gecerli(g):
    a, x, y = g['A'], g['X'], g['Y']
    if a == 0 and x == 0 and y == 0:
        return False
    # tamamen sıfır-hane → kesin dışarı
    if a == 0 or x == 0:
        return False
    # aşırı küçük değerler (düz veri göstergesi)
    if a < 0x10000 and x < 0x10000 and y < 0x10000:
        return False
    return True

gecerli_seri = 0
son_gecerli = None
for g in girdiler:
    if gecerli(g):
        gecerli_seri += 1
        son_gecerli = g['blok']

print('1) çizelge girişleri: b120-b520 · geçerli (anahtar-benzeri): '
      f"{sum(1 for g in girdiler if gecerli(g))}")
print(f"   son geçerli blok: b{son_gecerli}")

# seri biter nokta: b120'den art arda geçerlilik nerede bozulur?
seri_son = 120
for g in girdiler:
    if gecerli(g):
        seri_son = g['blok']
    elif g['blok'] > 197:
        break
print(f'   b120den itibaren kesintisiz seri son bloğu: b{seri_son}')

# ---- 2) bölge profilleri ----
def profil(blok_aralik):
    alt, ust = blok_aralik
    dil = [g for g in girdiler if alt <= g['blok'] <= ust]
    a_deger = [g['A'] for g in dil]
    return {
        'aralik': [alt, ust], 'n': len(dil),
        'gecerli_A': sum(1 for g in dil if gecerli(g)),
        'A_min': hex(min(a_deger)) if a_deger else None,
        'A_maks': hex(max(a_deger)) if a_deger else None,
        'X_sifir_olmayan': sum(1 for g in dil if g['X'] != 0),
        'Y_sifir_olmayan': sum(1 for g in dil if g['Y'] != 0),
        'ilk_5': [{'b': g['blok'], 'A': hex(g['A']), 'X': hex(g['X']),
                   'Y': hex(g['Y'])} for g in dil[:5]],
        'son_5': [{'b': g['blok'], 'A': hex(g['A']), 'X': hex(g['X']),
                   'Y': hex(g['Y'])} for g in dil[-5:]],
    }

p_yuruyus = profil((133, 197))     # tüketilen bölge
p_sonrasi = profil((198, 299))     # ilk tüketilmemiş bölge
p_sonrasi2 = profil((300, 419))    # uzak bölge
p_uc = profil((420, 520))          # çizelge ucu ötesi (kontrol)
print(f"2) b133-b197: geçerli {p_yuruyus['gecerli_A']}/{p_yuruyus['n']}")
print(f"   b198-b299: geçerli {p_sonrasi['gecerli_A']}/{p_sonrasi['n']}")
print(f"   b300-b419: geçerli {p_sonrasi2['gecerli_A']}/{p_sonrasi2['n']}")
print(f"   b420-b520: geçerli {p_uc['gecerli_A']}/{p_uc['n']} (uç kontrolü)")

# ---- 3) izden çizelge okuma testi ----
# olay_okuma: (insn, eip, adres, boyut, deger) kayıtları — b198+ bölgesi
# [TABLO+12*78, TABLO+12*300) okundu mu?
bolge_lo = TABLO + 12 * (198 - 120)
bolge_hi = TABLO + 12 * (420 - 120)
okuma = json.load(open(f'{W}/v445u1_olay_okuma.json'))
print(f'3) olay_okuma: {len(okuma):,} kayıt — taranıyor...')
okunan_bolge = []
for r in okuma:
    # format: [insn, '0xADRES', '0xDEGER', '0xEIP'] — hex string alanlar
    if isinstance(r, dict):
        ad = int(str(r.get('adres', '0')), 16)
        ins = r.get('insn', 0)
        eip = int(str(r.get('eip', '0')), 16)
    else:
        ins = r[0]
        ad = int(r[1], 16) if isinstance(r[1], str) else r[1]
        eip = int(r[3], 16) if isinstance(r[3], str) else r[3]
    if bolge_lo <= ad < bolge_hi:
        okunan_bolge.append((ins, eip, ad))
print(f'   b198-b419 bölgesi okuma: {len(okunan_bolge)}')
if okunan_bolge:
    for (ins, eip, ad) in okunan_bolge[:10]:
        print(f'     insn {ins:,} · eip 0x{eip:08x} · adres 0x{ad:08x}')

# tüketilen bölge kontrolü (b133-b197 okundu mu — beklenen: EVET, yürüyüşte)
tuketilen_okuma = 0
for r in okuma:
    if isinstance(r, dict):
        ad = int(str(r.get('adres', '0')), 16)
    else:
        ad = int(r[1], 16) if isinstance(r[1], str) else r[1]
    if TABLO + 12 * (133 - 120) <= ad < TABLO + 12 * (198 - 120):
        tuketilen_okuma += 1
print(f'   b133-b197 bölgesi okuma: {tuketilen_okuma} (yürüyüşte okunmuş olmalı)')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tablo_taban': hex(TABLO),
    'giris_format': '12 bayt (A, X, Y) · blok başına',
    'seri_son_blok': seri_son,
    'son_gecerli_blok': son_gecerli,
    'profil_tuketilen': p_yuruyus,
    'profil_b198_b299': p_sonrasi,
    'profil_b300_b419': p_sonrasi2,
    'profil_b420_b520': p_uc,
    'b198_b419_okuma_sayisi': len(okunan_bolge),
    'b198_b419_okuma_ornek': [
        {'insn': i, 'eip': hex(e), 'adres': hex(a)}
        for (i, e, a) in okunan_bolge[:10]],
    'b133_b197_okuma_sayisi': tuketilen_okuma,
}
json.dump(SONUC, open(f'{W}/v446_3_y_tablo_b198.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v446_3_y_tablo_b198.json')
