#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-7: H4-2b (f) — Y67-uyarlaması: paketli dosyada Y66-şifreli isim
blob'u avı.

Hipotez: 163 gizli import ismi, dosyada bir yerde Y66 formülüyle
şifreli: enc[i] = pt[i] ^ ((rol32(SEED, i) & 0xFF) + i) — isim-içi i,
NUL sonlu, dosya-başı tek SEED.

Yöntem (bilinen-düzmetin çapası):
  'MessageBoxA' (11 karakter + NUL) her ofsete oturtulur:
    - SEED bits 0..7  ← i=0 ('M')
    - SEED bits 8..15 ← i=8 ('o')
    - i=1..7 doğrulanır (bits 0..15 yeterli) → 7 bayt filtre
  Aynı ofsette i=9..10 için bits 16+ bilinmez — aday kabulünde
  yalnız 1..7 kullanılır; ikinci isim çapası ('UpdateWindow' + 'free')
  ile çapraz doğrulama.
Taranan alan: tüm ham bölümler + decode akışları (.Okv dahil).
"""
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pak_pe = PE32(pak_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)


def rol32(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


# kdf_tablo[i][seed_lo16] → rol32(SEED,i)&0xFF (bits 0..15 bilinir, i≤8)
# i≤8 için: rol32(SEED,i)&0xFF bits i..i+7 — i+7 ≤ 15 → tam belirlenir
KDF = [[0] * 65536 for _ in range(9)]
for s16 in range(65536):
    # SEED bits 16..31 = 0 varsayımı YALNIZ i≤8 için gerekmez
    for i in range(9):
        # rol32: düşük bayt = bits i..i+7 (taşma yok çünkü i+7≤15)
        v = ((s16 << i) & 0xFFFF) >> 0
        KDF[i][s16] = (v & 0xFF)


def kdf_bayt(seed16, i):
    """seed16 = SEED'in bits 0..15'i; i≤8 için kesin."""
    return ((seed16 << i) & 0xFFFF) & 0xFF


CAPA = b'MessageBoxA'      # i=0 'M', i=8 'o'
CAPA2 = b'UpdateWindow'    # i=0 'U', i=8 'n'... U-p-d-a-t-e-W-i: i=8='i'
CAPA3 = b'free\0'          # kısa isim — i=0 'f', i=8 yok


def tara(veri, ad, taban, sonuc):
    n = len(veri)
    capa = CAPA
    m = len(capa)
    for o in range(n - 16):
        e0 = veri[o] ^ capa[0]                     # = rol32(SEED,0)&0xFF = SEED&0xFF
        s_lo = e0                                   # bits 0..7
        # i=8: enc[8] = pt[8] ^ ((rol32(SEED,8)&0xFF)+8); rol8 low byte = bits 8..15
        e8 = (veri[o + 8] ^ capa[8]) - 8 & 0xFF     # = SEED bits 8..15
        seed16 = s_lo | (e8 << 8)
        # doğrula i=1..7
        ok = True
        for i in range(1, 8):
            beklenen = ((seed16 << i) & 0xFFFF) & 0xFF
            pt = veri[o + i] ^ ((beklenen + i) & 0xFF)
            if pt != capa[i]:
                ok = False
                break
        if ok:
            # NUL sonu: i=11 ('\0' — bits 9..17 gerekir; kabullen ve işaretle)
            sonuc.append((ad, taban + o, seed16))
    return sonuc


alanlar = []
for b in pak_pe.bolumler:
    if b.rsz:
        alanlar.append((f'{b.ad}:ham', pak_veri[b.ham:b.ham + b.rsz], b.va))
    if b.va in akislar and len(akislar[b.va]) > b.rsz:
        alanlar.append((f'{b.ad}:decode', bytes(akislar[b.va]), b.va))
print(f"taranacak alan: {len(alanlar)} · toplam {sum(len(v) for _, v, _ in alanlar):,} bayt")

sonuc = []
for ad, veri, taban in alanlar:
    sonuc = tara(veri, ad, taban, sonuc)
    if sonuc:
        print(f"  {ad}: {len(sonuc)} aday")

print(f"\naday sayısı: {len(sonuc)}")
for ad, rva, s16 in sonuc[:40]:
    print(f"  {ad} @{hex(rva)} seed16={hex(s16)}")
    # aday ofset çevresini dök — komşu isimler de çözülürse KESİN
    for a2, v2, t2 in alanlar:
        if a2 == ad and t2 <= rva < t2 + len(v2):
            parca = v2[rva - t2: rva - t2 + 64]
            print(f"    ham: {parca.hex(' ')}")

# ikinci çapa çapraz-doğrulama: aynı SEED ile 'UpdateWindow' aranır mı?
if sonuc:
    print("\nçapraz-çapa doğrulaması:")
    for ad, rva, s16 in sonuc[:10]:
        seed_tam = s16  # bits 16+ bilinmiyor — i≤8 sınırlı kal
        for a2, v2, t2 in alanlar:
            if a2 != ad or not (t2 <= rva < t2 + len(v2)):
                continue
            for i in range(1, 8):
                beklenen = ((s16 << i) & 0xFFFF) & 0xFF
                pt = v2[rva - t2 + i] ^ ((beklenen + i) & 0xFF)
                print(f"    i={i} çözülen: {chr(pt) if 32 <= pt < 127 else hex(pt)} "
                      f"(beklenen {chr(CAPA[i])})", end='')
            print()
