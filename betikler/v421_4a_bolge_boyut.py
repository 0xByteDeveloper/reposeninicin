#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-4a: BÖLGE 5-16 BOYUT ÇIKARIMI — CRC-32 YÜRÜYÜŞARAMASI
(V421 önerisi madde 3; değer-düzeyi kanıt yöntemi).

V411 formülü: CRC-32(init=0, final=not) — standart yansıtılmış çokterimli
0xEDB88320. Bölge-1 bilinen parametreleriyle (V417-4a: taban 0x105d9984 ·
boyut 0x4559 · crc 0xba42e463) doğrulanır; sonra her bölge için tabandan
ILERİ DOĞRU artımlı CRC yürüyüşü — crc'nin eşleştiği İLK (ve tüm) uzunluk =
bölge boyutu. Bu, yazma günlüğünde boyut YAZIMI olmayan bölgelerde (5-16)
boyutu DEĞER-DÜZEYİNDE kanıtlar (EIP-izleme dışı sınıf — Y328 boşluğu).

Ek hedefler:
  · bölge-6 crc=0xffffffff: boş aralık (s=0) = ~0 → 'doğrulamasız' bölge?
  · bölge-12 crc=0xbf20f499 = bölge-2 crc: farklı tabandan aynı crc →
    yeniden-doğrulama / çatlak-yeniden-imza mimarisi sorusu — aralık
    ilişkisi (kapsama? örtüşme? ayrık?) net cevap verir
  · 'son=bas+boyut' yasası (V416): son adresler yapısal sınırda mı?
"""
import json
import struct
import sys
import time

W = '/home/z/my-project/work/v393'
IMG_YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
OVERLAY = {0x10be804f: 0x09}       # Y311/V418-4d çalışma-zamanı kod-farkı
MAKS_YURUYUS = 1_200_000           # bölge-başına üst sınır (bayt)

t0 = time.time()
img = open(IMG_YOL, 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e + 6:e + 8])[0]
opts = struct.unpack('<H', img[e + 20:e + 22])[0]
so = e + 24 + opts
SEC = []
for i in range(nsec):
    s = img[so + 40 * i:so + 40 * i + 40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
    SEC.append((va, vs, ra, rs))
print(f'imaj: {len(img):,} bayt · {nsec} bölüm')

# ---- RVA → dosya-baytı eşlemesi (bölüm tabanlı; boşluk = 0) ----
def rva_bayt(rva):
    for va, vs, ra, rs in SEC:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d < rs:
                return img[ra + d]
            return 0            # virtual-size > raw-size: sıfır-dolgu
    return None                 # bölümler-dışı (başlık bölgesi dahil değil!)


def bayt(adres):
    a = adres - BASE
    if a < 0:
        return None
    if a < len(img) and not any(va <= a < va + max(vs, rs)
                                for va, vs, ra, rs in SEC):
        # bölüm-dışı AMA dosya-içi → başlık bölgesi: ham dosya baytı
        return img[a]
    b = rva_bayt(a)
    return b


# ---- CRC-32 tablosu (0xEDB88320 yansıtılmış) ----
TABLO = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TABLO.append(c)


def crc32_artimli(bas, hedef_crc, maks=MAKS_YURUYUS):
    """bas'tan ileri doğru artımlı CRC; hedefe eşleşen TÜM uzunluklar."""
    crc = 0
    eslesen = []
    tablo = TABLO
    for s in range(maks):
        b = bayt(bas + s)
        if b is None:
            break
        crc = (crc >> 8) ^ tablo[(crc ^ b) & 0xFF]
        if (crc ^ 0xFFFFFFFF) == hedef_crc:
            eslesen.append(s + 1)
    return eslesen, s


