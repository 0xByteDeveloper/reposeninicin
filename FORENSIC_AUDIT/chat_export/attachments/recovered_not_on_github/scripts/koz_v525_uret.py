#!/usr/bin/env python3
"""koz_v525_uret v2 — V524 + disk-CRC tablosunun TAMAMININ yeni sarmal-anahtarla
yeniden kodlanması. KozCRC'in canlı 'sonuc duzeltmesi'nin statik karsiligi:
  kayit#0 crc: 0x00946bfb -> fcrc(yamali[0x120:+0x390fd4)) = 0x2f089a8a
  kayit#1-3 degerleri ayni; anahtar zinciri yeni crc'den uretilir.
Cikti: V525.exe + PC icin 40 baytlik (0x4236f5..0x42371d) fark-yamasi hexi.
"""
import struct

rol7 = lambda x: ((x << 7) | (x >> 25)) & 0xFFFFFFFF
r32 = lambda b, o: struct.unpack_from('<I', b, o)[0]

_LUT = []
for i in range(256):
    v = i
    for _ in range(8):
        v = (v >> 1) ^ (0xEDB88320 if v & 1 else 0)
    _LUT.append(v)

def fcrc(d):
    v = 0
    for b in d:
        v = (v >> 8) ^ _LUT[(v ^ b) & 0xFF]
    return (~v) & 0xFFFFFFFF

SEED = 0x66d152a1
TABLO = 0x4236ed
# ORIGINAL'dan cozulen 4 kayit (degerleri ayni kalir; #0'in crc'si yenilenir)
KAYITLAR = [(0x120, 0x390fd4, 0x00946bfb),
            (0xdc,   0x3c,     0x0d2adb96),
            (0x3910f8, 0x925f1, 0x9a0b2ffa),
            (0x1,    0xd7,     0xf5a64c6c)]

def ana():
    v524 = bytearray(open('download/metin2-mobware-v3-loader.V524.exe', 'rb').read())
    for site in (0x17a4a, 0x36073d):
        assert v524[site:site+2] == b'\x31\xc9', f'site 0x{site:x} yamasi yok!'
    yeni_crc0 = fcrc(bytes(v524[0x120:0x120+0x390fd4]))
    kayitlar = KAYITLAR.copy()
    kayitlar[0] = (0x120, 0x390fd4, yeni_crc0)
    v525 = bytearray(v524)
    k = SEED
    blok = bytearray()
    for (st, ln, cr) in kayitlar:
        k1 = rol7(k) ^ st          # start alanindan sonraki anahtar
        k2 = rol7(k1) ^ ln          # length alanindan sonraki anahtar
        blok += struct.pack('<III', st ^ k, ln ^ k1, cr ^ k2)
        k = rol7(k2) ^ cr          # sonraki kayidin anahtari
    v525[TABLO:TABLO+len(blok)] = blok
    open('download/metin2-mobware-v3-loader.V525.exe', 'wb').write(bytes(v525))
    print(f'kayit#0 yeni crc = 0x{yeni_crc0:08x}; tablo yeniden kodlandi (48 bayt @ 0x{TABLO:x})')
    # fark bulteni
    fark = [i for i in range(len(v524)) if v524[i] != v525[i]]
    print(f'V524 vs V525 fark: {len(fark)} bayt, aralik 0x{min(fark):x}..0x{max(fark):x}')
    hexfark = bytes(v525[min(fark):max(fark)+1]).hex()
    print(f'PC fark-yamasi: ofset 0x{min(fark):x}, {max(fark)+1-min(fark)} bayt:')
    print(hexfark)
    # dogrulama: ileri yuruyus
    k = SEED
    tamam = True
    for j, (st, ln, cr) in enumerate(kayitlar):
        off = TABLO + 12*j
        s2 = r32(v525, off) ^ k; k = rol7(k) ^ s2
        l2 = r32(v525, off+4) ^ k; k = rol7(k) ^ l2
        c2 = r32(v525, off+8) ^ k; k = rol7(k) ^ c2
        hesap = fcrc(bytes(v525[s2:s2+l2]))
        ok = (s2, l2, c2) == (st, ln, cr) and hesap == c2
        tamam &= ok
        print(f'  kayit#{j} [0x{s2:x},+0x{l2:x}) crc=0x{c2:08x} hesap=0x{hesap:08x} {"OK" if ok else "FARK"}')
    print('V525 TUM KAYITLAR ESLESIYOR' if tamam else 'HATA: tablo bozuk!')
    return 0 if tamam else 1

if __name__ == '__main__':
    import sys
    sys.exit(ana())
