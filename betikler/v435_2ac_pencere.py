#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/C: B-ÜRETİM PENCERESİ — izden tam komut akışı çözümleme.
Soyacının bulduğu B-üretim anları (0x1055ec98 'mov [ebp+4],eax'):
  b121 B=0xf9a70015 @101,080,620 · b122 B=0x66805c16 @101,803,911
  (ikisi de v433u1 iz penceresi içinde)
Amaç: üretimden 90 insn geriye — hangi fetch'ler ([EDI]), hangi boru
dönüşümleri, hangi EBX anahtarları B'yi üretiyor? X/Y çizelge dwordları
boruya nerede giriyor?
Çıktı: v435_2ac_buretim_pencere.json + konsol dökümü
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


HEDEFLER = [
    ('b121_B', 101_080_620, 0xf9a70015),
    ('b122_B', 101_803_911, 0x66805c16),
]

SONUC = []
for et, hedef_insn, hedef_deger in HEDEFLER:
    satirlar = []
    with gzip.open(f'{W}/v433u1_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > hedef_insn + 2:
                break
            if n >= hedef_insn - 90:
                satirlar.append((n, int(p[1], 16), int(p[2], 16), int(p[3], 16),
                                 int(p[4], 16), int(p[5], 16), int(p[6], 16),
                                 int(p[7], 16), int(p[9], 16)))
    print(f'=== {et}: B={hedef_deger:#010x} üretiliyor @{hedef_insn:,} ===')
    print(f'{"insn":>11s} {"eip":>10s} {"eax":>10s} {"ebx":>10s} {"ecx":>10s} '
          f'{"edx":>10s} {"esi":>10s} {"edi":>10s}  komut')
    kayit = []
    for s in satirlar:
        n, eip, eax, ebx, ecx, edx, esi, edi, ebp = s
        komut = coz(eip)
        isaret = ''
        if eax == hedef_deger and n <= hedef_insn:
            isaret = '  ← B EAX-ta'
        if eip == 0x1055ec98:
            isaret += '  ★B-YAZIM'
        if 'edi' in komut and ('[' in komut):
            isaret += '  [EDI-fetch?]'
        print(f'{n:>11,} {eip:>10x} {eax:>10x} {ebx:>10x} {ecx:>10x} '
              f'{edx:>10x} {esi:>10x} {edi:>10x}  {komut}{isaret}')
        kayit.append({'insn': n, 'eip': hex(eip), 'eax': hex(eax), 'ebx': hex(ebx),
                      'ecx': hex(ecx), 'edx': hex(edx), 'esi': hex(esi),
                      'edi': hex(edi), 'ebp': hex(ebp), 'komut': komut})
    SONUC.append({'etiket': et, 'hedef': hex(hedef_deger), 'satirlar': kayit})

json.dump(SONUC, open(f'{W}/v435_2ac_buretim_pencere.json', 'w'), indent=1)
print(f'→ v435_2ac_buretim_pencere.json ({time.time()-t0:.0f} sn)')
