#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-2c: SÜPÜRME SEGMENT TABLOSU (sayfa-harita zaman-boşluklarından).
Model: aynı segmentteki ardışık sayfaların ilk-okuma zamanları ~65.520 aralıklı
(bir sayfa = 4.096 bayt × 16 talimat). Zaman boşluğu = segment sınırı.
ÇIKTI: segment listesi (başlangıç-bitiş VA) + sayı + E-tablosu (Y70) karşılaştırması.
"""
import json

WORK = '/home/z/my-project/work'
sh = json.load(open(f'{WORK}/v378/v399b_sayfa_harita.json'))
R1_VA, R1_VS = 0x10550000, 0x6b0320

kayit = []
for k, v in sh.items():
    pg = int(k, 16)
    ilk, son, sayac, ie, se = v
    kayit.append((ilk, son, pg, sayac, ie, se))
kayit.sort()

# .retard1 + çevre sayfaları segmentlere böl
SEG_SURE = 65520  # bir tam sayfanın süpürme süresi
segmentler = []
cur = None
for ilk, son, pg, sayac, ie, se in kayit:
    if pg == 0x1017c000:  # retard0 tek okuma — atla
        continue
    if cur is None:
        cur = {'pgs': [pg], 'ilk': ilk, 'son': son, 'sayilar': [sayac]}
    else:
        onceki_ilk = cur['pgs'] and sh.get(hex(cur['pgs'][-1]))[0]
        beklenen = onceki_ilk + SEG_SURE
        # aynı segment: adres ardışık VE zaman ~ardışık (±2 sayfa süresi pay)
        if pg == cur['pgs'][-1] + 0x1000 and abs(ilk - beklenen) < SEG_SURE * 2:
            cur['pgs'].append(pg)
            cur['son'] = son
            cur['sayilar'].append(sayac)
        else:
            segmentler.append(cur)
            cur = {'pgs': [pg], 'ilk': ilk, 'son': son, 'sayilar': [sayac]}
if cur:
    segmentler.append(cur)

print(f'toplam segment adayı: {len(segmentler)}')
print(f"{'#':>3} {'başlangıç':>12} {'bitiş':>12} {'sayfa':>6} {'süre-talimat':>13} {'ilk-#':>12}")
for i, s in enumerate(segmentler):
    bas = s['pgs'][0]
    son_pg = s['pgs'][-1]
    print(f"{i:>3} 0x{bas:08x} 0x{son_pg:08x}+ {len(s['pgs']):>6} {s['son']-s['ilk']:>13,} #{s['ilk']:>12,}")

# toplam süpürülen bayt
toplam = sum((len(s['pgs'])) * 4096 for s in segmentler)
print(f'\ntoplam sayfa: {sum(len(s["pgs"]) for s in segmentler)} · ~bayt: {toplam:,}')
# segment sürelerinin toplamı vs pencere
print(f"segment süre toplamı: {sum(s['son']-s['ilk'] for s in segmentler):,} talimat")
print(f"pencere toplam (ilk segment başı → son segment sonu): "
      f"{segmentler[-1]['son']-segmentler[0]['ilk']:,}")
json.dump([{'bas': hex(s['pgs'][0]), 'son_pg': hex(s['pgs'][-1]),
            'sayfa': len(s['pgs']), 'ilk': s['ilk'], 'son': s['son']}
           for s in segmentler],
          open(f'{WORK}/v380/v400_segment_tablosu.json', 'w'), indent=1)
print('→ v400_segment_tablosu.json')
