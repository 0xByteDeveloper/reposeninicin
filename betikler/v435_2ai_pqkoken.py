#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/I: P/Q YAZARLARININ GİRDİ KÖKENİ — B zincirinin son halkası.
b121 B'si için: P=0xeed9fffb (yazan 0x105c7733 @101,080,518) ·
Q=0x177effee (yazan 0x1073ed83 @101,080,175).
Pencereler: yazar −60..+4. Girdi yazmaçları + komutlar.
Çıktı: v435_2ai_pq_koken.json
"""
import gzip
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge-dışı)'
    i = next(md.disasm(D[o:o + 15], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


TABLO_B120 = 0x1074848f
deger_etiket = {}
for b in range(115, 136):
    o = va2off(TABLO_B120 + 12 * (b - 120))
    a, x, y = struct.unpack('<III', D[o:o + 12])
    deger_etiket[a] = f'A_b{b}'
    deger_etiket[x] = f'X_b{b}'
    deger_etiket[y] = f'Y_b{b}'

HEDEFLER = [('Q_yazıcı', 101_080_175, 0x177effee),
            ('P_yazıcı', 101_080_518, 0xeed9fffb)]

SONUC = []
for et, hedef_insn, deger in HEDEFLER:
    LO, HI = hedef_insn - 55, hedef_insn + 4
    print(f'=== {et}: değer {deger:#010x} @{hedef_insn:,} ===')
    satirlar = []
    with gzip.open(f'{W}/v433u1_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > HI:
                break
            if n >= LO:
                satirlar.append((n, int(p[1], 16), int(p[2], 16), int(p[3], 16),
                                 int(p[4], 16), int(p[5], 16), int(p[6], 16),
                                 int(p[7], 16), int(p[9], 16)))
    print(f'{"insn":>11s} {"eip":>10s} {"eax":>10s} {"ebx":>10s} {"ecx":>10s} '
          f'{"edx":>10s} {"esi":>10s} {"edi":>10s}  komut')
    kayit = []
    for s in satirlar:
        n, eip, eax, ebx, ecx, edx, esi, edi, ebp = s
        komut = coz(eip)
        isaret = ''
        for v, ad in ((eax, 'EAX'), (ebx, 'EBX'), (ecx, 'ECX'), (edx, 'EDX'),
                      (esi, 'ESI'), (edi, 'EDI')):
            if v in deger_etiket:
                isaret += f'  ◆{ad}={deger_etiket[v]}'
        if v_isaret := (eax == deger or edx == deger or ecx == deger):
            isaret += '  ←HEDEF-DEĞER'
        print(f'{n:>11,} {eip:>10x} {eax:>10x} {ebx:>10x} {ecx:>10x} '
              f'{edx:>10x} {esi:>10x} {edi:>10x}  {komut}{isaret}')
        kayit.append({'insn': n, 'eip': hex(eip), 'eax': hex(eax), 'ebx': hex(ebx),
                      'ecx': hex(ecx), 'edx': hex(edx), 'komut': komut})
    SONUC.append({'etiket': et, 'satirlar': kayit})

json.dump(SONUC, open(f'{W}/v435_2ai_pq_koken.json', 'w'), indent=1)
print(f'→ v435_2ai_pq_koken.json ({time.time()-t0:.0f} sn)')
