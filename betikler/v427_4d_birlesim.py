#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-4d: SING dış-gövde nihai birleşim (statik + ampirik)."""
import json

statik = json.load(open('work/v393/v427_4a_prolog_statik.json'))
NIHAI = {
 'bolum': 'V427-4 — SING dış-gövde prolog semantiği',
 'statik': {
   p: {'eip': v['eip'],
               'canli_talimatlar': [t['talimat'] for t in v['talimatlar']
                                    if t['sinif'].startswith('CANLI')],
               'olu_sayisi': sum(1 for t in v['talimatlar']
                                 if t['sinif'].startswith('ÖLÜ'))}
   for p, v in statik.items()},
 'ampirik_yasalar': {
   'prolog_acigi': ('her prolog handler açıklığı TAM 5 bytecode baytı '
                    '(EBPΔ=5 · 278/278 açıklık · %100)'),
   'prolog_sira': ('poz0→poz1→poz2→poz3→poz4 sıralı 5-li — dispatch hedef '
                   'dizisinde 31 tam geçiş'),
   'yurutum': {'poz0': 56, 'poz1': 56, 'poz2': 56, 'poz3': 55,
               'poz4': 55, 'poz5': 13},
   'desifre_anahtari_BL': ('küme {70, 181, 57, 18, 76} · 18 değişim/55 adım '
                           '— segment-başı anahtarlama'),
   'poz5_veri_akisi': ('.UzA2 içine işaretçi tablosu — 0x105cfa01 ilk, sonra '
                       '0x105d7709 ↔ 0x10ac227c dönüşümlü (7/6 kez, ~45K '
                       'talimat periyodu)'),
   'poz5_acigi': ('EBPΔ=248 · ESIΔ=+44 dword · blok 576 talimat — '
                  'uzunluk-sınıfı segment yürütümü')},
 'hukum': ('Dış gövde prologu: 5 handler sıralı blok — her biri fetch+EBP++'
           '+xor dl,bl (poz2 deşifresiz istisna) · her açıklık 5 bayt · '
           'poz5 [esi] işaretçi akışından .UzA2 segment adreslerini yükler '
           '(iki segment dönüşümlü) · segment anahtarı BL segment-başında '
           'değişir · VM programı katmanlı: poz5(segment seç) → prolog(5 '
           'bayt deşifre) → iç çevrim 21×12 (Y366) → uzunluk-sınıfı gövdesi'),
 'y366_duzeltme': ('Y366 +2 bayt/tur iç-çevrim turu içindi; dış-gövde '
                   'prolog açıklığı 5 bayt — iki ölçü farklı katmanlar')}
json.dump(NIHAI, open('work/v393/v427_4_sing_disgovde_nihai.json', 'w'),
          indent=1, ensure_ascii=False)
print('v427_4_sing_disgovde_nihai.json yazıldı')
