#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1g: FETCH MEKANİZMASI — düzeltilmiş effective-address çözümü.
Ders (1f): ESP = akış imleci (0x10702f55 = akış-A içi!). [esp+reg] = fetch.
Yöntem: capstone detail ile gerçek bellek operand adresi (reg+reg+imm);
  akış bölgelerine düşen OKUMA talimatları = fetch-site'ler;
  yaz_pencere'de akış-bölgelerine yazım var mı (self-modifying akış?).
"""
import json
import re
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import *
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
REGMAP = {X86_REG_EAX: 2, X86_REG_EBX: 3, X86_REG_ECX: 4, X86_REG_EDX: 5,
          X86_REG_ESI: 6, X86_REG_EDI: 7, X86_REG_EBP: 8, X86_REG_ESP: 9}

AKISLAR = [
    (0x10702d40, 0x10703350, 'A'),
    (0x10b86200, 0x10b86510, 'B'),
    (0x10b865c0, 0x10b86680, 'B2'),
    (0x1057cee0, 0x1057d1e0, 'C'),
    (0x1057d290, 0x1057d350, 'C2'),
    (0x10607a70, 0x10607b80, 'D'),
]

iz = []
with open(f'{W}/v413k1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            iz.append([int(p[0])] + [int(x, 16) for x in p[1:10]])
print(f'iz: {len(iz)}')

fetch = []
for i in range(len(iz) - 1):
    kayit = iz[i]
    eip = kayit[1]
    off = va2off(eip)
    if off is None:
        continue
    try:
        tal = next(md.disasm(D[off:off+16], eip))
    except StopIteration:
        continue
    for op in tal.operands:
        if op.type != X86_OP_MEM:
            continue
        mem = op.mem
        adr = 0
        ok = True
        if mem.base != 0:
            kol = REGMAP.get(mem.base)
            if kol is None:
                ok = False
                break
            adr += kayit[kol]
        if mem.index != 0:
            kol = REGMAP.get(mem.index)
            if kol is None:
                ok = False
                break
            adr += kayit[kol] * mem.scale
        adr += mem.disp
        for lo, hi, ad in AKISLAR:
            if ok and lo <= adr < hi:
                fetch.append((kayit[0], eip, ad, adr - lo, tal.mnemonic,
                              tal.op_str, i, 'okuma' if op.access & 1 else 'yazma'))
                break
        break

print(f'akış-bölgesi bellek erişimi: {len(fetch)}')
print('\n--- erişim türlerine göre ---')
tur = Counter((f[7], f[4]) for f in fetch)
for t, c in tur.most_common(12):
    print(f'  {t}: {c}')

print('\n--- OKUMA fetch-site EIP bazinda ---')
okuma = [f for f in fetch if f[7] == 'okuma']
eip_say = Counter(hex(f[1]) for f in okuma)
print(f'benzersiz: {len(eip_say)}')
for e, c in eip_say.most_common(16):
    ornek = next(f for f in okuma if hex(f[1]) == e)
    print(f'  {e}: {c}×  {ornek[4]} {ornek[5]}  → akış-{ornek[2]}+{ornek[3]}')

print('\n--- fetch dizisi (ilk 20 okuma) ---')
for f in okuma[:20]:
    print(f'  #{f[0]:,} 0x{f[1]:08x}: {f[4]} {f[5]} → {f[2]}+{f[3]}')

# yaz_pencere'de akış bölgelerine yazım (self-modifying kontrolü)
yaz = json.load(open(f'{W}/v413k1_yaz_pencere.json'))
akis_yaz = [r for r in yaz
            if any(lo <= int(r[1], 16) < hi for lo, hi, _ in AKISLAR)]
print(f'\nakış-bölgelerine yazım (yaz_pencere): {len(akis_yaz)}')
for r in akis_yaz[:8]:
    print(f'  #{r[0]:,} [{r[1]}] = {r[3]} @EIP {r[4]}')

# ESP'in zaman evrimi — akış imleci olarak
print('\nESP değerleri (ilk görülen 20 benzersiz):')
görülen = []
for k in iz:
    esp = k[9]
    if esp not in görülen:
        görülen.append(esp)
        if len(görülen) >= 20:
            break
for v in görülen:
    etiket = ''
    for lo, hi, ad in AKISLAR:
        if lo <= v < hi:
            etiket = f' → akış-{ad}+{v-lo}'
    print(f'  0x{v:08x}{etiket}')
