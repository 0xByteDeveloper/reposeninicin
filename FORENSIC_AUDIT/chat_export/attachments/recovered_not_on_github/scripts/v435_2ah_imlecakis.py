#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/H: ÇİZELGE İMLEÇ AKIŞI — hangi hane, hangi-site, hangi sırada.
Pencere: b120 döngüsü [101,069,000, 101,071,000]. İzdeki TÜM yazmaç değerleri
taranır; çizelge-adresleri (0x1074848f..0x107484b0) ve X_b120 değeri aranan
kronolojik akış çıkar. Amaç: A(+0)·X(+4)·Y(+8) okuma sırası + siteler.
Çıktı: v435_2ah_imlec_akis.json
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
# çizelge adres etiketleri: b115-b124 tüm haneler
ad_etiket = {}
for b in range(115, 125):
    for hane, ad in ((0, 'A'), (4, 'X'), (8, 'Y')):
        ad_etiket[TABLO_B120 + 12 * (b - 120) + hane] = f'{ad}_b{b}'
# değerler: X_b120 ve b119/b121 X/Y (çapraz kontrol)
deger_etiket = {}
for b in (119, 120, 121):
    o = va2off(TABLO_B120 + 12 * (b - 120))
    a, x, y = struct.unpack('<III', D[o:o + 12])
    deger_etiket[a] = f'A_b{b}'
    deger_etiket[x] = f'X_b{b}'
    deger_etiket[y] = f'Y_b{b}'

LO, HI = 101_069_000, 101_071_000
akis = []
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
        eip = int(p[1], 16)
        regs = [('EAX', int(p[2], 16)), ('EBX', int(p[3], 16)),
                ('ECX', int(p[4], 16)), ('EDX', int(p[5], 16)),
                ('ESI', int(p[6], 16)), ('EDI', int(p[7], 16))]
        for ad, v in regs:
            et = ad_etiket.get(v) or deger_etiket.get(v)
            if et:
                akis.append((n, hex(eip), ad, et, coz(eip)))

print(f'pencere [{LO:,}, {HI:,}] — çizelge-adres/değer görünümleri: {len(akis)}')
# yalnız İLK görünüm (adres/değer başına)
gorulen = set()
for n, eip, ad, et, komut in akis:
    anahtar = (ad, et)
    if anahtar in gorulen:
        continue
    gorulen.add(anahtar)
    print(f'  @{n:,} {ad} = {et:8s} · eip {eip} · {komut}')

json.dump([{'insn': n, 'eip': eip, 'reg': ad, 'etiket': et, 'komut': k}
           for n, eip, ad, et, k in akis],
          open(f'{W}/v435_2ah_imlec_akis.json', 'w'), indent=1)
print(f'→ v435_2ah_imlec_akis.json ({time.time()-t0:.0f} sn)')
