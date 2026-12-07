#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-1e: SERBEST-KOŞU BÖLGE 85-100 STATİK KANITI (iz-ufku ötesi).
1d serbest-koşusu (16M→95M, izsiz) 35 commit üretti (b66-b100). b66-b83
izle üçlü-kanıtlı; b84 dev yürüyüş statik+serbest-koşu+iz-önek kanıtlı.
BU ADIM: b85-b100 (16 bölge, commit'ler #91.97M-#94.81M — 32M iz-ufkunun
60M+ talimat ötesi) statik crc_aile kanıtı — hepsi eşleşirse motorun
izsiz kestirimi 100 bölgeye uzanır (V424 iz testi için kayıt).
"""
import json
import struct

W = '/home/z/my-project/work/v393'

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


emul = json.load(open(f'{W}/v423_1d_mob_bolge84.json'))
commitler = emul['faz2_commit_crc']            # 35: b66-b100
baslar = emul['faz2_dongu_a_baslari']          # [0]=orta-66, [1:]=b67+ yürüyüşleri
ongoru66 = json.load(open(f'{W}/v422_bolge66_ongoru.json'))
yuruyusler = [{'taban': ongoru66['taban'], 'boyut': ongoru66['boyut']}]
for _, taban_h, boyut in baslar[1:]:
    yuruyusler.append({'taban': taban_h, 'boyut': boyut})

print('STATİK KANIT — serbest-koşu bölge 66-100 (35 commit):')
sonuclar = []
for k, (ci, crc) in enumerate(commitler):
    bolge = 66 + k
    if k < len(yuruyusler):
        y = yuruyusler[k]
        taban = int(y['taban'], 16)
        statik = crc_aile(oku(taban, y['boyut']))
        eslesti = statik == int(crc, 16)
        sonuclar.append({'bolge': bolge, 'commit_insn': ci, 'crc': crc,
                         'taban': y['taban'], 'boyut': y['boyut'],
                         'statik_crc': hex(statik), 'eslesti': eslesti})
        isaret = '✓' if eslesti else '✗ FARK ' + hex(statik)
        print(f"  b{bolge:>3} @{ci:>10,} crc {crc} · taban {y['taban']:>10} "
              f"boyut {y['boyut']:>8,} · {isaret}")
    else:
        print(f'  b{bolge} @{ci:,} crc {crc} · yürüyüş-başı yok')

kanitli = sum(1 for s in sonuclar if s['eslesti'])
print(f'\nTOPLAM STATİK KANIT: {kanitli}/{len(sonuclar)}')
print(f'İZ-ÖTESİ (b85-100, 32M izinden 60M+ talimat ileride): '
      f"{sum(1 for s in sonuclar if s['eslesti'] and s['bolge'] >= 85)}/16")
json.dump(sonuclar, open(f'{W}/v423_1e_statik_kanit_85_100.json', 'w'),
          indent=1)
print('→ v423_1e_statik_kanit_85_100.json')
