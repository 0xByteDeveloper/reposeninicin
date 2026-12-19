#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-3: VERDİKT ANAHTAR EVRİMİ — stack-VM fazında EBX zinciri.
keylog [120,5M → 128,14M] penceresi: EBX değişimlerinin yoğunluğu, değer
uzayı, yürüyüş-fazıyla (b133-b197) karşılaştırma ve verdikte son yaklaşım.
Çıktı: v445_3_anahtar_evolim.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()

KL = json.load(open(f'{W}/v445u1_keylog.json'))
FAZ_BAS, FAZ_SON = 120_489_888, 128_141_565
YURUYUS_BAS = 101_000_000

faz = [r for r in KL if FAZ_BAS < r[0] <= FAZ_SON]
yuruyus = [r for r in KL if YURUYUS_BAS < r[0] <= FAZ_BAS]
print(f'stack-VM fazı: {len(faz):,} EBX değişimi · '
      f'yürüyüş fazı: {len(yuruyus):,}')

# yoğunluk (değişim/million)
faz_yog = len(faz) / ((FAZ_SON - FAZ_BAS) / 1e6)
yur_yog = len(yuruyus) / ((FAZ_BAS - YURUYUS_BAS) / 1e6)
print(f'yoğunluk: stack-VM {faz_yog:,.0f}/M · yürüyüş {yur_yog:,.0f}/M')

# değer uzayı
faz_deger = Counter(r[2] for r in faz)
tekil = len(faz_deger)
print(f'tekil EBX değeri: {tekil:,} · en sık 5: '
      f'{[(hex(v), c) for v, c in faz_deger.most_common(5)]}')

# son yaklaşım: son 50 değişim
son50 = faz[-50:]
geri_sayim = [r for r in faz if r[0] >= FAZ_SON - 200]
print(f'son 200 talimatta {len(geri_sayim)} değişim: '
      f'{[(r[0], hex(r[2])) for r in geri_sayim[-8:]]}')

# 0xailesi değerler (verdict anahtar sabitleri?)
sabit_aday = [v for v, c in faz_deger.most_common(20)]
print(f'sık değerler: {[hex(v) for v in sabit_aday[:10]]}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'stack_vm_fazi': {'degisim': len(faz), 'aralik': [FAZ_BAS, FAZ_SON],
                      'yogunluk_per_M': round(faz_yog),
                      'tekil_deger': tekil,
                      'en_sik_10': [{'ebx': hex(v), 'tekrar': c}
                                    for v, c in faz_deger.most_common(10)]},
    'yuruyus_fazi_karsilastirma': {'degisim': len(yuruyus),
                                   'yogunluk_per_M': round(yur_yog)},
    'son_yaklasim': [{'insn': r[0], 'ebx': hex(r[2])} for r in faz[-30:]],
    'not': 'EBX evrimi stack-VM fazında yürüyüş fazından ~{:.1f}x {}'.format(
        faz_yog / yur_yog if yur_yog else 0,
        'yoğun — anahtar karıştırma devrede' if faz_yog > yur_yog
        else 'seyrek'),
}
json.dump(SONUC, open(f'{W}/v445_3_anahtar_evolim.json', 'w'), indent=1)
print(f'→ v445_3_anahtar_evolim.json ({time.time()-t0:.0f} sn)')
