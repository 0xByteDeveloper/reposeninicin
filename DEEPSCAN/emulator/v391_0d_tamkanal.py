#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0d: TAM KANAL BİRLEŞİMLİ ZEMİN DOĞRULUĞU.
Tüm kanalların KDF-okuma kayıtları (v376 mkdf1/mpiv2/spiv1/skdf1, v377 b/c/d,
v378 a/b/k/l/m) birleştir → runtime'da şifreli blob'u OKUNMUŞ isimler.
Sonra: envanterdeki 521 kayıt × okuma kapsaması.
Ek: yanlış-SEED kontrol taraması ile mekânsal karşılaştırma (gürültü testi)
+ bayt-düzeyi örnek dökümü.
"""
import json, glob, struct, re
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))

# ---- 1) TÜM KDF kanallarını birleştir ----
okunan = set()
kanal = {}
for yol in glob.glob('/home/z/my-project/work/v37[678]/*_kdf_reads.json'):
    ad = yol.split('/')[-1].replace('_kdf_reads.json', '')
    try:
        d = json.load(open(yol))
        kanal[ad] = len(d)
        for k in d:
            okunan.add(k[1])  # VA
    except Exception:
        pass
print(f"kanallar ({len(kanal)}):", kanal)
print(f"birleşik tekil okunan VA: {len(okunan):,}")

sonuc = []
for va_hex, sec, nm, uz in env:
    va = int(va_hex, 16)
    oku = sum(1 for i in range(uz) if va + i in okunan)
    sonuc.append([va_hex, nm, uz, oku, round(oku / uz, 2)])

kisa = [s for s in sonuc if len(s[1]) <= 5]
uzun = [s for s in sonuc if len(s[1]) > 5]
uzun_hit = [s for s in uzun if s[4] >= 0.5]
kisa_hit = [s for s in kisa if s[4] >= 0.5]
print(f"\nUZUN: {len(uzun_hit)}/{len(uzun)} doğrulandı · KISA: {len(kisa_hit)}/{len(kisa)} doğrulandı")
if kisa_hit:
    print("kısa-doğrulananlar:", [(s[1], s[0]) for s in kisa_hit])

# ---- 2) mekânsal gürültü testi: kısa isabetler nerede? ----
pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData
lo, hi = roff, roff + rsz


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed):
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(264))


KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')


def tara(KEY):
    out = []
    for off in range(lo, hi - 8):
        dl = []
        for i in range(65):
            d = KEY[i] ^ data[off + i]
            if d == 0:
                if len(dl) >= 4 and KELIME.match(bytes(dl)):
                    out.append((off, bytes(dl).decode('latin-1')))
                break
            if not (0x20 < d < 0x7f):
                break
            dl.append(d)
    return out


uzun_va = sorted(int(e[0], 16) for e in env if len(e[2]) > 5)
import bisect


def en_yakin_uzun_mesafe(va):
    i = bisect.bisect_left(uzun_va, va)
    return min([abs(va - uzun_va[j]) for j in (i - 1, i) if 0 <= j < len(uzun_va)],
               default=10 ** 9)


# doğru-SEED kısa isabetlerinin uzun-isme mesafe dağılımı
dogru_kisa = [(BASE + rva + (o - lo), n) for o, n in tara(key_stream(SEED)) if len(n) <= 5]
d_dag = Counter()
for va, n in dogru_kisa:
    m = en_yakin_uzun_mesafe(va)
    d_dag['<1KB' if m < 1024 else '1-4KB' if m < 4096 else '4-16KB' if m < 16384 else '>16KB'] += 1
print(f"\ndoğru-SEED kısa isabetleri ({len(dogru_kisa)}) uzun-isme mesafesi: {dict(d_dag)}")

for etiket, sk in (('SEED+1', SEED + 1), ('SEED^0x55', SEED ^ 0x55)):
    k = [(BASE + rva + (o - lo), n) for o, n in tara(key_stream(sk)) if len(n) <= 5]
    c = Counter()
    for va, n in k:
        m = en_yakin_uzun_mesafe(va)
        c['<1KB' if m < 1024 else '1-4KB' if m < 4096 else '4-16KB' if m < 16384 else '>16KB'] += 1
    print(f"kontrol {etiket:9s} kısa isabetleri ({len(k)})                 : {dict(c)}")

json.dump({'kanal': kanal, 'sonuc': sonuc,
           'kisa_dogrulanan': [[s[1], s[0]] for s in kisa_hit],
           'uzun_dogrulanan_sayi': len(uzun_hit)},
          open('/home/z/my-project/work/v380/v391_isim_tamkanal_capraz.json', 'w'), indent=1)
print("\n→ work/v380/v391_isim_tamkanal_capraz.json")
