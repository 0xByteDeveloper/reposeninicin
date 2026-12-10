#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V474-4: Aşama H adım-3 — hash fonksiyonu tanımlama (tutarlı-imm tablosu
üzerinde).

Girdi: v474_3_graf_serim.json 'tablo' alanı — API → derin-imm32 (67 tutarlı).
Test aileleri:
  · crc32 (çeşitli girdi biçimleri)
  · rol/ror + add/xor zincirleri: h = rol(h + c, s) · h = rol(h ^ c, s)
    · başlangıç {0, -1, 0x15141311} · girdi: ad / ad.lower / dll!ad / utf16
  · çarpma-hash'leri: h = h*P + c (P adayları)
Bulunursa: referanssız çözümleme = hash tablosu üretimi. Bulunamazsa:
diferansiyel-tablo modu (ölçülmüş eşleme, K8 kanıtıyla).
"""
import json
import sys
import zlib

KOK = '/home/z/my-project'

M = 0xFFFFFFFF


def rol(x, s):
    s &= 31
    return ((x << s) | (x >> (32 - s))) & M if s else x


def ror(x, s):
    s &= 31
    return ((x >> s) | (x << (32 - s))) & M if s else x


def main():
    veri = json.load(open(f'{KOK}/work/v473/v474_3_graf_serim.json'))
    tablo = {a: v for a, v in veri['tablo'].items()
             if isinstance(v, str) and v.startswith('0x')}
    print(f'tutarlı çift sayısı: {len(tablo)}')

    # girdi biçimleri
    def girdiler(api):
        dll, ad = api.split('!')
        yield 'ad', ad.encode()
        yield 'ad_lower', ad.lower().encode()
        yield 'dll_ad', api.encode()
        yield 'dll_lower_ad', (dll.lower() + '!' + ad).encode()
        yield 'ad_utf16', ad.encode('utf-16le')
        yield 'ad_nul', ad.encode() + b'\x00'
        yield 'ad_lower_nul', ad.lower().encode() + b'\x00'

    # --- aile 1: crc32 ----------------------------------------------------
    crc_eslesen = []
    for api, hedef in tablo.items():
        hv = int(hedef, 16)
        for ad, g in girdiler(api):
            if zlib.crc32(g) & M == hv:
                crc_eslesen.append((api, ad))
    print(f'crc32 eşleşme: {len(crc_eslesen)} {crc_eslesen[:4]}')

    # --- aile 2: rol/ror + add/xor zincirleri -----------------------------
    def zincir(g, s, birlesim, donus, bas):
        h = bas
        for c in g:
            if birlesim == 'add':
                h = (h + c) & M
            elif birlesim == 'xor':
                h ^= c
            if donus == 'rol':
                h = rol(h, s)
            elif donus == 'ror':
                h = ror(h, s)
        return h

    en_iyi = []
    for s in range(1, 32):
        for birlesim in ('add', 'xor'):
            for donus in ('rol', 'ror', 'yok'):
                for bas in (0, M, 0x15141311):
                    # hızlı ön-test: ilk 4 çift
                    test = list(tablo.items())[:4]
                    if all(zincir(g, s, birlesim, donus, bas) ==
                           int(h, 16)
                           for a, h in test for _ in [0]
                           for g in [dict(girdiler(a))['ad']]):
                        tum = sum(
                            1 for a, h in tablo.items()
                            if zincir(dict(girdiler(a))['ad'], s, birlesim,
                                      donus, bas) == int(h, 16))
                        en_iyi.append((tum, f'{donus} s={s} {birlesim} '
                                            f'bas={bas:#x} (ad)'))
    print(f'zincir ailesi tam eşleşme: {en_iyi[:6]}')

    # --- aile 3: çarpma hash'leri -----------------------------------------
    for P in (31, 33, 37, 131, 1000003, 0x83, 0x9E3779B1, 16777619):
        test = list(tablo.items())[:4]
        if all((lambda g: __import__('functools').reduce(
                lambda h, c: (h * P + c) & M, g, 0))(dict(girdiler(a))['ad'])
               == int(h, 16) for a, h in test):
            tum = sum(1 for a, h in tablo.items()
                      if __import__('functools').reduce(
                          lambda h, c: (h * P + c) & M,
                          dict(girdiler(a))['ad'], 0) == int(h, 16))
            print(f'  çarpma P={P:#x}: {tum}/{len(tablo)}')

    # --- aile 4: crc32 varyant-karma (hv ^ sabit / + sabit) ---------------
    # ortak sabit ara: crc32(ad) ^ hedef değerlerinin hepsi aynı mı?
    farklar = set()
    for a, h in list(tablo.items())[:8]:
        g = dict(girdiler(a))['ad']
        farklar.add((int(h, 16) ^ zlib.crc32(g)) & M)
    print(f'crc32^hedef fark kümesi (8 örnek): {len(farklar)} benzersiz')

    # --- aile 5: girdi-biçimi bağımsız tarama (tek çiftte çöz, hepsinde doğrula)
    print('\n== geniş girdi taraması (rol s=1..31, add/xor, 7 girdi biçimi) ==')
    cozumler = []
    for s in range(0, 32):
        for birlesim in ('add', 'xor'):
            for donus in ('rol', 'ror', 'yok'):
                for bas in (0, M):
                    for gadi in ('ad', 'ad_lower', 'dll_ad', 'dll_lower_ad',
                                 'ad_utf16', 'ad_nul', 'ad_lower_nul'):
                        a0, h0 = next(iter(tablo.items()))
                        g0 = dict(girdiler(a0))[gadi]
                        if zincir(g0, s, birlesim, donus, bas) == int(h0, 16):
                            tum = sum(
                                1 for a, h in tablo.items()
                                if zincir(dict(girdiler(a))[gadi], s,
                                          birlesim, donus, bas) == int(h, 16))
                            if tum >= 3:
                                cozumler.append((tum, gadi, s, birlesim,
                                                 donus, hex(bas)))
    cozumler.sort(reverse=True)
    for c in cozumler[:10]:
        print('  aday:', c)

    if not cozumler and not crc_eslesen and not en_iyi:
        print('\nSONUÇ: bilinen hash aileleri EŞLEŞMEDİ — değer ya obfuskeli '
              '(aritmetik zincirle üretiliyor) ya da VIP-init bağıl sabit.')


if __name__ == '__main__':
    main()
