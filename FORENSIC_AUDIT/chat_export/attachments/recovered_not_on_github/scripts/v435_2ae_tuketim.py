#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/E: ÇİZELGE TÜKETİM MEKANİZMASI — A-üretim penceresi + X/Y iz-araması.
  1) mov ecx,[edx] @0x10561fc9 (çizelge okuma) olaylarını izden çıkar:
     EDX (imleç) değerleri → çizelge adresleri; ardışık girdi ilerlemesi;
     penceredeki boru fetch'leri ([EDI]) — imleç üretimi;
  2) X/Y dwordları bant penceresinde yazmaçta görünüyor mu (Y392)?
Çıktı: v435_2ae_cizelge_tuketim.json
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
# ---- 1) A-üretim (çizelge okuma) olayları ----
a_olaylari = []
with gzip.open(f'{W}/v433u1_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip != 0x10561fc9:
            continue
        n = int(p[0])
        edx = int(p[5], 16)
        a_olaylari.append((n, edx))
print(f'{len(a_olaylari)} çizelge-okuma (mov ecx,[edx] @0x10561fc9)')
onceki = None
for n, edx in a_olaylari:
    girdi = (edx - TABLO_B120) // 12 + 120 if edx >= TABLO_B120 else None
    fark = f'{edx - onceki:+d}' if onceki else ''
    print(f'  @{n:,}: EDX={edx:#010x} → b{girdi} (hane {(edx-TABLO_B120)%12}) {fark}')
    onceki = edx

# ---- 2) ilk olayın penceresi: imleç üretimi + X/Y görünürlüğü ----
if a_olaylari:
    n0, edx0 = a_olaylari[0]
    LO, HI = n0 - 60, n0 + 30
    print(f'\npencere @{LO:,}-@{HI:,} (ilk çizelge okuma @{n0:,}):')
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
    # X/Y değerleri (b120-b141) — görünürlük kontrolü
    CIZ = {}
    for b in range(118, 145):
        o = va2off(TABLO_B120 + 12 * (b - 120))
        a, x, y = struct.unpack('<III', D[o:o + 12])
        CIZ[b] = (a, x, y)
    xy_kume = {}
    for b, (a, x, y) in CIZ.items():
        xy_kume[x] = ('X', b)
        xy_kume[y] = ('Y', b)
    print(f'{"insn":>11s} {"eip":>10s} {"eax":>10s} {"ebx":>10s} {"ecx":>10s} '
          f'{"edx":>10s} {"esi":>10s} {"edi":>10s}  komut')
    for s in satirlar:
        n, eip, eax, ebx, ecx, edx, esi, edi = s
        komut = coz(eip)
        isaret = ''
        for v, ad in ((eax, 'EAX'), (ebx, 'EBX'), (ecx, 'ECX'), (edx, 'EDX'),
                      (esi, 'ESI'), (edi, 'EDI')):
            if v in xy_kume:
                isaret += f'  ◆{ad}={xy_kume[v][0]}_b{xy_kume[v][1]:d}'
        if eip == 0x10561fc9:
            isaret += '  ★ÇİZELGE-OKUMA'
        print(f'{n:>11,} {eip:>10x} {eax:>10x} {ebx:>10x} {ecx:>10x} '
              f'{edx:>10x} {esi:>10x} {edi:>10x}  {komut}{isaret}')

json.dump({'a_olaylari': [{'insn': n, 'edx': hex(e)} for n, e in a_olaylari],
           'cizelge': {str(b): [hex(a), hex(x), hex(y)]
                       for b, (a, x, y) in CIZ.items()}},
          open(f'{W}/v435_2ae_cizelge_tuketim.json', 'w'), indent=1)
print(f'→ v435_2ae_cizelge_tuketim.json ({time.time()-t0:.0f} sn)')
