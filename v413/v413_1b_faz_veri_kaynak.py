#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1b: GİZEMLİ FAZ VERİ-KAYNAK ENVANTERİ (Görev 1 — k1 img2_okuma).
img2_okuma formatı (V399): [insn, addr(hex), size, eip(hex)] — son 2.21M kayıt.
Sorular:
  Q1 gizemli fazda (#120.55M-#127.48M) hangi ADRESLER okunuyor (sayfa/64K)? 
  Q2 okuyucu EIP envanteri — fetch-site'ler neler?
  Q3 adres×EIP çaprazı — akış bölgeleri (çok-okunan dar aralıklar) + okuyucuları
"""
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
d = json.load(open(f'{W}/v413k1_img2_okuma.json'))
print(f'img2 kayıt: {len(d):,}  #{d[0][0]:,} → #{d[-1][0]:,}')

MZ_LO, MZ_HI = 120_550_000, 127_480_000
mz = [r for r in d if MZ_LO <= r[0] <= MZ_HI]
print(f'gizemli fazda: {len(mz):,} imaj okuması')

# Q1: adres coğrafyası (16KB pencereler)
pencere = Counter((int(r[1], 16) >> 14) << 14 for r in mz)
print('\n--- Q1: okunan adres coğrafyası (16KB pencere, top 18) ---')
for p, c in pencere.most_common(18):
    print(f'  0x{p:08x}: {c:,}')

# Q2: okuyucu EIP envanteri
eip_say = Counter(r[3] for r in mz)
print(f'\n--- Q2: okuyucu EIP (benzersiz {len(eip_say)}) top 16 ---')
for e, c in eip_say.most_common(16):
    print(f'  {e}: {c:,}')

# Q3: en sıcak 6 adres-penceresinin okuyucu EIP'leri
print('\n--- Q3: sıcak bölgelerin okuyucuları ---')
for p, _ in pencere.most_common(6):
    okuyucu = Counter(r[3] for r in mz if (int(r[1], 16) >> 14) << 14 == p)
    boyutlar = Counter(r[2] for r in mz if (int(r[1], 16) >> 14) << 14 == p)
    print(f'0x{p:08x}: okuyucular={len(okuyucu)} boyut={dict(boyutlar)}')
    for e, c in okuyucu.most_common(4):
        print(f'    {e}: {c:,}')

# faz-içi zaman yapısı: 500k'lık kovalarda okuma sayısı
kova = Counter((r[0] // 500_000) * 500_000 for r in mz)
print('\n--- zaman dağılımı (500k kova) ---')
for k in sorted(kova):
    print(f'  #{k:,}: {kova[k]:,}')
