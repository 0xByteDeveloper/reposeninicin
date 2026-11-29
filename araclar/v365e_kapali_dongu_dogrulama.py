#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v365e_kapali_dongu_dogrulama.py — GERÇEK birebir doğrulama (C2 oracle):
test_v365.exe (orijinal) vs TESTV365_dst1000.bin (kendi motorumuzla şifrelenip çözülen)
1. .text bayt-bayt birebirlik + fark blokları
2. OEP 0x13F0 bölgesi 32/32
3. Tüm bölümler: .data/.rdata/.idata/.tls doluluk
"""
import struct, os

def pe_bolumler(f):
    data = open(f, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    nsec = struct.unpack_from('<H', data, e+6)[0]
    opt_size = struct.unpack_from('<H', data, e+20)[0]
    ep = struct.unpack_from('<I', data, e+24+16)[0]
    secs = {}
    for i in range(nsec):
        so = e + 24 + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs[ad] = (va, vsz, rsz, ra)
    return data, ep, secs

BASE = '/home/z/my-project'
orj_f = f'{BASE}/work/toolchain/test_v365.exe'
coz_f = f'{BASE}/work/binaries/cozulen/TESTV365_dst1000.bin'

orj, orj_ep, orj_secs = pe_bolumler(orj_f)
coz = open(coz_f, 'rb').read()

va, vsz, rsz, ra = orj_secs['.text']
orj_text = orj[ra:ra+rsz]
print(f'.text: orijinal {len(orj_text)} bayt vs çözülen {len(coz)} bayt')
uz = min(len(orj_text), len(coz))
ayni = sum(1 for a, b in zip(orj_text[:uz], coz[:uz]) if a == b)
print(f'  birebir: {ayni}/{uz} (%{100*ayni/uz:.2f})')

# fark blokları
farklar = []
i = 0
while i < uz:
    if orj_text[i] != coz[i]:
        j = i
        while j < uz and orj_text[j] != coz[j]: j += 1
        farklar.append((i, j - i))
        i = j
    else:
        i += 1
print(f'  fark blokları: {len(farklar)} adet, toplam {sum(u for _, u in farklar)} bayt')
for off, u in farklar[:10]:
    print(f'    @.text+{hex(off)} ({u} bayt): orj={orj_text[off:off+12].hex(" ")} coz={coz[off:off+12].hex(" ")}')

# OEP 32/32
ep_yerel = orj_ep - va
es = sum(1 for a, b in zip(orj_text[ep_yerel:ep_yerel+32], coz[ep_yerel:ep_yerel+32]) if a == b)
print(f'\nOEP {hex(orj_ep)} (orijinal .text içinde): 32 baytın {es}i birebir')
print(f'  orijinal OEP baytları: {orj_text[ep_yerel:ep_yerel+32].hex(" ")}')

# diğer bölümler
print('\nDiğer bölümler (orijinal vs çözülen akışlar):')
for ad, dst in (('.data', 0x9000), ('.rdata', 0xa000), ('.eh_frame', 0xb000), ('.edata', 0xe000), ('.idata', 0xf000), ('.tls', 0x10000)):
    f = f'{BASE}/work/binaries/cozulen/TESTV365_dst{dst:x}.bin'
    if not os.path.exists(f):
        print(f'  {ad:10s}: akış YOK'); continue
    coz_b = open(f, 'rb').read()
    va2, vsz2, rsz2, ra2 = orj_secs.get(ad, (0, 0, 0, 0))
    orj_b = orj[ra2:ra2+rsz2]
    uz2 = min(len(orj_b), len(coz_b))
    if uz2 == 0:
        print(f'  {ad:10s}: orijinalde raw yok (VSZ {hex(vsz2)})'); continue
    ayni2 = sum(1 for a, b in zip(orj_b[:uz2], coz_b[:uz2]) if a == b)
    print(f'  {ad:10s}: {ayni2}/{uz2} birebir (%{100*ayni2/uz2:.1f}) | orj {len(orj_b)}B coz {len(coz_b)}B')
