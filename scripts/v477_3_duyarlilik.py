#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-3: H4-2b (c) — duyarlılık analizi: terminal = f(V) mi?

MessageBoxA stub'u (e8=0xa6fd, tablo@0x6a6fdd, V=0x9899a98a) 32 kez
koşulur; her koşuda V'nin bir BİTİ çevrilir (bellek yaması). Terminal
hedefinin nasıl değiştiği ölçülür:
  - değişmiyorsa → okuma junk yolunda (kimlik kanalı ölü)
  - doğrusal/bitsel sistematik → V→hedef dönüşümü çözülür
Ayrıca kontrol: V tamamen farklı değere yamalanır.
"""
import random
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394.emulatu import bellek_gorseli, Emulator

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pak_pe = PE32(pak_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
IB = 0x400000
vm = vm_bolumu_bul(pak_pe, akislar)
b, _ = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)

girisler, _ = referanssız_envanter(pak_pe, akislar)
G = {g['e8_rva']: g for g in girisler}
DURUMLAR = {0xa6fd: ('MessageBoxA', 0x6a6fdd, 0x9899a98a),
            0x71b2: ('UpdateWindow', 0x4a4f51, 0x5f0a6b3f),
            0x6eea: ('AdjustWindowRect', 0x7e781b, 0x51904196)}


def kos(e8_rva, tablo_rva, yama=None, tohum=7):
    rng = random.Random(tohum)
    e = Emulator(b, IB + G[e8_rva]['vm_rva'], IB + e8_rva + 5,
                 butce=25000, arguman=rng.getrandbits(32))
    e.kod_alani = kod_alani
    for k in (0, 1, 2, 3, 5, 6, 7):
        e.r[k] = rng.getrandbits(32)
    if yama is not None:
        b.yaz32(IB + tablo_rva, yama)
    try:
        r = e.calis()
    except Exception as ex:
        r = {'durum': 'py', 'hata': repr(ex)}
    if yama is not None:
        b.yaz32(IB + tablo_rva, yama ^ yama)  # sıfırla — aşağıda geri yazılır
    return r


for e8, (ad, tablo, V) in DURUMLAR.items():
    print('=' * 70)
    print(f"STUB {ad} e8={hex(e8)} tablo={hex(tablo)} V={hex(V)}")
    taban = kos(e8, tablo)
    print(f"  taban terminal: durum={taban['durum']} "
          f"ret_hedef={hex(taban['eip']) if taban['durum']=='ret' else '-'}")
    if taban['durum'] != 'ret':
        print('  (ret değil — duyarlılık ölçümü atlandı)')
        continue
    T0 = taban['eip']
    print('  bit-deltası (V bit i çevrilince terminal):')
    sistematik = []
    for i in range(32):
        b.yaz32(IB + tablo, V ^ (1 << i))
        r = kos(e8, tablo, tohum=7)
        b.yaz32(IB + tablo, V)
        T = r['eip'] if r['durum'] == 'ret' else None
        if T is None:
            print(f'    bit{i:2d}: durum={r["durum"]}')
            continue
        dx = T ^ T0
        ds = (T - T0) & 0xFFFFFFFF
        isaret = f'xor-delta={hex(dx)}' if dx else 'DEĞİŞMEDİ'
        print(f'    bit{i:2d}: T={hex(T)} {isaret} '
              f'{"toplam-delta=" + hex(ds) if dx else ""}')
        sistematik.append((i, T, dx, ds))
    degisen = [s for s in sistematik if s[2]]
    print(f'  değişen bit sayısı: {len(degisen)}/32')
    if degisen:
        # sabit xor anahtarı? (T0^V) tüm denemelerde aynı mı?
        for i, T, dx, ds in degisen[:6]:
            print(f'    bit{i}: T^V\'={hex(T ^ (V ^ (1 << i)))}')