# ---- bölge tablosu (1-4: V417/V418 · 5-16: Y328) ----
bolgeler = [
    (1,  0x105d9984, 0xba42e463, 0x4559),   # bilinen — formül doğrulaması
    (2,  0x10589791, 0xbf20f499, None),
    (3,  0x106a886e, 0xc0ce978a, None),
    (4,  0x10b6e579, 0x9088cb2c, None),
    (5,  0x10735bf8, 0xb4954996, None),
    (6,  0x10c002a0, 0xffffffff, None),    # özel: crc=-1
    (7,  0x1061a30b, 0xcaf5bc0f, None),
    (8,  0x10000024, 0x8b5cdefe, None),    # PE başlığı!
    (9,  0x1073a1f0, 0xd675ed38, None),
    (10, 0x1077ac4d, 0x80542708, None),
    (11, 0x10bba168, 0xc6849549, None),
    (12, 0x105a06a7, 0xbf20f499, None),    # bölge-2 crc'si!
    (13, 0x106c4346, 0xea532b86, None),
    (14, 0x10bba12c, 0x4108f219, None),
    (15, 0x10701afd, 0xc4081fa2, None),
    (16, 0x106b3cb0, 0x0610f767, None),
]

print('\n=== BÖLGE-1 FORMÜL DOĞRULAMASI ===')
es, yuruyen = crc32_artimli(0x105d9984, 0xba42e463, maks=0x4559 + 64)
print(f'bölge-1: yürüyüş {yuruyen:,} bayt · eşleşmeler: {es}')
print(f'  bilinen boyut 0x4559 = {0x4559:,} · 0x4559 ∈ eşleşmeler: '
      f'{0x4559 in es}')

print('\n=== BÖLGE 2-16 YÜRÜYÜŞARAMASI ===')
sonuclar = []
for no, bas, crc, bilinen in bolgeler:
    if no == 1:
        es, yuruyen = crc32_artimli(bas, crc, maks=0x4559 + 64)
    else:
        es, yuruyen = crc32_artimli(bas, crc)
    boyut = bilinen if bilinen else (es[0] if es else None)
    sonuclar.append({
        'bolge': no, 'taban': hex(bas), 'crc': hex(crc),
        'boyut': boyut, 'eslesen_uzunluklar': es,
        'yuruyen_bayt': yuruyen,
        'bilinen_boyut': bilinen})
    isaret = ''
    if es:
        ilk = es[0]
        coklu = f' · ÇOKLU: {es[:6]}' if len(es) > 1 else ''
        print(f'  bölge {no:2d}: taban {bas:#x} · crc {crc:#010x} → '
              f'boyut {ilk:,} (son {bas+ilk:#x}){coklu}')
    else:
        print(f'  bölge {no:2d}: taban {bas:#x} · crc {crc:#010x} → '
              f'EŞLEŞME YOK ({yuruyen:,} bayt tarandı)')

# ---- bölge-12 / bölge-2 ilişkisi ----
print('\n=== BÖLGE-12 ↔ BÖLGE-2 İLİŞKİSİ ===')
b2 = next(r for r in sonuclar if r['bolge'] == 2)
b12 = next(r for r in sonuclar if r['bolge'] == 12)
if b2['boyut'] and b12['boyut']:
    b2s, b2e = int(b2['taban'], 16), int(b2['taban'], 16) + b2['boyut']
    b12s, b12e = int(b12['taban'], 16), int(b12['taban'], 16) + b12['boyut']
    print(f'  bölge-2 : [{b2s:#x}, {b2e:#x}) · {b2["boyut"]:,} bayt')
    print(f'  bölge-12: [{b12s:#x}, {b12e:#x}) · {b12["boyut"]:,} bayt')
    ortu = max(0, min(b2e, b12e) - max(b2s, b12s))
    print(f'  örtüşme: {ortu:,} bayt · aynı-aralık: {b2s == b12s and b2e == b12e}')
    if b2s != b12s and b2['crc'] == b12['crc']:
        print('  → FARKLI aralık + AYNI crc = kasıtlı çakışma (çatlak '
              'yeniden-imza mimarisi kanıtı)')

json.dump(sonuclar, open(f'{W}/v421_4a_bolge_boyut.json', 'w'), indent=1)
print(f'\n→ v421_4a_bolge_boyut.json · {time.time()-t0:.0f} sn')
