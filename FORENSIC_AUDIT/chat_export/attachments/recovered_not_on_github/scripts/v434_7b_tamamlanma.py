#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V434 tamamlanma analizi JSON'u — teslimat."""
import json
import shutil

W = '/home/z/my-project/work/v393'

ANALIZ = {
 'tur': 'V434 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşışırlığı: MOB ~%99,999+ · '
                 'SING ~%99,3+ (değişmedi)',
 'katman_2': {
  'MOB': {
   'V433': 98.0, 'V434': 98.5,
   'kazanim': 'b136-b140 beş üç-eksen (yasa 140/140 · denklem 60/60 · '
              'zincir 27/27) + b141 zinciri · SEKİZİNCİ tam-band çapa '
              '4.150.000/4.150.000 (üçüncü kez önceki izin tamamı) + '
              'A-ÇİZELGESİ (blok zinciri .retard1 bölümünde gömülü; b120-'
              'b141 22/22, b137-b141 ÖNCÜL) + b138 yasa alan sınırının '
              'çözümü (öz-checksum kök/statik iki düzey)',
  },
  'SING': {
   'V433': 88.0, 'V434': 88.5,
   'kazanim': 'işçi sabitlerinin kökeni çözüldü: bellek-yüklemeleri (lodsb '
              '[ESI]) — yığın çizik bölgesi 0x2f6e8a-98, imza-başına %100 '
              'kararlı; kod-imm (4/95) ve BL-türevi (gürültü altı) çürütüldü '
              '— işçi gramerinin üretim tarafı kapandı',
  },
  'GENEL': {
   'V433': 94.0, 'V434': 94.5,
   'formul': 'MOB×0.6 + SING×0.4',
  },
 },
 'kalan_basliklar': [
  'payload (post-OEP, host EXE) — ağırlık ~%20 (MOB) · ~%23 (SING); '
  'indirme 19. tur 429 sürüyor',
  'B-payı kapalı formu: çizelge X/Y dwordları → OR-bileşenleri (boru '
  'dönüşümlerinin kesin formülü)',
  'çizelge b1-b22 öncesi mekanizma (geriye 97 girdi sınırının kökü)',
  'kampanya SING shard-0: 213/1303 · hit 0 (ağır birimler — CPU paylaşımı)',
 ],
 'canli': {
  'kampanya': 'v418_2c tara 0 — arka planda; checkpoint 213 birim',
  'indirme': '19. tur: deneme 1-6 üç şema da 429',
 },
 'v435_onerisi': [
  'b141 komit testi — bütçe 106,93M (Y385 üst-seviye: b141 komiti '
  '106.154.648 + zincir 39.494 + b142 komiti en kötü 720.389)',
  'b142 A-çizelge ÖNCÜL testi (0x691453f8 @ 0x10748597)',
  'B-payı kapalı formu (X/Y → OR-bileşenleri)',
  'çizelge b1-b22 öncesi mekanizma',
  'kampanya sürdürme · indirme 20. tur',
 ],
}
json.dump(ANALIZ, open(f'{W}/v434_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
shutil.copy2(f'{W}/v434_tamamlanma_analizi.json',
             '/home/z/my-project/download/v434_tamamlanma_analizi.json')
shutil.copy2(f'{W}/v434_kritik_bulgular.json',
             '/home/z/my-project/download/v434_kritik_bulgular.json')
print('→ v434_tamamlanma_analizi.json + v434_kritik_bulgular.json (work + download)')
