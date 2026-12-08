#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431 tamamlanma analizi JSON'u — teslimat."""
import json
import shutil

W = '/home/z/my-project/work/v393'

ANALIZ = {
 'tur': 'V431 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşışırlığı: MOB ~%99,999+ · '
                 'SING ~%99,3+ (değişmedi)',
 'katman_2': {
  'MOB': {
   'V430': 95.0, 'V431': 96.0,
   'kazanim': 'b121 üç-eksen (yasa 121/121 · denklem 41/41 · zincir '
              '6/6) + b122 üç-eksen BONUS (122/122 · 42/42 · 7/7 — bir '
              'tur erken) + beşinci çapa 850.000/850.000 tam-band · '
              'üretici üretim zinciri KOMUT-SEVİYESİNDE çözüldü (17 '
              'adım · kelebek 5/5 · tohum düzeltmesi · rolling-key '
              'birleşimi)',
  },
  'SING': {
   'V430': 83.5, 'V431': 85.0,
   'kazanim': 'işçi gövdeler EVRENSEL yapı: EBX rolling-key + A1/X2 '
              'kapalı form 1228/1228 + bayt borusu 746/746 + terminal '
              'dispatch 634/634 + EBX kapanışı 634/634 · 120 kanuni '
              'aile yapısı tanımlı · 74 aile uçtan-uca %100',
  },
  'GENEL': {
   'V430': 90.4, 'V431': 91.6,
   'formul': 'MOB×0.6 + SING×0.4',
  },
 },
 'kalan_basliklar': [
  'payload (post-OEP) — ağırlık ~%20 (MOB) · ~%23 (SING)',
  'üretici 0x0605aa20 üretim zinciri + EAX_mid kolu (kapalı formun '
  'son parçası)',
  'işçi gövdeler: kalan 46 ailenin uçtan-uca kapanışı + model v3',
  'kampanya SING shard-0 kalan ~1090 birim (beklenti ~3 hit)',
  'orijinal dosya indirme (17. tur, 429 sürüyor)',
 ],
 'crack': 'YOK',
}
json.dump(ANALIZ, open(f'{W}/v431_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
shutil.copy(f'{W}/v431_tamamlanma_analizi.json',
            '/home/z/my-project/download/v431_tamamlanma_analizi.json')
print('→ v431_tamamlanma_analizi.json (work + download)')
print('MOB 95,0→96,0 · SING 83,5→85,0 · GENEL 90,4→%91,6')
