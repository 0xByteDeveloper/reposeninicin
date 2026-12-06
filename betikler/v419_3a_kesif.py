#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-3a-kesif: SING bölge-üretim penceresinin yapısal keşfi.
v414s3_tamiz.txt [#141.1M, #141.3078M] — V416 bulgusu: yürüyüş süpürme
boşluğu [141.220.519, 141.306.990) = araya giren bölge fazı.
Amaç: (a) faz sınırlarını izden kesinleştir; (b) bölge fazı içindeki
yazım olaylarını ve bölge-listesi param üretimini tespit;
(c) CRC-32 döngüsü (21 EIP, tablo 0x10b51098) anatomisini izle."""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()

# ---- iz yükle ----
iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            iz[n] = tuple(int(x, 16) for x in p[1:10])
ns = sorted(iz)
print(f'iz: {len(ns)} satır · [#{ns[0]:,}, #{ns[-1]:,}] · {time.time()-t0:.0f} sn')

# ---- EIP dağılımı: 10k'luk aralıklarla benzersiz EIP sayısı ----
print('\naralık · benzersiz EIP · en sık 3 EIP:')
for lo in range(ns[0], ns[-1], 20000):
    hi = min(lo + 20000, ns[-1] + 1)
    eips = [iz[n][0] for n in ns if lo <= n < hi]
    c = Counter(eips)
    print(f'  [{lo:,},{hi:,}) · {len(c):5d} · '
          f'{[(hex(e), v) for e, v in c.most_common(3)]}')

# ---- CRC-32 döngü EIP'leri (V416: 21 benzersiz EIP) ----
# tablo 0x10b51098 okumaları olay günlüğünden
okuma = json.load(open(f'{W}/v414s3_olay_okuma.json'))
print(f'\nolay_okuma: {len(okuma)} kayıt')
tablo_okuma = [(int(i), a, v, e) for i, a, v, e in
               ((r[0], r[1], r[2], r[3]) for r in okuma)
               if 0x10b51098 <= int(a, 16) < 0x10b51098 + 0x400]
print(f'CRC tablosu (0x10b51098) okuma: {len(tablo_okuma)} · '
      f'insn aralığı [{min(int(t[0]) for t in tablo_okuma):,}, '
      f'{max(int(t[0]) for t in tablo_okuma):,}]')

# CRC döngüsünün EIP'leri
crc_eips = Counter(t[3] for t in tablo_okuma)
print(f'CRC döngüsü EIP sayısı: {len(crc_eips)} · en sık: '
      f'{[(hex(e), v) for e, v in crc_eips.most_common(5)]}')

# ---- süpürülen bölge: okuma adres coğrafyası ----
bolge_okuma = [(int(i), int(a, 16)) for i, a, v, e in
               ((r[0], r[1], r[2], r[3]) for r in okuma)
               if 0x10bee415 <= int(a, 16) < 0x10bee415 + 0x1014]
print(f'süpürülen bölge [0x10bee415,+0x1014) okuma: {len(bolge_okuma)}')
if bolge_okuma:
    print(f'  insn aralığı: [{min(x[0] for x in bolge_okuma):,}, '
          f'{max(x[0] for x in bolge_okuma):,}]')

# ---- yazma olayları: bölge fazı penceresindeki yazımlar ----
yazma = json.load(open(f'{W}/v414s3_olay_yazma.json'))
print(f'\nolay_yazma: {len(yazma)} kayıt · ilk: {yazma[0]} · son: {yazma[-1]}')

# V413 bölge-listesi yazma siteleri: crc @EIP 0x10b4988e · bas @EIP 0x10549235
crc_site = [r for r in yazma if r[3] == '0x10b4988e']
bas_site = [r for r in yazma if r[3] == '0x10549235']
print(f'crc yazım (@0x10b4988e): {len(crc_site)} · '
      f'{crc_site[:3] if crc_site else "-"}')
print(f'bas yazım (@0x10549235): {len(bas_site)} · '
      f'{bas_site[:3] if bas_site else "-"}')

# bölge-listesi yuvaları (V413: crc→[0x2f78ec], base→?)
yuva_crc = [r for r in yazma if r[1] == '0x2f78ec']
print(f'[0x2f78ec] yazımları: {len(yuva_crc)} · {yuva_crc[:5]}')

json.dump({'kesif': {
    'iz_satir': len(ns),
    'iz_aralik': [ns[0], ns[-1]],
    'crc_tablo_okuma': len(tablo_okuma),
    'crc_tablo_insn_aralik': [min(int(t[0]) for t in tablo_okuma),
                              max(int(t[0]) for t in tablo_okuma)] if tablo_okuma else None,
    'crc_eip_sayisi': len(crc_eips),
    'crc_eipler': {hex(e): v for e, v in crc_eips.most_common()},
    'bolge_okuma_sayi': len(bolge_okuma),
    'crc_site_yazim': len(crc_site),
    'bas_site_yazim': len(bas_site),
    'yuva_crc_yazim': len(yuva_crc),
}}, open(f'{W}/v419_3a_kesif.json', 'w'), indent=1)
print(f'\n→ v419_3a_kesif.json ({time.time()-t0:.0f} sn)')
