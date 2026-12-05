#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-4a: MOB BÖLGE 10-197 PARAMETRE KAYNAĞI — statik taban araması.
Soru: bölge tabanları (crc_write EAX değerleri, 197 adet) imajda DÜZ METİN
olarak hangi bölgelerde bulunuyor? Tablo benzeri yoğunluk = parametre kaynağı.
Yöntem:
  (1) 197 tabanı UNPACKED imajda ara (dword, tüm hizalar)
  (2) eşleşme konumlarının coğrafyası + yoğunluk analizi
  (3) taban-çevresi yapı: (taban, uzunluk, crc) üçlüsü düz metin mi?
"""
import json
import struct
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def off2va(off):
    for isim, sva, vsz, rsz, rp in BOL:
        if rp <= off < rp + rsz:
            return BASE + sva + (off - rp), isim
    return None, '?'

# 197 bölge tabanı (crc_write EAX) + CRC
cw = json.load(open(f'{W}/v411k1_crc_write.json'))
print(f'crc_write: {len(cw)} kayıt')
tabanlar = []
for r in cw:
    eax = int(r[5], 16)  # [insn, eip, addr, size, value, eax, ebx, ecx(crc), ...]
    tabanlar.append((r[0], eax, int(r[7], 16) if r[7] != '0x0' else 0))
print(f'taban örneği: {[(hex(t), hex(c)) for _, t, c in tabanlar[:3]]}')

# her tabanı imajda ara
konumlar = {}   # taban → [va, ...]
for _, tb, _ in tabanlar:
    hedef = struct.pack('<I', tb)
    i = 0
    yerler = []
    while True:
        i = D.find(hedef, i)
        if i < 0:
            break
        va, bolum = off2va(i)
        if va:
            yerler.append((va, bolum))
        i += 1
    konumlar[tb] = yerler

bulunan = {t: y for t, y in konumlar.items() if y}
print(f'\nDÜZ METİN bulunan taban: {len(bulunan)}/197')
# hangi bölgelerde yoğun?
bolum_say = Counter()
for t, y in bulunan.items():
    for va, b in y:
        bolum_say[b] += 1
print('bölüm dağılımı:', bolum_say.most_common())

# VA aralıklarına göre kümeleme (64KB pencereler)
pencere = Counter()
for t, y in bulunan.items():
    for va, b in y:
        pencere[va >> 16] += 1
print('en yoğun 64KB pencereleri:')
for p, c in pencere.most_common(10):
    print(f'  0x{p<<16:08x}: {c} taban-eşleşmesi')

# ilk 9 bölge (akış-tüketilenler) vs 10+ (başka kaynaklı) karşılaştırması
print('\nilk-9 tabanlarının düz-metin durumu:')
for i, (_, tb, _) in enumerate(tabanlar[:9], 1):
    print(f'  {i}. 0x{tb:08x}: {len(konumlar[tb])} yer' +
          (f' ilk=0x{konumlar[tb][0][0]:08x} ({konumlar[tb][0][1]})' if konumlar[tb] else ''))
print('bölge 10-16:')
for i, (_, tb, _) in enumerate(tabanlar[9:16], 10):
    print(f'  {i}. 0x{tb:08x}: {len(konumlar[tb])} yer' +
          (f' ilk=0x{konumlar[tb][0][0]:08x} ({konumlar[tb][0][1]})' if konumlar[tb] else ''))

json.dump({hex(t): [hex(v) for v, _ in y] for t, y in bulunur.items()} if False else
          {hex(t): [{'va': hex(v), 'bolum': b} for v, b in y] for t, y in bulunan.items()},
          open(f'{W}/v413_4a_taban_konumlari.json', 'w'), indent=1)
print('\nyazıldı: v413_4a_taban_konumlari.json')
