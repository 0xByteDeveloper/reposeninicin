#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-3c: SING tanımlayıcı adayı — DOĞRU eşlemeyle statik çözüm + geçiş
slot-yazımlarından bölge listesi kurulumu (Görev 3).
Ders (V411-1c): UNPACKED dll'ler RAW düzende — VA→ofset bölüm tablosuyla.
SING adayı [0x10ae344f, 0x10ae35d1): .UzA2 bölümü içi.
Testler:
  S1 statik decode (doğru baytlar) — dword'lar bölge adresi/CRC/boyut mu?
  S2 geçiş-1/2/3 slot-yazımlarındaki imaj adresleri (0x10776b48, 0x1077d461,
     0x10509888...) — bunlar SING süpürme bölge başlangıçları mı? CRC doğrula!
  S3 SING motoru formülü = M1/M2/M3 ailesi (init=0, final NOT)?
"""
import json
import struct

YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode()
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))


def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d, isim
    return None, '?'


def oku(va, n):
    out = b''
    while n > 0:
        off, _ = va2off(va)
        if off is None:
            out += b'\x00' * n
            break
        out += D[off:off + n]
        if len(out) >= n:
            break
        # bölüm sınırı nadiren keser — basit yol
        break
    return out[:n]


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc32_aile(data, init=0):
    s = init
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


print('SING bölümleri:', [(b[0], hex(b[1]), hex(b[4])) for b in BOL])

# ---- S1: aday statik decode (doğru eşleme) ----
ADAY, ADAY_SON = 0x10ae344f, 0x10ae35d1
off, bolum = va2off(ADAY)
print(f'\n[S1] aday {hex(ADAY)} → dosya ofset {hex(off)} ({bolum})')
blok = D[off:off + (ADAY_SON - ADAY)]
print(f'blok {len(blok)} B · ilk 40 B: {blok[:40].hex()}')
n = len(blok) // 5
ciftler = []
for i in range(n):
    dw = struct.unpack_from('<I', blok, i * 5)[0]
    b = blok[i * 5 + 4]
    ciftler.append((dw, b))
dws = [d for d, _ in ciftler]
icte = sum(1 for d in dws if BASE <= d < BASE + len(D))
print(f'(dword,byte) çift: {n} · dword imaj-içi: {icte}/{n}')
print('ilk 10:', [(hex(d), hex(b)) for d, b in ciftler[:10]])

# ---- S2: geçiş slot-yazımlarından bölge listesi ----
sp = json.load(open('/home/z/my-project/work/v392/v410_3a_sing_program.json'))
adim = sp['adimlar']


def insnof(a):
    return a.get('insn_bayt') or 0


pencereler = [(440_000, 560_000, 'geçiş-1'), (890_000, 900_000, 'geçiş-2'),
              (1_370_000, 1_460_000, 'geçiş-3')]
tum_adresler = []
for lo, hi, ad in pencereler:
    sec = [a for a in adim if lo <= insnof(a) <= hi]
    # slot-yazımlarındaki imaj adresleri (0x10xxxxxx)
    adr = [(insnof(a), s, v) for a in sec for s, v in a.get('slot_yaz', [])
           if BASE <= v < BASE + 0xc00000]
    print(f'\n[{ad}] {len(sec)} adım · imaj-adresi yazımı: {len(adr)}')
    for t, s, v in adr[:14]:
        print(f'  #{t:,} slot{s} ← {hex(v)}')
    tum_adresler += [(ad, t, s, v) for t, s, v in adr]

# benzersiz imaj adresleri — bunlar bölge başlangıcı adayı
benzersiz = sorted({v for _, _, _, v in tum_adresler})
print(f'\nbenzersiz imaj adresi: {len(benzersiz)}')
print([hex(v) for v in benzersiz[:30]])

# SING bölge sonları nerede? — geçişlerdeki yüksek adresler bölge sonu olabilir
# CRC doğrulaması için bölge [başl,son) çiftleri gerekir — şimdilik envanter.
# Ardışık adres çiftleri (başl→son) var mı?
cift_adr = []
for i in range(len(benzersiz) - 1):
    if benzersiz[i+1] > benzersiz[i]:
        cift_adr.append((benzersiz[i], benzersiz[i+1]))
print(f'artan çift sayısı: {len(cift_adr)} · ilk 10 boyut:',
      [hex(b - a) for a, b in cift_adr[:10]])
