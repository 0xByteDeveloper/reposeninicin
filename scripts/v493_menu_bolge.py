# -*- coding: utf-8 -*-
# V493-b: Menü .rdata bölgesi tam dökümü — ImGui widget tipleri + menü ağacı rekonstrüksiyonu
P = "/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll"
d = open(P, "rb").read()

i = d.find(b"WaitHack Radius")
print("WaitHack Radius off =", hex(i))
# 16KB cevre — menü string mahallesi
bas, son = i - 0x1800, i + 0x2000
print("bolge:", hex(bas), "-", hex(son))
rg = d[bas:son]

# stringleri cikar (min 3 yazdirilabilir)
import re
strs = []
cur = bytearray(); cur_off = 0
for k, b in enumerate(rg):
    if 32 <= b < 127:
        if not cur: cur_off = k
        cur.append(b)
    else:
        if len(cur) >= 3:
            strs.append((bas + cur_off, cur.decode('latin1')))
        cur = bytearray()
if len(cur) >= 3: strs.append((bas + cur_off, cur.decode('latin1')))

print("\n=== STRING MAHALLESİ (dosya ofseti - string) ===")
for off, s in strs:
    print("%08X  %r" % (off, s))
