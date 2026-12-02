#!/usr/bin/env python3
"""V379 Görev 4: HASH2 BÖLGE-STATİKLİĞİ ÇÖZÜMÜ (Y96 düzeltmesinin kapanışı).
Soru: koşular-arası hash2 raw farkının (mkey11=0x08a768e0, mkey12=0x48adbcc6,
v377b=0xd7c7e520) kaynağı ne? İmaj hiç yazılmadığına göre (Y96):
  (a) girdi İŞARETÇİSİ mi değişiyor (okuma adresleri farklı)?
  (b) girdi DEĞERLERİ mi (statik olamaz — imaj)?
  (c) tohum/init mi?
Test: v377b (doğal) vs v378b (REGPATCH @#128,066,700 — hash2 başında!) kdf_reads
hash2 penceresi: okuma adres dizileri + değerler + ham final karşılaştırması."""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kr_b = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))
kr_p = json.load(open(f'{WORK}/v378/v378b_kdf_reads.json'))

# hash2 okuyucuları: veri baytı 0x105824db, tablo 0x105824ee
def hash2_veri(kr):
    return sorted([r for r in kr if r[3] == 0x105824db], key=lambda r: r[0])

vb = hash2_veri(kr_b)   # doğal
vp = hash2_veri(kr_p)   # REGPATCH'li
print(f"v377b (doğal):    {len(vb)} bayt okuması")
print(f"v378b (patch'li): {len(vp)} bayt okuması")

# (a) adres dizileri
ab = [r[1] for r in vb]
ap = [r[1] for r in vp]
ayni_adres = ab == ap
print(f"\nadres dizileri birebir aynı mı: {ayni_adres}")
if not ayni_adres:
    fark_adet = sum(1 for x, y in zip(ab, ap) if x != y)
    print(f"  farklı konum: {fark_adet}/{min(len(ab),len(ap))}")
    print(f"  v377b ilk adres: 0x{ab[0]:08x}, son: 0x{ab[-1]:08x}")
    print(f"  v378b ilk adres: 0x{ap[0]:08x}, son: 0x{ap[-1]:08x}")
    # farkın yapısı
    farklar = [(i, hex(x), hex(y)) for i, (x, y) in enumerate(zip(ab, ap)) if x != y]
    print(f"  ilk 5 fark: {farklar[:5]}")

# (b) değerler (aynı adreslerde)
if ayni_adres and len(vb) == len(vp):
    deger_fark = [(i, r1[1], r1[2], r2[2]) for i, (r1, r2) in enumerate(zip(vb, vp)) if r1[2] != r2[2]]
    print(f"\ndeğer farkı (aynı adreste): {len(deger_fark)}")
    for f in deger_fark[:5]:
        print(f"  #{f[0]} 0x{f[1]:08x}: doğal=0x{f[2]:x} patch'li=0x{f[3]:x}")

# (c) girdi bölgesi statiklik: okunan değerler imaj baytlarıyla eşleşiyor mu?
import struct
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts; bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))
def bayt(adres):
    rva = adres - 0x10000000
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d < rs: return img[ra+d]
    return None

eslesen = sum(1 for r in vb if bayt(r[1]) == (r[2] & 0xFF))
print(f"\nv377b okunan baytlar imajla eşleşiyor: {eslesen}/{len(vb)}")
eslesen_p = sum(1 for r in vp if bayt(r[1]) == (r[2] & 0xFF))
print(f"v378b okunan baytlar imajla eşleşiyor: {eslenen_p if False else eslesen_p}/{len(vp)}")

# (d) mkey11/12 ham farkının açıklaması: bu koşularda hash2 penceresi kayıtlı mı?
import os, glob
for ad in glob.glob(f'{WORK}/v375/*kdf*.json') + glob.glob(f'{WORK}/v376/*kdf*.json'):
    try:
        kr_x = json.load(open(ad))
        vx = hash2_veri(kr_x)
        if vx:
            ax = [r[1] for r in vx]
            print(f"\n{os.path.basename(ad)}: {len(vx)} bayt okuması, adres dizisi v377b ile aynı mı: {ax == ab}")
            if ax != ab and len(ax) > 3:
                print(f"  ilk/son: 0x{ax[0]:08x}/0x{ax[-1]:08x} (v377b: 0x{ab[0]:08x}/0x{ab[-1]:08x})")
    except Exception as ex:
        print(f"{ad}: {ex}")
