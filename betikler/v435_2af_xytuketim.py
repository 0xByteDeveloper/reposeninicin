#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/F: X/Y TÜKETİMİ + İMLEÇ ÜRETİMİ — gerçek çizelge okuma penceresi.
  1) b120 gerçek okuma @101,070,200 çevresinde (±2500) X/Y görünürlüğü;
  2) b121 imleci (0x1074849b) izde İLK nerede göründü (üretim anı);
  3) boru [EDI] fetch adresleri — çizelgeye denk geliyor mu?
Çıktı: v435_2af_xy_tuketim.json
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

# iz: b120 okuma @101,070,200 · b121 okuma @101,793,491
OKUMA_B120 = 101_070_200
LO, HI = OKUMA_B120 - 2500, OKUMA_B120 + 800

xy_kume = {}
for b, (a, x, y) in CIZ.items():
    xy_kume[x] = f'X_b{b}'
    xy_kume[y] = f'Y_b{b}'
    xy_kume[a] = f'A_b{b}'

gorunen = []
edi_fetchler = []
imlec_b121 = 0x1074849b
imlec_ilk = None
satir_say = 0
with gzip.open(f'{W}/v433u1_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n > HI:
            break
        if n < LO:
            continue
        satir_say += 1
        eip = int(p[1], 16)
        regs = {'EAX': int(p[2], 16), 'EBX': int(p[3], 16), 'ECX': int(p[4], 16),
                'EDX': int(p[5], 16), 'ESI': int(p[6], 16), 'EDI': int(p[7], 16)}
        for ad, v in regs.items():
            if v in xy_kume:
                gorunen.append((n, hex(eip), ad, xy_kume[v], coz(eip)))
        # boru fetch'leri: [edi] okuyan komutlar
        komut = coz(eip)
        if 'edi]' in komut.replace(' ', '') and ('mov' in komut or 'lodsd' in komut):
            edi_fetchler.append((n, hex(eip), hex(regs['EDI']), komut))
        # b121 imleci ilk görünüm
        if imlec_ilk is None and imlec_b121 in regs.values():
            imlec_ilk = (n, hex(eip),
                         [ad for ad, v in regs.items() if v == imlec_b121], komut)

print(f'1) pencere [{LO:,}, {HI:,}] — {satir_say:,} satır')
print(f'   X/Y/A değerlerinin yazmaçta görünmesi: {len(gorunen)} kez')
for g in gorunen[:30]:
    print(f'   @{g[0]:,} {g[2]}={g[3]} · eip {g[1]} · {g[4]}')
if not gorunen:
    print('   → X/Y değerleri yazmaçta HİÇ görünmüyor (Y392: doğrudan tüketim YOK)')

print(f'\n2) [EDI] fetch sayısı pencerede: {len(edi_fetchler)}')
from collections import Counter
bolge = Counter()
for n, eip, edi, komut in edi_fetchler:
    if edi.startswith('0x10748'):
        bolge['ÇİZELGE'] += 1
    elif edi.startswith('0x106f'):
        bolge['VM-veri (0x106f10xx)'] += 1
    else:
        bolge[edi[:6]] += 1
print('   fetch bölge dağılımı:', dict(bolge.most_common(8)))

print(f'\n3) b121 imleci {imlec_b121:#x} ilk görünüm: {imlec_ilk}')

json.dump({'gorunen_xy': gorunen[:100],
           'edi_fetch_bolge': dict(bolge),
           'imlec_b121_ilk': imlec_ilk},
          open(f'{W}/v435_2af_xy_tuketim.json', 'w'), indent=1)
print(f'→ v435_2af_xy_tuketim.json ({time.time()-t0:.0f} sn)')
