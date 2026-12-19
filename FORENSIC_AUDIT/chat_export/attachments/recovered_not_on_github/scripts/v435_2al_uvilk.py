#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/L: u/v İLK ÜRETİM ANLARI — X/Y bağlantısı.
u = 0xeac18c53 ilk yazım @101,078,195 (0x10b49ea2 → 0x2f7b50)
v = 0xec9973b9 ilk yazım @101,080,020 (0x10723800 → 0x2f7b58)
Pencereler: yazım −70..+2. Amaç: EDX/EAX'ta u/v'yi ÜRETEN komut zinciri —
boru mu, çizelge X/Y mi?
Çıktı: v435_2al_uv_ilkuretim.json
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
izgildi = {}
for b in range(115, 136):
    o = va2off(TABLO_B120 + 12 * (b - 120))
    a, x, y = struct.unpack('<III', D[o:o + 12])
    izgildi[a] = f'A_b{b}'
    izgildi[x] = f'X_b{b}'
    izgildi[y] = f'Y_b{b}'
# u/v ve türevleri
takip = {0xeac18c53: 'u', 0xec9973b9: 'v', 0x153e73ac: '~u', 0x13668c46: '~v'}

HEDEFLER = [('u_ilk', 101_078_195, 0xeac18c53),
            ('v_ilk', 101_080_020, 0xec9973b9)]

SONUC = []
for et, hedef_insn, deger in HEDEFLER:
    LO, HI = hedef_insn - 70, hedef_insn + 3
    print(f'=== {et}: {deger:#010x} @{hedef_insn:,} ===')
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
                                 int(p[7], 16)))
    print(f'{"insn":>11s} {"eip":>10s} {"eax":>10s} {"ebx":>10s} {"ecx":>10s} '
          f'{"edx":>10s} {"esi":>10s} {"edi":>10s}  komut')
    kayit = []
    for s in satirlar:
        n, eip, eax, ebx, ecx, edx, esi, edi = s
        komut = coz(eip)
        isaret = ''
        for v, ad in ((eax, 'EAX'), (ebx, 'EBX'), (ecx, 'ECX'), (edx, 'EDX'),
                      (esi, 'ESI'), (edi, 'EDI')):
            if v in takip:
                isaret += f'  ◆{ad}={takip[v]}'
            if v in izgildi:
                isaret += f'  ◆{ad}={izgildi[v]}'
        if any(v == deger for v in (eax, ebx, ecx, edx)):
            isaret += '  ←HEDEF'
        print(f'{n:>11,} {eip:>10x} {eax:>10x} {ebx:>10x} {ecx:>10x} '
              f'{edx:>10x} {esi:>10x} {edi:>10x}  {komut}{isaret}')
        kayit.append({'insn': n, 'eip': hex(eip), 'eax': hex(eax),
                      'ebx': hex(ebx), 'ecx': hex(ecx), 'edx': hex(edx),
                      'komut': komut})
    SONUC.append({'etiket': et, 'satirlar': kayit})

json.dump(SONUC, open(f'{W}/v435_2al_uv_ilkuretim.json', 'w'), indent=1)
print(f'→ v435_2al_uv_ilkuretim.json ({time.time()-t0:.0f} sn)')
