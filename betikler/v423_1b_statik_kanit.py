#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-1b: SERBEST-KOŞU COMMITLERİNİN STATİK DEĞER-KANITI.
v423_1a faz-2 (izsiz) 5 commit üretti: bölge 66-70. Motorun M1 semantiği
(commit = CRC-aile init=0 final=^FF) doğruysa, ham imajdan hesaplanan
crc_aile(taban, boyut) değerleri emülasyon commit değerlerine EŞİT olmalı.
Bu, iz-ufkunun ÖTESİNDE motor-semantik doğrulamasıdır (bölge-66 öngörüsü
zaten üçlü testte; 67-70 tamamen yeni kanıt).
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


# serbest-koşu commitleri + yürüyüş-başları (v423_1a'dan)
emul = json.load(open(f'{W}/v423_1a_mob_8m16m.json'))
commitler = emul['faz2_commit_crc']          # [(insn, crc-hex)]
baslar = emul['faz2_dongu_a_baslari']        # [(insn, eax-hex, edx)]
# başlar[0] = bölge-66 ORTA-yürüyüş işaretçisi (#16M, commit ÖNCESİ) — atla.
# EŞLEME: commit[k] (bölge 66+k) ↔ O BÖLGENİN yürüyüşü = commit'ten önceki.
# bölge-66 yürüyüşü 16M'den önce başladı → v422 öngörüsünden (taban/boyut);
# bölge 67+ yürüyüşleri serbest-koşu listesinde (commit sırasıyla).
ongoru66 = json.load(open(f'{W}/v422_bolge66_ongoru.json'))
yuruyusler = [{'taban': ongoru66['taban'], 'boyut': ongoru66['boyut'],
               'yuruyus_basi': ongoru66['yuruyus_basi']}]
for insn, taban_h, boyut in baslar[1:]:
    yuruyusler.append({'taban': taban_h, 'boyut': boyut,
                       'yuruyus_basi': insn})

print('STATİK DEĞER-KANITI (serbest-koşu bölge 66-70):')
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
                         'yuruyus_basi': y['yuruyus_basi'],
                         'statik_crc': hex(statik), 'eslesti': eslesti})
        print(f"  b{bolge} @{ci:,} crc {crc} · taban {y['taban']} boyut "
              f"{y['boyut']} · statik {hex(statik)} "
              f"{'✓ EŞLEŞTİ' if eslesti else '✗ FARK'}")
    else:
        print(f'  b{bolge} @{ci:,} crc {crc} · yürüyüş-başı yakalanamadı')

kanitli = sum(1 for s in sonuclar if s['eslesti'])
print(f'\nSTATİK KANIT: {kanitli}/{len(sonuclar)}')
json.dump(sonuclar, open(f'{W}/v423_1b_statik_kanit.json', 'w'), indent=1)
print('→ v423_1b_statik_kanit.json')
