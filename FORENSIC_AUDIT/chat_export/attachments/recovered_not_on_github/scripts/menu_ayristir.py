#!/usr/bin/env python3
# Singularity .data menü-yapısı ayrıştırıcı v2
# Yapı: [01][a0 00][uint16 ofset dizisi][00][havuz][ikili blob (renk/koordinat)][00 00 00 00]
# + işaretçili tablolar (0x101860xx kaynaklı)
import struct, json, re
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
DATA_VA, DATA_RAW, DATA_SZ = 0x1017a000, 0xaade00, 0x5eb0dc
dd = data[DATA_RAW:DATA_RAW+0x400000]

def u16(o): return struct.unpack_from('<H', dd, o)[0]

# Yapı imzası: 01 a0 00 <ofsetler artan, son 00> — hem 01 a0 00 hem 01 xx 00 formları
tables = []
i = 0
while i < len(dd) - 8:
    # imza: [01][xx][00] sonra artan uint16'lar 00 ile biter
    if dd[i] in (0x01,) and dd[i+2] == 0x00:
        j = i + 3
        offs = []
        while j + 2 < len(dd):
            v = u16(j)
            if v == 0: break
            if not (0 < v < 0x400 and (not offs or v > offs[-1])): break
            offs.append(v); j += 2
        if len(offs) >= 2 and j + 2 < len(dd) and u16(j) == 0:
            pool_off = j + 2
            tables.append({'sig': i, 'mid': dd[i+1], 'offs': offs, 'pool': pool_off,
                           'va': DATA_VA + i})
            i = pool_off + offs[-1] + 4  # havuz + muhtemel ikili kuyruk atla
            continue
    i += 1

print("yapı-sabitli tablo:", len(tables))
strings = []
for t in tables:
    pool = dd[t['pool']:t['pool']+t['offs'][-1]]
    b = [0] + t['offs']
    for a, c in zip(b, b[1:]):
        if c > a:
            strings.append({'va': DATA_VA + t['pool'] + a, 'tablo': hex(t['va']),
                            'sira': len(strings), 'bytes': pool[a:c].hex()})
print("toplam string:", len(strings))
allb = b''.join(bytes.fromhex(s['bytes']) for s in strings)
print("toplam bayt:", len(allb), "farklı bayt:", len(set(allb)))
print("alfabe:", sorted(set(allb)))
print("frekans:", Counter(allb).most_common(20))
json.dump(strings, open('/home/z/my-project/scripts/strings_ham.json', 'w'), ensure_ascii=False)
print("→ scripts/strings_ham.json")

# örnekler
for s in strings[:25]:
    bs = bytes.fromhex(s['bytes'])
    asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in bs)
    print(f"  {s['va']:08x} len={len(bs):3d} {asc}")
