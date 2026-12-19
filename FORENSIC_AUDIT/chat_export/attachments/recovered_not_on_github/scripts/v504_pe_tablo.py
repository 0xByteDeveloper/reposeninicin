#!/usr/bin/env python3
"""Orijinal (paketli) loader bolum tablosu + EP — v504 karari icin zemin."""
import struct

YOL = '/home/z/my-project/download/metin2-mobware-v3-loader.ORIGINAL.exe'
b = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', b, 0x3C)[0]
assert b[pe:pe+4] == b'PE\0\0'
makine, nsane, _, _, opt, cizgi = struct.unpack_from('<HHIIIH', b, pe + 4)
ep = struct.unpack_from('<I', b, pe + 24 + 16)[0]
ib = struct.unpack_from('<I', b, pe + 24 + 28)[0]
print(f'bolum sayisi={cizgi}  EP RVA=0x{ep:x}  ImageBase=0x{ib:x}  boyut=0x{len(b):x}')
print(f"{'ad':<10}{'VA':>10}{'VSZ':>10}{'RAW':>10}{'RSZ':>10}{'krk':>8}")
for i in range(cizgi):
    o = pe + 24 + opt + i * 40
    ad = b[o:o+8].rstrip(b'\0').decode('latin-1')
    vsz, va, rsz, raw = struct.unpack_from('<IIII', b, o + 8)
    krk = struct.unpack_from('<H', b, o + 36)[0]
    print(f'{ad:<10}0x{va:>08x}0x{vsz:>08x}0x{raw:>08x}0x{rsz:>08x}0x{krk:>06x}')
    if rsz == 0 and vsz > 0:
        print(f'          -> RAW=0: bellekte sifir eslenmis, dosyada icerik YOK (unpack hedefi)')
