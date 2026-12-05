#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1k: ANAHTAR GÜNCELLEME KURALI TESTİ — fetch↔EBX hizalaması.
Hipotezler (V409 gramerinden):
  H1: EBX ^= raw_dword (dword fetch'inde) · EBX ^= raw_byte (bayt fetch'inde)
  H2: EBX ^= dec değeri (çözülmüş)
  H3: zincirli (birden çok xor — fetch sonrası ilk N EBX değişimi)
Yöntem: img2 fetch'leri (insn, addr, size) + keylog EBX değişimleri hizala;
  fetch'ten sonraki 60 talimat içindeki EBX delta'larını ham/çözülmüş değerle karşılaştır.
"""
import json
import struct
from collections import Counter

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

AKISLAR = [(0x10702d40, 0x10703350, 'A'), (0x10b86200, 0x10b86510, 'B'),
           (0x10b865c0, 0x10b86680, 'B2'), (0x1057cee0, 0x1057d1e0, 'C'),
           (0x1057d290, 0x1057d350, 'C2'), (0x10607a70, 0x10607b80, 'D')]

img2 = json.load(open(f'{W}/v413k1_img2_okuma.json'))
fetch = []
for r in img2:
    if not (123_250_000 <= r[0] <= 127_300_000):
        continue
    a = int(r[1], 16)
    for lo, hi, ad in AKISLAR:
        if lo <= a < hi:
            off = va2off(a)
            raw = int.from_bytes(D[off:off+r[2]], 'little')
            fetch.append((r[0], a, r[2], raw, ad, a - lo))
            break
fetch.sort()
print(f'sabit-faz fetch: {len(fetch):,}')

kl = json.load(open(f'{W}/v413k1_keylog.json'))
kl.sort()
print(f'keylog: {len(kl):,}')

# hizalama: her fetch sonrası 60 talimat içindeki EBX değişimleri
import bisect
kl_insn = [r[0] for r in kl]

def ebx_at(insn):
    i = bisect.bisect_right(kl_insn, insn) - 1
    return kl[i][2] if i >= 0 else None

sonuc = Counter()
ornek = []
for t, a, sz, raw, ad, ofset in fetch[:400]:
    ebx_once = ebx_at(t)
    # fetch sonrası ilk EBX değişimi
    i = bisect.bisect_right(kl_insn, t)
    if i >= len(kl):
        break
    t2, yazan, ebx_sonra, esi, ebp = kl[i]
    if t2 - t > 60:
        sonuc['uzak'] += 1
        continue
    delta = ebx_once ^ ebx_sonra if ebx_once is not None else None
    if delta is None:
        continue
    if delta == raw:
        sonuc['delta==raw'] += 1
    elif delta == (raw & 0xFF):
        sonuc['delta==raw_bayt'] += 1
    elif delta == raw ^ ebx_once:
        sonuc['delta==raw^ebx'] += 1
    else:
        sonuc['diger'] += 1
        if len(ornek) < 12:
            ornek.append((t, ad, sz, hex(raw), hex(ebx_once), hex(ebx_sonra), hex(delta), hex(yazan)))

print('sonuç dağılımı:', dict(sonuc))
print('\n"diger" örnekleri (fetch, akış, boyut, raw, EBXönce, EBXsonra, delta, yazanEIP):')
for o in ornek:
    print('  ', o)
