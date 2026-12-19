#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-0b: Singularity.vmp.dll (.fyb ailesi) — .fyb1 kalıcı-IAT hipotezi sınama
(Ö11 SING .UzA1 + Ö33 IMGUIM .x' paraleli) + .reloc/reloc envanteri.
"""
import struct
from vmp394 import pe32

V = open('/home/z/my-project/upload/Singularity.vmp.dll', 'rb').read()
p = pe32.PE32(V)
pe_off = struct.unpack('<I', V[0x3c:0x40])[0]
SOI = struct.unpack('<I', V[pe_off + 0x18 + 0x38:pe_off + 0x18 + 0x3c])[0]

print('SizeOfImage:', hex(SOI))

# --- .fyb1: kalıcı IAT? ---
fyb1 = [s for s in p.bolumler if s.ad == '.fyb1'][0]
ham = V[fyb1.ham:fyb1.ham + fyb1.rsz]
n = len(ham) // 4
dwords = struct.unpack('<%dI' % n, ham[:n * 4])
nonzero = [d for d in dwords if d]
print('.fyb1: %d dword, sıfır-olmayan %d' % (n, len(nonzero)))
print('  ilk 12 nonzero:', [hex(d) for d in nonzero[:12]])

gecerli = [d for d in nonzero if 0x1000 <= d < SOI]
print('  geçerli RVA:', len(gecerli), '/', len(nonzero))
b = {'text': (0x1000, 0xce000), 'rdata': (0xce000, 0x17a000),
     'data': (0x17a000, 0x766000), 'fyb0': (0x766000, 0xad2000),
     'fyb2': (0xad3000, 0x1408000)}
for ad, (lo, hi) in b.items():
    print('  %s e işaret: %d' % (ad, sum(1 for d in gecerli if lo <= d < hi)))

# --- eski SING_final .UzA1 ile karşılaştır (yapısal rol) ---
E = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
pe_ = pe32.PE32(E)
uz = [s for s in pe_.bolumler if s.ad == '.UzA1'][0]
eham = E[uz.ham:uz.ham + uz.rsz]
en_ = len(eham) // 4
edw = struct.unpack('<%dI' % en_, eham[:en_ * 4])
enz = [d for d in edw if d]
print()
print('eski .UzA1: %d dword, sıfır-olmayan %d (Ö11: 89)' % (en_, len(enz)))

# --- .reloc: her iki dosyada — VMP reloc korur mu? ---
for etiket, veri, pp in (('YENİ .reloc', V, p), ('ESKİ .reloc', E, pe_)):
    r = [s for s in pp.bolumler if s.ad == '.reloc'][0]
    rham = veri[r.ham:r.ham + r.rsz]
    print('%s: rsz=%#x ilk-16: %s' % (etiket, r.rsz, rham[:16].hex()))
