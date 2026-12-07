#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-2c: SING v414s3 REGEN DOĞRULAMASI — arşivle birebir.
Yeniden üretilen v414s3_* günlükleri ↔ v418_arsiv/v393_ham kopyaları
(gzip) karşılaştırması + iz penceresi temel istatistikleri.
Birebir → kampanya motoru (v418_2c) güvenle başlatılabilir."""
import gzip
import json

W = '/home/z/my-project/work/v393'
ARS = '/home/z/my-project/work/v418_arsiv/v393_ham'

SONUC = {}
for ad in ('v414s3_son_yazma.json', 'v414s3_son_okuma.json',
           'v414s3_keylog.json', 'v414s3_olay_okuma.json',
           'v414s3_olay_yazma.json', 'v414s3_api_insn.json',
           'v414s3_blob_sira.json', 'v414s3_rdtsc.json'):
    try:
        yeni = json.load(open(f'{W}/{ad}'))
    except FileNotFoundError:
        SONUC[ad] = 'YOK (yeni)'
        continue
    try:
        with gzip.open(f'{ARS}/{ad}.gz', 'rt') as f:
            eski = json.load(f)
    except FileNotFoundError:
        SONUC[ad] = f'arsiv YOK · yeni {len(yeni):,}'
        continue
    SONUC[ad] = {'yeni': len(yeni), 'arsiv': len(eski),
                 'birebir': yeni == eski}
    print(f"{ad}: yeni {len(yeni):,} ↔ arşiv {len(eski):,} → "
          f"{'BİREBİR ✓' if yeni == eski else 'FARK ✗'}")

# iz penceresi temel istatistiği
LO, HI = 141198200, 141307695
n, ilk, son = 0, None, None
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            k = int(p[0])
            if k < LO:
                continue
            if k >= HI:
                break
            n += 1
            if ilk is None:
                ilk = k
            son = k
print(f"\niz penceresi [{LO:,},{HI:,}): {n:,} satır · ilk #{ilk:,} · son #{son:,}")
SONUC['iz_pencere'] = {'satir': n, 'ilk': ilk, 'son': son,
                       'beklenen': HI - LO}
tam = (n == HI - LO and ilk == LO)
print(f"tam kapsam: {'✓ KESİNTİSİZ' if tam else '✗ eksik/fazla'}")
SONUC['iz_tam_kapsam'] = tam

json.dump(SONUC, open(f'{W}/v426_2c_sing_regen_dogrulama.json', 'w'), indent=1)
print('→ v426_2c_sing_regen_dogrulama.json')
