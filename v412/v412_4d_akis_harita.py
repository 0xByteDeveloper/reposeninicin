#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-4d: TANIMLAYICI AKIŞI OKUMA HARİTASI + KAYIT DÜZENİ (Görev 4 teslimatı).
Veri: v412k2 OKP (2,538 akış-okuma: adres/boyut/değer/okuyucu-EIP) + iz (73,566).
Bulgular:
  (1) Akış KARMA BOYUTLU okunuyor: dword/byte/word — uniform (dword,byte) DEĞİL
      → VM fetch-decode talimat mimarisi (V409 gramerinin süpürme-fazı uzantısı)
  (2) Okuyucu EIP ailesi + hangi boyutu okudukları
  (3) İlk ~30 bölgenin akış-konumu haritası (hangi baytlar hangi bölgeye hizmet)
  (4) CRC-yazım anındaki EDX = akış dword bağlantısı
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
oku = json.load(open(f'{W}/v412k2_oku_pencere.json'))
iz = json.load(open(f'{W}/v412k2_izp_iz.json'))
env = json.load(open('/home/z/my-project/work/v393/v411_2a_bolge_envanter.json'))
print(f'OKP: {len(oku):,} akış-okuma [{oku[0][0]:,} .. {oku[-1][0]:,}]')

# (2) okuyucu EIP × boyut dağılımı  (biçim: [insn, addr, size, val, eip])
c = Counter((r[4], r[2]) for r in oku)
print('\n== OKUYUCU EIP × BOYUT ==')
for (e, s), n in c.most_common(16):
    print(f'  {e} boyut={s}: {n}')

# (1) okuma ofset dizilimi (ilk 40)
print('\n== İLK 40 OKUMANIN OFSET DİZİLİMİ (akış tabanı 0x106f10dc) ==')
for r in oku[:40]:
    of = int(r[1], 16) - 0x106f10dc
    print(f'  #{r[0]:,} +0x{of:03x} boyut={r[2]} değer={r[3]}  okuyan {r[4]}')

# (4) CRC yazımları (iz'de eip 0x106141e9/f3) — EDX = akış dword kanıtı
print('\n== BÖLGE CRC YAZIM ANLARI: EDX (akış bağlantısı) ==')
crc_yaz = [r for r in iz if r[1] in ('0x106141e9', '0x106141f3', '0x106141f6')]
print(f'  iz içinde CRC-yazım satırı: {len(crc_yaz)}')
bolge_insn = {b['bolge']: b['insn'] for b in env}
for r in crc_yaz[:12]:
    # hangi bölgeye denk geliyor?
    bn = max((b for b in bolge_insn if bolge_insn[b] <= r[0]), default=None)
    print(f'  #{r[0]:,} EDX={r[5]} ECX={r[4]} (bölge≈{bn})')

# (3) bölge başına akış-okuma sayısı: bölge insn aralıklarında OKP yoğunluğu
print('\n== BÖLGE × AKIŞ-OKUMA SAYISI (ilk 20 bölge) ==')
for b in env[:20]:
    n_oku = sum(1 for r in oku if b['insn'] - 4500 <= r[0] <= b['insn'] + 100)
    print(f"  bölge-{b['bolge']:3d} (yazım #{b['insn']:,}): {n_oku} akış-okuma")
