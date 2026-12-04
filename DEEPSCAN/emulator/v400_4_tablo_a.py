#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-4: MESAJ-TABLOSU YAPISININ STATİK ÇÖZÜMLEMESİ (Görev 4).
İşaretleyici u16'lardan geriye tablo düzeni:
  A) 12 bilinen blokun (SING 6 + MOB 6) işaretleyici değerleri HAM doğrulama
     (blok öncesi 16 u16 pencere — işaretleyici konumu, ID bitleri, uzunluk alanı var mı)
  B) TAM ENVANTER: .UzA2/.retard1 üzerinde j0=0 × iki parite tam tarama (≥8 birim)
     → bilinen 6 + yeni bloklar; her blokun işaretleyicisi
  C) İŞARETLEYİCi UZAYI: taban|ID (ID 0..31) değeri taşıyan TÜM u16 konumları →
     blok başına eşleme; tablo düzeni (ardışık mı, dağınık mı)
  D) İŞARETÇİ TABLOSU ARAMASI: blok VA'larını (ve RVA'larını) u32 LE olarak tüm
     dosyada ara → tablo girişi var mı
  E) Yapısal sentez: giriş boyutu, sıralama, boş slot
"""
import struct
import json
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
SING_SEED = 0x343c3dc2
MOB_SEED = 0x37a93a62

SING_BOL = {
    '.text': (0x10001000, 0x84f64, 0x6f1800),
    '.rdata': (0x10086000, 0xd29c8, 0x776800),
    '.data': (0x10159000, 0x5c23c, 0x849200),
    '.UzA0': (0x101b6000, 0x34e883, 0x8a4c00),
    '.UzA1': (0x10505000, 0x764, 0x8a4800),
    '.UzA2': (0x10506000, 0x6f01b0, 0xc00),
}
MOB_BOL = {
    '.text': (0x10001000, 0x109a21, 0x6b1000),
    '.rdata': (0x1010b000, 0x27642, 0x7bac00),
    '.data': (0x10133000, 0x20734, 0x7e2400),
    '.retard0': (0x10154000, 0x3fbe0d, 0x800e00),
    '.retard1': (0x10550000, 0x6b0320, 0x400),
}
SING_F = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()

# V399 bilinen blokları (va, uzunluk, id-rapor)
BILINEN = {
    'SING': [
        ('file-corrupted', 0x10ae1b4a, 126, 4),
        ('debugger', 0x10bdfb03, 105, 3),
        ('procedure', 0x105ef582, 80, 22),
        ('ordinal', 0x10621772, 66, 22),
        ('init', 0x10b8c784, 23, 11),
        ('vm', 0x10ab073b, 59, 17),
    ],
    'MOB': [
        ('file-corrupted', 0x10ba4c6b, 126, 4),
        ('debugger', 0x1075e620, 105, 3),
        ('procedure', 0x10768e00, 80, 22),
        ('ordinal', 0x105ac74e, 66, 22),
        ('init', 0x1056de19, 23, 11),
        ('vm', 0x10b7be17, 59, 17),
    ],
}
TABAN = {'SING': 0x3d80, 'MOB': 0x3a20}

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def K_dizi(maks, seed):
    return np.array([(~((rol32(seed, j + 1) & 0xFFFF) + (j + 1))) & 0xFFFF
                     for j in range(maks)], dtype=np.uint16)


def bolum_ct(dosya, bol_adi, bol_tab):
    va, vs, ra = bol_tab[bol_adi]
    raw = dosya[ra:ra + (vs & ~1)]
    return va, np.frombuffer(raw, dtype='<u2').copy(), vs


def coz_birimler(ct, i, j0, maks=512):
    """i konumundan j0 ofisli çözümleme → yazdırılabilir önek uzunluğu + metin."""
    m = min(maks, len(ct) - i, len(KD_SING) - j0)
    pass


# --- A) bilinen blokların işaretleyici doğrulaması ---
R('=' * 78)
R('A) BİLİNEN 12 BLOK — İŞARETLEYİCİ HAM DOĞRULAMA (blok öncesi 12 u16)')
isaret_cizelve = []
for img, dosya, bol_adi, seed in (('SING', SING_F, '.UzA2', SING_SEED),
                                  ('MOB', MOB_F, '.retard1', MOB_SEED)):
    va0, CT, vs = bolum_ct(dosya, bol_adi, SING_BOL if img == 'SING' else MOB_BOL)
    for ad, va, uzun, id_rapor in BILINEN[img]:
        # blok VA'sı hangi parite? (u16 hizası)
        off = va - va0
        if off % 2:  # tek-parite blok → ct u16 dizisinde (off-1)/2 konumundan yüksek bayt
            i = (off - 1) // 2
            kayma = 1  # ilk karakter u16'nın yüksek baytından
        else:
            i = off // 2
            kayma = 0
        once = [int(CT[k]) for k in range(max(0, i - 12), i + (0 if kayma == 0 else 1))]
        R(f'{img} {ad:14s} VA=0x{va:08x} parite={"tek" if kayma else "çift"} '
          f'önce-12u16: {" ".join(f"{v:04x}" for v in once)}')
        isaret_cizelve.append({'img': img, 'ad': ad, 'va': va, 'uzun': uzun,
                               'id_rapor': id_rapor, 'parite': 'tek' if kayma else 'çift',
                               'once': once})

# işaretleyici = bloktan hemen önceki u16 (çift paritede CT[i-1], tekte CT[i-1])
R('')
R('A2) İŞARETLEYİCİ ÇIKARIMI + ID-BİT ANALİZİ:')
for k, e in enumerate(isaret_cizelve):
    isaret = e['once'][-1] if e['parite'] == 'çift' else e['once'][-1]
    taban = TABAN[e['img']]
    dusuk5 = isaret & 0x1F
    yuksek = isaret >> 5
    e['isaret'] = isaret
    e['dusuk5'] = dusuk5
    e['yuksek11'] = yuksek
    R(f"  {e['img']} {e['ad']:14s} işaretleyici=0x{isaret:04x} · alt-5bit={dusuk5:2d} "
      f"(rapor-ID={e['id_rapor']}) · üst-11bit={yuksek} · taban-üst={taban >> 5}")

json.dump({'rapor': RAP, 'isaret_cizelve': isaret_cizelve},
          open(f'{WORK}/v380/v400_4a_isaret.json', 'w'), indent=1)
R('')
R('A aşaması tamam → v400_4a_isaret.json')
