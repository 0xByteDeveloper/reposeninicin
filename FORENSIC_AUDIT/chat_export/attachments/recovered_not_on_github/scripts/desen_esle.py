#!/usr/bin/env python3
# Desen-imzası eşleştirmesi: şifreli string ↔ düzmetin menü etiketi
import json, re
from collections import defaultdict

strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]

# .rdata'daki düz menü etiketleri (0xaa4e94-0xaa5800 bölgesi + genel)
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
blob = data[0xaa4e00:0xaa6000]
plain = []
for m in re.finditer(rb'[\x20-\x7e]{3,}', blob):
    s = m.group().decode()
    # yalnız insan-okur etiketler (desen içeren teknik stringleri ele)
    if re.search(r'[A-Za-z]{3}', s) and not re.search(r'[?{}]%', s) and '%' not in s and '\\' not in s:
        plain.append(s)
plain = list(dict.fromkeys(plain))
print(f"düzmetin aday: {len(plain)}")

def imza(bs):
    """tekrar deseni: 'Wall Hack' → [0,1,2,2,3,4,5,6,7,8] benzeri"""
    gor = {}
    out = []
    for b in bs:
        if b not in gor: gor[b] = len(gor)
        out.append(gor[b])
    return tuple(out)

# şifreli → imza; düz → imza
sifre_imza = defaultdict(list)
for va, bs in strings:
    sifre_imza[(len(bs), imza(bs))].append((va, bs))

plain_imza = defaultdict(list)
for s in plain:
    sb = s.encode()
    plain_imza[(len(sb), imza(sb))].append(s)

esles = set(sifre_imza) & set(plain_imza)
print(f"desen-eşleşen (uzunluk+imza): {len(esles)}")

# eşleşmelerden sembol→harf eşlemeleri türet ve çapraz doğrula
harita = defaultdict(dict)  # cipher_bayt → {char: oy}
for k in sorted(esles, key=lambda x: -x[0]):
    for va, bs in sifre_imza[k]:
        for s in plain_imza[k]:
            for b, ch in zip(bs, s):
                harita[b][ch] = harita[b].get(ch, 0) + 1
            print(f"  {hex(va)} ({len(bs)}) ↔ \"{s}\"")

print("\nsembol eşlemeleri (oy sırasıyla):")
for b in sorted(harita, key=lambda b: -sum(harita[b].values())):
    top = sorted(harita[b].items(), key=lambda kv: -kv[1])
    if len(top) > 1 or top[0][1] > 1:
        print(f"  {b:02x} → {top}")
