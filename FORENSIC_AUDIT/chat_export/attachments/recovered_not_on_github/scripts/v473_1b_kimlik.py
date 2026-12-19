#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-1b: (i) reloc blok çözümlemesi — 2 baytlık entry'ler (0x1337 işaretleyici),
(ii) decode .data/.text içinde okunabilir diziler → yazılım kimliği,
(iii) .rsrc farkının doğası (yeni paketli vs eski paketli)."""
import json
import lzma
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32

KOK = '/home/z/my-project'
YENI = open(f'{KOK}/upload/Singularity.vmp.dll', 'rb').read()
ESKI_P = open(f'{KOK}/work/binaries/Singularity_final.dll', 'rb').read()

py = pe32.PE32(YENI)
pe_ = pe32.PE32(ESKI_P)


def bolum(veri, p, ad):
    b = [x for x in p.bolumler if x.ad == ad][0]
    return veri[b.ham:b.ham + b.rsz]


def rva_ham(p, rva):
    for b in p.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None


# ---- (i) reloc blok çözümlemesi ----
rel = bolum(YENI, py, '.reloc')
print('== .reloc blokları (yeni) ==')
i = 0
blok_say = 0
tip_say = {}
while i + 8 <= len(rel):
    rva, boyut = struct.unpack_from('<II', rel, i)
    if boyut == 0 or boyut > len(rel) - i:
        break
    es = i + 8
    for j in range(es, i + boyut, 2):
        e = struct.unpack_from('<H', rel, j)[0]
        tip, ofs = e >> 12, e & 0xFFF
        tip_say[tip] = tip_say.get(tip, 0) + 1
        if e == 0x1337:
            print(f'  blok @{rva:#x}: 0x1337 işaretleyici (tip1-ofs337)')
    blok_say += 1
    i += boyut
print(f'  blok sayısı: {blok_say} · tip dağılımı: {tip_say}')
rel_e = bolum(ESKI_P, pe_, '.reloc')
tip_say_e = {}
i = 0
while i + 8 <= len(rel_e):
    rva, boyut = struct.unpack_from('<II', rel_e, i)
    if boyut == 0 or boyut > len(rel_e) - i:
        break
    for j in range(i + 8, i + boyut, 2):
        e = struct.unpack_from('<H', rel_e, j)[0]
        tip_say_e[e >> 12] = tip_say_e.get(e >> 12, 0) + 1
    i += boyut
print(f'  eski tip dağılımı: {tip_say_e}')

# ---- (ii) decode akışlarda okunabilir diziler ----
mf = json.load(open(f'{KOK}/out/ec54b642cbf5d166210a8523df3b902750f23bb60ad27ab99e3a49f352dc8832/manifest.json'))
akislar = mf['asamalar']['lzma']['akislar']


def decode(a):
    src_ham = rva_ham(py, int(a['src_rva'], 16))
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                              filters=[{'id': lzma.FILTER_LZMA1,
                                        'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}])
    return d.decompress(YENI[src_ham:src_ham + 0x2000000])


import re
for a in akislar:
    dst = int(a['dst_rva'], 16)
    veri = decode(a)
    # DLL isimleri
    dlls = sorted(set(re.findall(rb'[A-Za-z0-9_\-]{3,30}\.dll', veri)))
    if dlls:
        print(f'== .{ "text" if dst==0x1000 else "rdata" if dst==0xce000 else "data" if dst==0x17a000 else "fyb0" } @rva {dst:#x} — DLL adları: {[d.decode() for d in dlls[:15]]}')
    # ilginç anahtar kelimeler
    for kw in (b'Singularity', b'singularity', b'SING', b'vmprotect', b'VMProtect', b'3.9', b'Metin', b'metin2'):
        n = veri.count(kw)
        if n:
            ix = veri.find(kw)
            print(f'   {kw!r} x{n} — ilk @{dst + ix:#x}: {veri[max(0,ix-24):ix+40]}')

# ---- (iii) .rsrc fark doğası ----
r_y, r_e = bolum(YENI, py, '.rsrc'), bolum(ESKI_P, pe_, '.rsrc')
fark = sum(1 for x, y in zip(r_y, r_e) if x != y)
print(f'== .rsrc: {len(r_y)} B, {fark} farklı bayt ({100*fark/len(r_y):.0f}%)')
print('   yeni ilk-32:', r_y[:32].hex())
print('   eski ilk-32:', r_e[:32].hex())
