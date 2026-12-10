#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-1: H4-2b (b) — tek stub derin iz: talimat dökümü + deterministik
okuma kümesi + .Okv değerinin akışı.

MessageBoxA koçanı (e8=0xa6fd) referans yorumu için seçildi (özgün
eşleme yalnız YORUMDA — yöntem paketli dosyadan okur).
"""
import json
import random
import struct
import sys
import types
from collections import Counter

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394.emulatu import bellek_gorseli, Emulator, Bellek as Bellek_turu
from vmp394 import x86mini

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pak_pe = PE32(pak_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
IB = 0x400000
vm = vm_bolumu_bul(pak_pe, akislar)
b, _ = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)

OKUMA = []
YAZMA = []


def _sar(bellek):
    for ad, boy in (('oku8', 1), ('oku16', 2), ('oku32', 4)):
        gercek = getattr(Bellek_turu, ad)

        def oku_uret(gercek=gercek, boy=boy):
            def fn(self, va):
                v = gercek(self, va)
                OKUMA.append((va, boy, v))
                return v
            return fn
        setattr(bellek, ad, types.MethodType(oku_uret(), bellek))
    for ad, boy in (('yaz8', 1), ('yaz16', 2), ('yaz32', 4)):
        gercek = getattr(Bellek_turu, ad)

        def yaz_uret(gercek=gercek, boy=boy):
            def fn(self, va, v):
                gercek(self, va, v)
                YAZMA.append((va, boy, v))
                return v
            return fn
        setattr(bellek, ad, types.MethodType(yaz_uret(), bellek))


_sar(b)

girisler, _ = referanssız_envanter(pak_pe, akislar)
KOCANLAR = {0xa6fd: 'MessageBoxA', 0x71b2: 'UpdateWindow',
            0x6eea: 'AdjustWindowRect', 0x28669: 'fseek(3)'}
hedefler = {g['e8_rva']: g for g in girisler if g['e8_rva'] in KOCANLAR}


def bolge(rva):
    for ad, lo, hi in (('.text', 0x1000, 0xb9000), ('.rdata', 0xb9000, 0xdc000),
                       ('.data', 0xdc000, 0xe4000), ('.idata', 0xe4000, 0xe6000),
                       ('.tls', 0xe6000, 0xe7000), ('.Okv', 0xe8000, 0xacdcdc),
                       (".x'", 0xace000, 0xace2b4), ('.]9M', 0xacf000, 0x1cd5000)):
        if lo <= rva < hi:
            return ad
    return '?'


for e8_rva, ad in KOCANLAR.items():
    g = hedefler[e8_rva]
    print('=' * 76)
    print(f"STUB e8={hex(e8_rva)} vm={hex(g['vm_rva'])} — {ad}")
    # 4 koşu determinizm
    koşu = []
    for n in range(4):
        rng = random.Random(0xABCD + n * 31 + e8_rva)
        OKUMA.clear(); YAZMA.clear()
        e = Emulator(b, IB + g['vm_rva'], IB + e8_rva + 5, butce=25000,
                     arguman=rng.getrandbits(32))
        e.kod_alani = kod_alani
        for k in (0, 1, 2, 3, 5, 6, 7):
            e.r[k] = rng.getrandbits(32)
        b.rastgele_doldur(rng)
        try:
            r = e.calis()
        except Exception as ex:
            r = {'durum': 'py', 'hata': repr(ex)}
        koşu.append(set(OKUMA))
    kes = set.intersection(*koşu)
    print(f"durum={r['durum']} adım={r.get('adim')} · deterministik okuma {len(kes)}:")
    for va, boy, v in sorted(kes):
        print(f"  {bolge(va - IB):>7} {hex(va - IB):>9} boy={boy} değer={hex(v)}")
    if r['durum'] == 'ret':
        print(f"  ret hedefi: {hex(r['eip'] - IB)}")

    # talimat izi (tek koşu, izinli)
    OKUMA.clear(); YAZMA.clear()
    rng = random.Random(1)
    e = Emulator(b, IB + g['vm_rva'], IB + e8_rva + 5, butce=600,
                 arguman=0x11223344)
    e.kod_alani = kod_alani
    for k in (0, 1, 2, 3, 5, 6, 7):
        e.r[k] = rng.getrandbits(32)
    okv_bas = IB + vm.va
    satir = 0
    try:
        while satir < 120:
            eski_eip = e.eip
            onceki_okuma = len(OKUMA)
            adim, hedef = e.adim()
            va = e.eip - IB
            # talimat baytlarını bellekten al
            blob = bytes(b.oku8(eski_eip + i) for i in range(8))
            boy, tur, a, bb = x86mini.coz_hizli(blob, 0, eski_eip)
            yeni = OKUMA[onceki_okuma:]
            iz_okuma = ' '.join(f"{bolge(v - IB)}:{hex(v - IB)}={hex(val)}"
                                for v, _, val in yeni[:3])
            print(f"  {hex(va):>9} {blob[:boy].hex(' '):<26} tur={tur:<12}"
                  f"{iz_okuma}")
            satir += 1
            if e.durum:
                print(f"  -- terminal: {e.durum} {e.hata or ''}")
                break
    except Exception as ex:
        print('  iz hatası:', repr(ex))
print("\nOK")
