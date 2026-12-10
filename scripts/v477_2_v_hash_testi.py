#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-2: H4-2b (c) — V değerinin semantiği: isim hash'i mi?

Ö69'dan: aynı API'nin stub'ları aynı .Okv adresinden aynı 4-bayt V okur.
Test: V, bilinen (API-adı, V) çiftleriyle yaygın hash aileleriyle
eşleşiyor mu? (crc32, rol/ror-xor-akümülatör aileleri, VMP bilinen
sabitleri). Referans yalnız HIPOTEZ üretimi — yöntem üretimde kullanmaz.
"""
import binascii
import zlib

CIFTLER = [
    ('MessageBoxA', 0x9899a98a),
    ('UpdateWindow', 0x5f0a6b3f),
    ('AdjustWindowRect', 0x51904196),
    ('DestroyWindow', 0x7f1f4d11),
    ('GetClientRect', 0xdbab3096),
    ('GetModuleFileNameA', 0xe08bdd2f),
    ('GetFileAttributesA', 0xea014bbb),
    ('CreateWindowExW', 0x93a2cb91),
    ('MessageBoxW', 0x9f1244b9),
    ('PostQuitMessage', 0x0702d586),
    ('ShowWindow', 0x8d9a48bb),
    ('strncpy', 0x1ba7af14),
    ('fflush', 0x9e9a9e86),
    ('fread', 0xcc85bb28),
    ('free', 0xd8300205),
]


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def ror(v, n):
    n &= 31
    return ((v >> n) | (v << (32 - n))) & 0xFFFFFFFF


def cesitli_isimler(ad):
    yield 'ad', ad
    yield 'ad\\0', ad + '\0'
    yield 'UTF16', ad.encode('utf-16-le')
    yield 'ad_kucuk', ad.lower()
    yield 'dll_ad', 'USER32.dll!' + ad


def hash_ailesi(veri):
    """Yaygın 32-bit string hash aileleri — hepsi üretilebilir alan."""
    b = veri if isinstance(veri, bytes) else veri.encode('ascii', 'replace')
    yield 'crc32', zlib.crc32(b) & 0xFFFFFFFF
    yield 'crc32_0FFFFFFFF', zlib.crc32(b, 0xFFFFFFFF) & 0xFFFFFFFF
    # rol-ror xor akümülatörleri (init 0/1/0xFFFFFFFF, 1..31)
    for ad, fn in (('rol', rol), ('ror', ror)):
        for init in (0, 1, 0xFFFFFFFF):
            for n in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31):
                h = init
                for c in b:
                    h = fn(h, n) ^ c
                yield f'{ad}{n}_xor_{init:08x}', h
                h = init
                for c in b:
                    h = (fn(h, n) + c) & 0xFFFFFFFF
                yield f'{ad}{n}_add_{init:08x}', h
    # VMP bilinen sabit başlangıçları (2.x serisi literatür)
    for sabit in (0x1505, 0x7C04D1F3, 0x04C11DB7, 0xEDB88320):
        h = sabit
        for c in b:
            h = (h ^ c) & 0xFFFFFFFF
            h = ((h >> 4) | (h << 28)) & 0xFFFFFFFF  # ror4
        yield f'vmp_sabit_{sabit:08x}_ror4xor', h


# tek yönlü tarama: her (isim biçimi, hash ailesi) → çiftlerin HEPSİ
# aynı aile+biçimde eşleşiyor mu?
from collections import defaultdict
adlar = {}
for ad, v in CIFTLER:
    adlar[ad] = v

sonuc = defaultdict(set)
for bicim_i, (bicim, _) in enumerate(cesitli_isimler('x')):
    pass  # biçim listesi sabit — aşağıda elle

BICIMLER = [('ad', lambda a: a), ('ad0', lambda a: a + '\0'),
            ('utf16', lambda a: a.encode('utf-16-le')),
            ('kucuk', lambda a: a.lower()), ('buyuk', lambda a: a.upper())]


def deneyimle(bicim_ad, donustur):
    eslesen = defaultdict(int)
    for ad, hedef in adlar.items():
        veri = donustur(ad)
        for h_ad, h in hash_ailesi(veri):
            if h == hedef:
                eslesen[h_ad] += 1
    return eslesen


toplam = 0
for bicim_ad, dn in BICIMLER:
    es = deneyimle(bicim_ad, dn)
    for h_ad, c in es.items():
        print(f"EŞLEŞME: biçim={bicim_ad} hash={h_ad} → {c}/{len(adlar)}")
        toplam += c
if True:
    pass
if toplam == 0:
    print("Hiçbir basit hash ailesi eşleşmedi — V doğrudan isim-hash değil"
          " (ya da özel KDF). Sonraki adım: V → şifreli-isim işaretçisi"
          " hipotezi (bayt-decode zinciri testi).")
