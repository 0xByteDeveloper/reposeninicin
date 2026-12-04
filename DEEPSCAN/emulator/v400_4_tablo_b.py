#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-4b: MESAJ-TABLOSU TAM ENVANTER + İŞARETÇİ ARAMASI (Görev 4 B/C/D/E).
A'da kanıtlanan işaretleyici biçimi: u16 @ blok_VA-2 = taban|ID,
   taban = (SEED & 0xFFFF) ^ 0x42 (iki görüntüde de doğrulandı).
B) TAM ENVANTER: .UzA2/.retard1 üzerinde işaretleyici-değerli KONUMLARın tam
   taraması (taban|ID, ID 0..31 — bayt-hizalı iki parite) → her adayın ardından
   j0=0 geçerli blok var mı (≥6 birim yazdırılabilir) → GERÇEK tablo girişleri
C) ID uzayı: hangi ID'ler dolu, boş slot var mı; aynı ID'li blok çiftleri
D) İŞARETÇİ TABLOSU: 12 blok VA'sının (ve RVA/VA±1/VA-2 varyantlarının) u32 LE
   olarak TÜM dosyada aranması → tablo girişi kanıtı
E) bloklar-arası mesafe ve sıralama analizi
"""
import struct
import json
from collections import defaultdict

import numpy as np

WORK = '/home/z/my-project/work'
SING_SEED = 0x343c3dc2
MOB_SEED = 0x37a93a62
SING_TABAN = (SING_SEED & 0xFFFF) ^ 0x42   # 0x3d80
MOB_TABAN = (MOB_SEED & 0xFFFF) ^ 0x42     # 0x3a20

SING_BOL = {'.text': (0x10001000, 0x84f64, 0x6f1800),
            '.rdata': (0x10086000, 0xd29c8, 0x776800),
            '.data': (0x10159000, 0x5c23c, 0x849200),
            '.UzA0': (0x101b6000, 0x34e883, 0x8a4c00),
            '.UzA1': (0x10505000, 0x764, 0x8a4800),
            '.UzA2': (0x10506000, 0x6f01b0, 0xc00)}
MOB_BOL = {'.text': (0x10001000, 0x109a21, 0x6b1000),
           '.rdata': (0x1010b000, 0x27642, 0x7bac00),
           '.data': (0x10133000, 0x20734, 0x7e2400),
           '.retard0': (0x10154000, 0x3fbe0d, 0x800e00),
           '.retard1': (0x10550000, 0x6b0320, 0x400)}
SING_F = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()

BILINEN = {
    'SING': [('file-corrupted', 0x10ae1b4a, 4), ('debugger', 0x10bdfb03, 3),
             ('procedure', 0x105ef582, 22), ('ordinal', 0x10621772, 22),
             ('init', 0x10b8c784, 11), ('vm', 0x10ab073b, 17)],
    'MOB': [('file-corrupted', 0x10ba4c6b, 4), ('debugger', 0x1075e620, 3),
            ('procedure', 0x10768e00, 22), ('ordinal', 0x105ac74e, 22),
            ('init', 0x1056de19, 11), ('vm', 0x10b7be17, 17)],
}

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


def yazilabilir(pt_u16):
    lo = pt_u16 & np.uint16(0xFF)
    hi = pt_u16 >> np.uint16(8)
    return (hi == 0) & (((lo >= 0x20) & (lo <= 0x7E)) | (lo == 9) | (lo == 10) | (lo == 13))


def blok_kosu(dosya, bol, va_blok, seed, maks=512):
    """blok VA'sından (bayt-hizalı) j0=0 çözümle → koşu uzunluğu.
    DÜZELTME: ct birimleri BLOK-KENDİ-hizalıdır (raw blok VA'sından başlar) —
    bölüm-hizalı parite kaydırması YANLIŞTI (tek-parite bloklar düşüyordu)."""
    va0, vs, ra = bol
    off = va_blok - va0
    kd = K_dizi(maks + 4, seed)
    raw = dosya[ra + off: ra + off + 2 * maks]
    n = min(len(raw) // 2, maks)
    ct = np.frombuffer(raw[:n * 2], dtype='<u2').copy()
    pt = ~(ct[:n] ^ kd[:n]) & np.uint16(0xFFFF)
    y = yazilabilir(pt)
    ko = 0
    while ko < len(y) and y[ko]:
        ko += 1
    return ko


# ---------- B) İŞARETLEYİCİLİ KONUMLARIN TAM TARAMASI ----------
R('=' * 78)
R('B) İŞARETLEYİCİ KONUMLARI (taban|ID) + ARDINDAN GEÇERLİ BLOK — TAM ENVANTER')
envanter = {}
for img, dosya, bol_adi, seed, taban in (('SING', SING_F, '.UzA2', SING_SEED, SING_TABAN),
                                         ('MOB', MOB_F, '.retard1', MOB_SEED, MOB_TABAN)):
    bol = (SING_BOL if img == 'SING' else MOB_BOL)[bol_adi]
    va0, vs, ra = bol
    raw = dosya[ra:ra + vs]
    # bayt-hizalı u16 okuma (iki parite tek geçişte): konum p → u16 = raw[p] | raw[p+1]<<8
    arr = np.frombuffer(raw[:len(raw) // 2 * 2], dtype=np.uint8)
    u16_c = arr[0::2].astype(np.uint16) | (arr[1::2].astype(np.uint16) << 8)   # çift ofsetler
    u16_t = arr[1:-1:2].astype(np.uint16) | (arr[2::2].astype(np.uint16) << 8)  # tek ofsetler
    kayitlar = []
    for i in range(32):
        hedef = np.uint16(taban | i)
        # çift
        for p in np.nonzero(u16_c == hedef)[0]:
            kayitlar.append((2 * int(p), i))
        for p in np.nonzero(u16_t == hedef)[0]:
            kayitlar.append((2 * int(p) + 1, i))
    kayitlar.sort()
    R(f'{img} {bol_adi}: taban|ID aday konumu {len(kayitlar):,} (ID 0..31, iki parite)')
    gecerli = []
    for p, i in kayitlar:
        va_blok = va0 + p + 2
        if va_blok + 16 >= va0 + vs:
            continue
        ko = blok_kosu(dosya, bol, va_blok, seed)
        if ko >= 6:
            gecerli.append((p, i, va_blok, ko))
    R(f'  ardından ≥6 birim geçerli blok: {len(gecerli)}')
    for p, i, va_blok, ko in gecerli:
        R(f'    konum=0x{p:06x} VA=0x{va_blok:08x} ID={i:2d} koşu={ko}')
    envanter[img] = gecerli

# ---------- C) ID UZAYI ----------
R('')
R('C) ID UZAYI ANALİZİ')
for img in ('SING', 'MOB'):
    idler = defaultdict(list)
    for p, i, va_blok, ko in envanter[img]:
        idler[i].append((va_blok, ko))
    dolu = sorted(idler.keys())
    R(f'{img}: dolu ID={dolu} · toplam giriş={sum(len(v) for v in idler.values())} · '
      f'boş ID={[i for i in range(32) if i not in idler]}')
    for i in dolu:
        for va_blok, ko in idler[i]:
            ad = next((a for a, v, _ in BILINEN[img] if v == va_blok), 'YENİ')
            R(f'   ID={i:2d} VA=0x{va_blok:08x} koşu={ko:3d} {ad}')

# ---------- D) İŞARETÇİ TABLOSU ARAMASI ----------
R('')
R('D) İŞARETÇİ TABLOSU ARAMASI — blok VA/u32 varyantları tüm dosyada')
for img, dosya, bol_tab in (('SING', SING_F, SING_BOL), ('MOB', MOB_F, MOB_BOL)):
    BASE = 0x10000000
    hitler = []
    for ad, va, _id in BILINEN[img]:
        for etiket, deger in (('VA', va), ('RVA', va - BASE), ('VA-2', va - 2), ('VA+1', va + 1)):
            pat = struct.pack('<I', deger)
            pos = 0
            say = 0
            while True:
                pos = dosya.find(pat, pos)
                if pos < 0:
                    break
                # hangi bölümde?
                b = next((bn for bn, (bva, bvs, bra) in bol_tab.items()
                          if bva <= BASE + (pos if pos > 0x400 else 0) + 0 or False), '?')
                hitler.append((ad, etiket, deger, pos, say))
                say += 1
                pos += 1
    # bölüm ataması düzgün yap
    R(f'{img}:')
    for ad, etiket, deger, pos, say in hitler:
        bolum = '?'
        for bn, (bva, bvs, bra) in bol_tab.items():
            if bra <= pos < bra + bvs:
                bolum = bn
                break
        va_hit = BASE + (pos - bra) + bva if bolum != '?' else 0
        R(f'   {ad:14s} {etiket}=0x{deger:08x} dosya+0x{pos:06x} ({bolum})'
          + (f' VA≈0x{va_hit:08x}' if bolum != '?' else ''))

json.dump({'rapor': RAP, 'envanter': {k: [(hex(p), i, hex(v), ko) for p, i, v, ko in v]
                                      for k, v in envanter.items()},
           'taban': {'SING': hex(SING_TABAN), 'MOB': hex(MOB_TABAN),
                     'formul': '(SEED & 0xFFFF) ^ 0x42'}},
          open(f'{WORK}/v380/v400_4b_tablo.json', 'w'), indent=1)
R('')
R('B/C/D tamam → v400_4b_tablo.json')
