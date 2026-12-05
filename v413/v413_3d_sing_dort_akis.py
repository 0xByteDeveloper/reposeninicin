#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-3d: SING DÖRT GEÇİŞ AKIŞININ STATİK YAPISI (Görev 3/4 birleşik).
Akışlar (v411_3e geçiş slot-yazımlarından): 0x10ae344f · 0x10603f6a ·
  0x10baeb49 · 0x1060491c — 5-bayt (dword,byte) kayıt formatı beklentisi.
Soru: (a) her akışın kayıt sayısı; (b) dword'lar bölge tabanı/CRC/uzunluk mu;
  (c) toplam kayıt ≈ 197 bölge mi (aile parametre mimarisi)?
"""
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
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

AKISLAR = [0x10ae344f, 0x10603f6a, 0x10baeb49, 0x1060491c]
IMG_SON = BASE + 0xc100000

for akis in AKISLAR:
    off = va2off(akis)
    # akış uzunluğu: 5-bayt kayıtlar halinde — dword'lar anlamlı olana dek
    # (sonlu akış: dword=0 veya kayıt sayısı tükendiğinde)
    print(f'\n=== akış 0x{akis:08x} (dosya ofset 0x{off:x}) ===')
    kayitlar = []
    for i in range(400):
        o = off + i * 5
        if o + 5 > len(D):
            break
        dw = struct.unpack_from('<I', D, o)[0]
        b = D[o + 4]
        kayitlar.append((dw, b))
        # sonlanma: art arda 3 sıfır dword veya imaj-dışı anlamsız desen
    # dword istatistikleri
    dws = [d for d, _ in kayitlar]
    sifir = sum(1 for d in dws if d == 0)
    imaj_ici = sum(1 for d in dws if BASE <= d < IMG_SON)
    print(f'  ilk 80 kayıt: sıfır-dword {sifir} · imaj-içi {imaj_ici}')
    print(f'  ilk 16 kayıt: {[(hex(d), hex(b)) for d, b in kayitlar[:16]]}')
    # imaj-içi dword'lar: bölge tabanı mı? (v413_3c kanıtlı tabanlarla çapraz)
    import json
    kanitli = json.load(open('/home/z/my-project/work/v393/v413_3c_sing_bolge_aritilmis.json'))
    tabanlar = set(int(t, 16) for t in kanitli['tekil'].keys())
    es = sum(1 for d in dws if d in tabanlar)
    print(f'  kanıtlı-197-tabandan eşleşen dword: {es}')
