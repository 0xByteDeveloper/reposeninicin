#!/usr/bin/env python3
# TÜM .data şifreli-string envanteri (6MB tam tarama) → JSON envanter
import struct, json
from collections import Counter

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW, DATA_SZ = 0x1017a000, 0xaade00, 0x5eb0dc
dd = data[DATA_RAW:DATA_RAW+DATA_SZ]
def u16(o): return struct.unpack_from('<H', dd, o)[0]

tables = []
i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i+2] == 0x00:
        j = i + 3; offs = []
        while j + 2 < len(dd):
            v = u16(j)
            if v == 0: break
            if not (0 < v < 0x400 and (not offs or v > offs[-1])): break
            offs.append(v); j += 2
        if len(offs) >= 2 and j + 2 < len(dd) and u16(j) == 0:
            pool_off = j + 2
            tables.append({'va': DATA_VA+i, 'offs': offs, 'pool_va': DATA_VA+pool_off,
                           'pool': dd[pool_off:pool_off+offs[-1]].hex()})
            i = pool_off + offs[-1] + 4
            continue
    i += 1
print(f"tablo: {len(tables)}")
tum = b''
for t in tables:
    tum += bytes.fromhex(t['pool'])
print(f"toplam havuz baytı: {len(tum)}")
print(f"farklı bayt: {len(set(tum))}")
json.dump(tables, open('/home/z/my-project/scripts/tum_tablolar.json','w'))
print("→ scripts/tum_tablolar.json")

# kullanıcı stringleri (0x101816F3 bölgesi) ayrıca
kullanici = []
for va, ln in [(0x101816F3,5),(0x10181701,11),(0x1018171C,5),(0x10181741,5),(0x10181753,5),
               (0x10181769,5),(0x101817E2,7),(0x10181804,7),(0x1018180E,5),(0x10181817,6),
               (0x1018181F,6),(0x1018183F,6),(0x10181847,6),(0x10181897,6),(0x101818A3,5)]:
    o = DATA_RAW + va - DATA_VA
    kullanici.append({'va': va, 'uzunluk': ln, 'hex': data[o:o+ln].hex(),
                      'ascii': ''.join(chr(b) if 32<=b<127 else '.' for b in data[o:o+ln])})
json.dump(kullanici, open('/home/z/my-project/scripts/kullanici_stringleri.json','w'), ensure_ascii=False)
print("→ scripts/kullanici_stringleri.json")
