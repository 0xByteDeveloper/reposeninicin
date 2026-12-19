#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2b: ÇİZELGE SINIRLARI — b23 başlangıcı · b1-b22 öncesi · geri-doğrulama.
  1) v427u1 (99,5M'den) izinde çizelge-okuma (0x10561fc9) EDX değerleri:
     b113-b119 girdileri GERİ-DOĞRULAMA (çizelge hipotezi izden ÖNCE çıkmıştı —
     bu yönüyle geri-dönüşüm teyidi);
  2) .retard1 bölüm yapısı: çizelge başlangıcı 0x10748003 (b23) — öncesindeki
     3 bayt + bölüm başı; girdi düzeni b23-b119 vs b120+ (yapısal);
  3) b22 ve öncesinin 12-bayt yuvaları: çöp mü, başka yapı mı?
Çıktı: v435_2b_cizelge_sinirlari.json
"""
import gzip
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
SEC_AD = {}
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'ignore')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
    SEC_AD[ad] = (va, vsz, rsz, rp)
ILK = min(b[0] for b in BOL)
print('bölümler:')
for ad, (va, vsz, rsz, rp) in SEC_AD.items():
    print(f'  {ad:10s} VA={va:#x} VSZ={vsz:#x} RSZ={rsz:#x} RP={rp:#x}')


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
TABLO_B23 = TABLO_B120 - 12 * (120 - 23)
print(f'\nçizelge b23 girdisi: {TABLO_B23:#x} (0x1074848f − 12×97)')

# ---- 1) bölüm başı ve çizelge öncesi ----
ret = SEC_AD.get('.retard1')
if ret:
    va, vsz, rsz, rp = ret
    print(f'.retard1: VA={va:#x} boyut={vsz:#x} — çizelge b23 girdisi bölümün '
          f'{TABLO_B23 - va}. baytında')
    bas_64 = oku(va, 64)
    print(f'bölüm ilk 64 bayt: {bas_64.hex()}')
    # b23'e kadarki baytlar (3 bayt):
    oncesi = oku(TABLO_B23 - 16, 16)
    print(f'b23 öncesi 16 bayt: {oncesi.hex()}')

# ---- 2) b1-b22 yuvaları (b23'den geriye 22 yuva) ----
print('\nb22 → b1 yuvaları (12 baytlık, çizelge başlangıcından geriye):')
yuvalar = []
for b in range(22, 0, -1):
    ad = TABLO_B23 - 12 * (23 - b)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    yuvalar.append({'blok': b, 'adres': hex(ad), 'A': f'0x{a:08x}',
                    'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'})
for y in yuvalar[-8:]:
    print(f"  b{y['blok']:2d} @{y['adres']}: A={y['A']} X={y['X']} Y={y['Y']}")
# yapısal ölçüm: A'ların yüksek-bayt dağılımı (çizelge içi b23+ ile karşılaştır)
def yuksek_bayt_dag(ad_bas, ad_son):
    from collections import Counter
    c = Counter()
    for ad in range(ad_bas, ad_son, 12):
        a = struct.unpack('<I', oku(ad, 4))[0]
        c[a >> 24] += 1
    return c

ic_dag = yuksek_bayt_dag(TABLO_B23, TABLO_B120)
dis_dag = yuksek_bayt_dag(TABLO_B23 - 12 * 22, TABLO_B23)
print(f'\nA yüksek-bayt dağılımı — çizelge içi (b23-b119): {dict(ic_dag)}')
print(f'A yüksek-bayt dağılımı — önceki 22 yuva: {dict(dis_dag)}')

# ---- 3) v427u1 geri-doğrulama: çizelge okumaları ----
print('\nv427u1 çizelge-okuma (mov ecx,[edx] @0x10561fc9):')
okumalar = []
with gzip.open(f'{W}/v427u1_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        if int(p[1], 16) != 0x10561fc9:
            continue
        n = int(p[0])
        edx = int(p[5], 16)
        okumalar.append((n, edx))
TABAN_CIZ = TABLO_B23
for n, edx in okumalar[:24]:
    if edx >= TABAN_CIZ:
        blok = 120 + (edx - TABLO_B120) // 12
        hane = (edx - TABLO_B120) % 12
    else:
        blok = None
        hane = None
    print(f'  @{n:,}: EDX={edx:#010x}' +
          (f' → b{blok} hane {hane}' if blok else ' (çizelge dışı)'))

json.dump({'retard1': {k: [hex(v[0]), hex(v[1])] for k, v in SEC_AD.items()
                       if k == '.retard1'},
           'tablo_b23': hex(TABLO_B23),
           'b22_b1_yuvalari': yuvalar,
           'ic_dag': {hex(k): v for k, v in ic_dag.items()},
           'dis_dag': {hex(k): v for k, v in dis_dag.items()},
           'v427u1_okumalar': [{'insn': n, 'edx': hex(e)} for n, e in okumalar[:40]]},
          open(f'{W}/v435_2b_cizelge_sinirlari.json', 'w'), indent=1)
print(f'→ v435_2b_cizelge_sinirlari.json ({time.time()-t0:.0f} sn)')
