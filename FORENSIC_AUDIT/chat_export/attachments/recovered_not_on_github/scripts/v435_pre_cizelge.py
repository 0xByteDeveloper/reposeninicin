#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-pre: ÖNCÜL ÖNGÖRÜ DOSYASI HAZIRLIĞI (Y398 disiplini — 1. aşama).
v435u1 izi ANALİZ EDİLMEDEN ÖNCE yazılacak öngörülerin ham maddesi:
  1) A-çizelgesi ileri girdileri (b142-b148): A·X·Y dwordları;
  2) bilinen bantların A/B değerleri (v433_2c üçlü yasa) + çizelge X/Y —
     B-payı kapalı formu türetimi için taban veri.
Bu betik YALNIZCA STATİK İMGE + eski iz verileri okur (v435u1 YOK).
Çıktı: v435_pre_cizelge_veri.json (zaman damgalı)
"""
import hashlib
import json
import struct
import time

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


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


TABLO_B120 = 0x1074848f

# ---- 1) çizelge girdileri b118-b150 (A·X·Y) ----
girdiler = {}
for blok in range(118, 151):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    girdiler[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                      'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}
print('çizelge girdileri (b118-b150):')
for blok in range(133, 151):
    g = girdiler[blok]
    print(f"  b{blok} @{g['adres']}: A={g['A']} X={g['X']} Y={g['Y']}")

# ---- 2) bilinen bantların A/B (üçlü yasa doğrulanmış bantlar) ----
d2c = json.load(open(f'{W}/v433_2c_uclu_yasa.json'))
bilinen = []
for r in d2c['uclu_yasa']['bantlar']:
    bilinen.append({'yuruyus': r['yuruyus'], 'A': r['A'], 'B': r['B'],
                    'eax_kolu': r['eax_kolu_gercek'],
                    'ecx_kolu': r['ecx_kolu_gercek'],
                    'rva': r['rva_gercek']})
print(f'\nbilinen A/B bantları: {len(bilinen)}')

# ---- 3) v434 bantları (b133-b141) — v434_1 testinden A değerleri + iz ----
d1 = json.load(open(f'{W}/v434_1_b136_test.json'))
v434_bantlar = []
for t in d1.get('tablo_ekseni', {}).get('bantlar', []):
    if 'A' in t:
        v434_bantlar.append(t)
print(f'v434 A-doğrulanmış bantlar: {len(v434_bantlar)} (b133-b141)')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'amac': 'V435 ÖNCÜL öngörü ham verisi — v435u1 izi okunmadan önce',
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
    'cizelge_girdileri_b118_b150': {str(k): v for k, v in girdiler.items()},
    'bilinen_ab_bantlari': bilinen,
    'v434_bantlari': v434_bantlar,
}
json.dump(SONUC, open(f'{W}/v435_pre_cizelge_veri.json', 'w'), indent=1)
print(f'→ v435_pre_cizelge_veri.json ({time.time()-t0:.0f} sn)')
