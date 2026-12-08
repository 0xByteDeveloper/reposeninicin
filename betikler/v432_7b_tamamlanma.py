#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432 tamamlanma analizi JSON'u — teslimat."""
import json
import shutil

W = '/home/z/my-project/work/v393'

ANALIZ = {
 'tur': 'V432 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşışırlığı: MOB ~%99,999+ · '
                 'SING ~%99,3+ (değişmedi)',
 'katman_2': {
  'MOB': {
   'V431': 96.0, 'V432': 97.0,
   'kazanim': 'b123 üç-eksen + b124-b132 BONUS (tek koşuda 10 üç-eksen: '
              'yasa 132/132 · denklem 52/52 · zincir 17/17) + ALTINCI çapa '
              '1.260.000/1.260.000 tam-band (tarihin en genişi) + üretici '
              'YAŞAMDÖNGÜSÜ yasası (5-imza, 14/14) + kol-AND yasası '
              '(üretici özyinelemesi, 14/14) + M=0x0605aa20 çözümü',
  },
  'SING': {
   'V431': 85.0, 'V432': 86.5,
   'kazanim': 'model v3: 120 ailenin çok-sınıflı bayt grameri (0x48 %84 + '
              'dec/dec2/not) · 46 kaçak ailenin teşhisi + varyant avı '
              '(263+87+28+16 / 467 aday) · BL-rulonun TEK istisnası '
              'karakterize edildi (+1 artış @141.193.016)',
  },
  'GENEL': {
   'V431': 91.6, 'V432': 92.8,
   'formul': 'MOB×0.6 + SING×0.4',
  },
 },
 'kalan_basliklar': [
  'payload (post-OEP, host EXE) — ağırlık ~%20 (MOB) · ~%23 (SING); '
  'indirme 18. tur da 429 (üç şema: birincil/yedek/http)',
  'üretici: EAX_kolu üretim zinciri (0x10bbb5fa yazma kaynağı) + '
  'kol-değerlerin fetch akışından kapalı formu',
  'işçi gövdeler: 46 ailenin varyant grameriyle uçtan-uca kapanışı '
  '(dec/dec2/not sınıfları) + kalan ~73 aday',
  'kampanya SING shard-0: 211/1303 (ağır birim — CPU paylaşımı), hit 0',
 ],
 'canli': {
  'kampanya': 'v418_2c tara 0 — arka planda; checkpoint 211 birim',
  'indirme': "18. tur sürüyor (deneme 1-4: 429; ia801605 + yedek düğümler "
             "+ http şeması). GitHub token ile derin tarama yapıldı: "
             "Metin2_Brasil_v23 aynası YOK (kod+repo+release araması; "
             "Metin2BE-Client 42.080 düğüm → 1 exe). GF CDN "
             "(dlcl-cache3/4) DNS çözülür, bağlantı askıda; "
             "download.gameforge.com ayakta, 2023 desenleri 404; "
             "archive.org ana + web.archive.org bu IP üzerinde 000",
 },
 'v433_onerisi': [
  'b133+ testi — bütçe ≥104.2M (zincir öngörüsü @#103.712.491 + gövde '
  'payı; Y385 üst-seviyesi: tek koşuda 5-10 döngü daha)',
  'üretici: EAX_kolu zinciri (0x10bbb5fa) + kol-feed kapalı formu',
  'işçi: 46 ailenin varyant grameriyle kapanışı + ~73 kalan aday',
  'kampanya sürdürme · indirme 19. tur',
 ],
}
json.dump(ANALIZ, open(f'{W}/v432_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
shutil.copy2(f'{W}/v432_tamamlanma_analizi.json',
             '/home/z/my-project/download/v432_tamamlanma_analizi.json')
print('→ v432_tamamlanma_analizi.json (work + download)')
