#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3d: v407k crc_write dökümünden TAM bölge haritası — 161 sonucun
(end-adresi, CRC, insn) üçlüsü. #110.92M yürüyüşünün sonucu hangisi?
Yazma kaydı EAX = yürüyüş-sonrası imleç = bölge SONU+1 → bölgelerin uçları
doğrudan okunur (fetch cap'li olsa bile!).
"""
import json
import zlib

cw = json.load(open('/home/z/my-project/work/v385/v407k_crc_write.json'))
print(f"toplam yazma: {len(cw)}")
print("\n#insn            [0x2f7b58]=CRC      EAX(bölge sonu+1)   EBP")
for i, r in enumerate(cw):
    insn = int(r[0])
    val = int(r[4], 16)
    eax = int(r[5], 16)
    ebp = int(r[11], 16)
    isaret = ''
    if 110_800_000 <= insn <= 111_200_000:
        isaret = '  ← #110.92M yürüyüşü civarı!'
    print(f"#{insn:>12,}  0x{val:08x}       0x{eax:08x}      0x{ebp:08x}{isaret}")

# geç-faz yazmaları (110M+)
gec = [r for r in cw if int(r[0]) >= 109_000_000]
print(f"\n109M+ yazmalar: {len(gec)}")
