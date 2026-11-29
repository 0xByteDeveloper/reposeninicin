#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tc_toplu.py — Tum ORJ 3.9.4 + V341 varyantlarini Y30/Y22/Y16/Y15 yontemleriyle tesHis et."""
import os, json, sys
sys.path.insert(0, '/home/z/my-project/scripts')
from tc_analiz import analiz

base = '/home/z/my-project/work/binaries/derlenen'
orj_klasor = f'{base}/VMProtect3.9.4'
bizim_klasor = f'{base}/v341_3.5.1_yukselt_3.9.4e'
orijinal = f'{orj_klasor}/test641.exe'

dosyalar = sorted(f for f in os.listdir(orj_klasor) if f.endswith('.exe') and f != 'test641.exe')
sonuclar = {'ORJ': {}, 'V341': {}}

print(f"{'DOSYA':48s} {'BOYUT':>10s} {'SANAL':>5s} {'ILK-BAYT':>8s} {'DETAY':>24s} {'PROPS':>5s}")
print("-" * 110)
for ad in dosyalar:
    for etiket, klasor in (('ORJ', orj_klasor), ('V341', bizim_klasor)):
        yol = f'{klasor}/{ad}'
        if not os.path.exists(yol): continue
        r = analiz(yol, orijinal)
        if not r: continue
        sonuclar[etiket][ad] = r
        if etiket == 'ORJ':
            ib = r.get('hedef_ilk_bayt') or {'tip': '-', 'detay': '(bulunamadi)'}
            props = len(r.get('lzma_props_aday', []))
            pi = 'VAR' if r.get('packer_info') else '-'
            print(f"{ad:48s} {r['boyut']:>10d} {r['sanal_bolum_sayisi']:>5d} {str(ib['tip']):>8s} {str(ib['detay'])[:24]:>24s} {props:>5d} {pi}")

# Ozet tablo: ORJ vs V341 boyut orani
print("\n" + "=" * 110)
print("ORJ vs V341 BOYUT KARSILASTIRMASI")
print("=" * 110)
print(f"{'DOSYA':48s} {'ORJ':>10s} {'V341':>10s} {'ORAN':>8s}")
for ad in dosyalar:
    o = sonuclar['ORJ'].get(ad, {}).get('boyut', 0)
    b = sonuclar['V341'].get(ad, {}).get('boyut', 0)
    if o and b:
        print(f"{ad:48s} {o:>10d} {b:>10d} {b/o:>8.2f}x")

json.dump(sonuclar, open('/home/z/my-project/work/binaries/toplu_analiz.json', 'w'), indent=1)
print("\n[kaydedildi] toplu_analiz.json")
