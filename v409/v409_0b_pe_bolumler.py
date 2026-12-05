#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-0b: MOB ve SING PE bölüm tabloları — kayıt-bölgesi/SVM bölgesinin
bölüm eşlemesi + SING keşif penceresi seçimi."""
import struct

def bolumler(yol):
    d = open(yol, 'rb').read(0x1000)
    e_lfanew = struct.unpack_from('<I', d, 0x3c)[0]
    mach, nsec = struct.unpack_from('<HH', d, e_lfanew + 4)[0:2]
    opt_sz = struct.unpack_from('<H', d, e_lfanew + 20)[0]
    base = struct.unpack_from('<I', d, e_lfanew + 24 + 28)[0]
    out = []
    off = e_lfanew + 24 + opt_sz
    for i in range(nsec):
        nm = d[off:off+8].rstrip(b'\0').decode('latin1')
        vsz, va, rsz, ro = struct.unpack_from('<IIII', d, off + 8)
        out.append((nm, va, vsz, base + va))
        off += 40
    return base, out

for ad, yol in [('MOB', '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'),
                ('SING', '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll')]:
    base, bs = bolumler(yol)
    print(f'=== {ad} (taban 0x{base:08x}) ===')
    for nm, va, vsz, ab in bs:
        print(f'  {nm:<10} RVA 0x{va:08x} · VSize 0x{vsz:08x} ({vsz/1024:,.0f} K) · VA 0x{ab:08x}')

# MOB kritik adreslerin bölüm eşlemesi
print('\n=== MOB kritik adresler ===')
mob_base, mob_bs = bolumler('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll')
for etiket, a in [('kayıt-bölge başı', 0x106e453e), ('kayıt-bölge sonu', 0x106f6d89),
                  ('SVM akışı', 0x106ea6aa), ('CRC tablosu (3.)', 0x1075d7e0),
                  ('ad-tohum', 0x10615fe0), ('el-sıkışma adım tablosu', 0x106b6767)]:
    for nm, va, vsz, ab in mob_bs:
        if ab <= a < ab + max(vsz, 0x1000):
            print(f'  {etiket:<24} 0x{a:08x} → {nm}')
            break
