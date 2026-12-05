#!/usr/bin/env python3
import struct

for ad in ('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
           '/home/z/my-project/work/binaries/metin2-mobware-v3.dll',
           '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'):
    D = open(ad, 'rb').read()
    pe = struct.unpack_from('<I', D, 0x3c)[0]
    nsec = struct.unpack_from('<H', D, pe + 6)[0]
    opt = struct.unpack_from('<H', D, pe + 20)[0]
    base = struct.unpack_from('<I', D, pe + 24 + 28)[0]
    print(f'=== {ad.split("/")[-1]} boyut={len(D):,} bölümler={nsec} base={hex(base)}')
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        isim = D[o:o+8].rstrip(b'\x00').decode(errors='replace')
        vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
        duz = 'DÜZ' if va == rp else 'FARKLI'
        print(f'  {isim:10s} VA=0x{va:08x} VSZ=0x{vsz:08x} RP=0x{rp:08x} RSZ=0x{rsz:08x} {duz}')
