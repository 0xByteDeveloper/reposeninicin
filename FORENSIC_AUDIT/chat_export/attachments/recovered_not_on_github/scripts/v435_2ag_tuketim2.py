#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/G: ÇİZELGE GİRDİSİNİN TAM TÜKETİMİ — X/Y okuma noktaları.
Y_b120 @101,069,908'de ECX'ten yığına yazıldı. Geriye doğru: X/Y/A'nın
okunduğu KOMUTLAR (edx+4 / edx+8 dolaylı okumalar) + tam dizi.
Çıktı: v435_2ag_girdi_tuketim.json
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
CIZ = {}
for b in range(115, 145):
    o = va2off(TABLO_B120 + 12 * (b - 120))
    a, x, y = struct.unpack('<III', D[o:o + 12])
    CIZ[b] = (a, x, y)

xy_kume = {}
for b, (a, x, y) in CIZ.items():
    xy_kume[x] = f'X_b{b}'
    xy_kume[y] = f'Y_b{b}'
    xy_kume[a] = f'A_b{b}'
# çizelge okuma adresleri (girdi bazları + haneler)
ad_kume = {}
for b in range(115, 145):
    for hane, ad in ((0, 'A'), (4, 'X'), (8, 'Y')):
        ad_kume[TABLO_B120 + 12 * (b - 120) + hane] = f'{ad}_b{b}'

LO, HI = 101_069_600, 101_070_260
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

print(f'pencere [{LO:,}, {HI:,}] — {len(satirlar)} satır')
print(f'{"insn":>11s} {"eip":>10s} {"eax":>10s} {"ebx":>10s} {"ecx":>10s} '
      f'{"edx":>10s} {"esi":>10s} {"edi":>10s}  komut')
kayit = []
for s in satirlar:
    n, eip, eax, ebx, ecx, edx, esi, edi, ebp = s
    komut = coz(eip)
    isaret = ''
    for v, ad in ((eax, 'EAX'), (ebx, 'EBX'), (ecx, 'ECX'), (edx, 'EDX'),
                  (esi, 'ESI'), (edi, 'EDI'), (ebp, 'EBP')):
        if v in xy_kume:
            isaret += f'  ◆{ad}={xy_kume[v]}'
        if v in ad_kume:
            isaret += f'  ◆◆{ad}=&{ad_kume[v]}'
    if '[edx' in komut.replace(' ', ''):
        isaret += '  ←EDX-dolaylı'
    print(f'{n:>11,} {eip:>10x} {eax:>10x} {ebx:>10x} {ecx:>10x} '
          f'{edx:>10x} {esi:>10x} {edi:>10x}  {komut}{isaret}')
    kayit.append({'insn': n, 'eip': hex(eip), 'eax': hex(eax), 'ebx': hex(ebx),
                  'ecx': hex(ecx), 'edx': hex(edx), 'edi': hex(edi),
                  'ebp': hex(ebp), 'komut': komut, 'isaret': isaret.strip()})

json.dump(kayit, open(f'{W}/v435_2ag_girdi_tuketim.json', 'w'), indent=1)
print(f'→ v435_2ag_girdi_tuketim.json ({time.time()-t0:.0f} sn)')
