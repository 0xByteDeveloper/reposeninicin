#!/usr/bin/env python3
# K = [32,16,14,06,22,26,34,36] 8-bayt XOR anahtarı — faz hipotezlerini test et
import json
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]

K = bytes([0x32,0x16,0x14,0x06,0x22,0x26,0x34,0x36])

def coz(bs, faz):
    return bytes(b ^ K[(i + faz) % 8] for i, b in enumerate(bs))

# hipotezler: faz = 0 (string başı), faz = VA mod 8, faz = (VA - DATA_VA) mod 8
print("=== hipotez: faz = string-göreli 0 ===")
ok = 0; toplam = 0
for va, bs in strings[:20]:
    d = coz(bs, 0)
    print(f"  {hex(va)}: {d}")
print("\n=== hipotes: faz = VA & 7 ===")
for va, bs in strings[:20]:
    d = coz(bs, va & 7)
    print(f"  {hex(va)}: {d}")
print("\n=== hipotez: faz = (VA - DATA_VA) & 7 ===")
for va, bs in strings[:20]:
    d = coz(bs, (va - DATA_VA) & 7)
    print(f"  {hex(va)}: {d}")

# Okunabilirlik skorla her faz tanımı için TÜM korpus
def skor(bs):
    return sum(1 for b in bs if b == 0 or 32 <= b < 127) / len(bs)
for ad, f in [("string-göreli", lambda va, i: 0),
              ("VA&7", lambda va, i: va & 7),
              ("(VA-DATA)&7", lambda va, i: (va - DATA_VA) & 7)]:
    tot = 0; n = 0
    for va, bs in strings:
        d = coz(bs, f(va, 0))
        tot += skor(d) * len(bs); n += len(bs)
    print(f"skor[{ad}] = {tot/n:.4f}")
