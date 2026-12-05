#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-3d: SING süpürme-bölge haritası (v411s1 verisi).
CRCFETCH (okuyucular 0x1076e177/0x106ff6a6/0x10b44055) → kesintisiz adres
yürüyüşleri = bölge geçişleri; her geçişin [başl, son) + insn aralığı.
YAZP → sonuç-yazım adayları (bölge CRC'si eşleşen yazmalar).
Sonuç: SING bölge listesi + tanımlayıcı adayıyla (76 çift) eşleşme:
  bölge sayısı ≈ 76 mı? (bölge tanımlayıcısı hipotezi)
"""
import json
import struct
import collections

cf = json.load(open('/home/z/my-project/work/v393/v411s1_crc_fetch.json'))
print(f'CRCFETCH: {len(cf):,} kayıt [#{cf[0][0]:,} .. #{cf[-1][0]:,}]')
eip_say = collections.Counter(r[1] for r in cf)
print('okuyucu dağılımı:', eip_say.most_common())

# okuyucu bazında kesintisiz yürüyüş segmentleri
for eip in eip_say:
    kay = [r for r in cf if r[1] == eip]
    kay.sort(key=lambda r: r[0])
    seg = []
    bas = int(kay[0][2], 16)
    onceki = bas
    bas_insn = kay[0][0]
    for r in kay[1:]:
        a = int(r[2], 16)
        if a != onceki + 1:
            seg.append((bas_insn, r[0], bas, onceki + 1))
            bas = a
            bas_insn = r[0]
        onceki = a
    seg.append((bas_insn, kay[-1][0] + 1, bas, onceki + 1))
    print(f'\n[{eip}] {len(kay):,} okuma · {len(seg)} kesintisiz segment')
    for bi, si, b, s in seg[:14]:
        print(f'  #{bi:,}-#{si:,}: [{hex(b)}, {hex(s)}) = {s-b:,} B')
    if len(seg) > 14:
        print(f'  ... +{len(seg)-14} segment daha')
    toplam = sum(s - b for _, _, b, s in seg)
    print(f'  toplam: {toplam:,} bayt')
