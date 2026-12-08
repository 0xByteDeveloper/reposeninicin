#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433 tamamlanma analizi JSON'u — teslimat."""
import json
import shutil

W = '/home/z/my-project/work/v393'

ANALIZ = {
 'tur': 'V433 tamamlanma analizi (Katman 2 — TAM-RE ağırlıklı, Y375 etiketi)',
 'katman_1_not': 'koruma/loader akış anlaşışırlığı: MOB ~%99,999+ · '
                 'SING ~%99,3+ (değişmedi)',
 'katman_2': {
  'MOB': {
   'V432': 97.0, 'V433': 98.0,
   'kazanim': 'b133 üç-eksen #7 + b134/b135 bonus + b136 zinciri (tek koşu: '
              'yasa 135/135 · denklem 55/55 · zincir 21/21) + YEDİNCİ tam-'
              'band çapa 2.700.000/2.700.000 (önceki izin tamamı — üst üste '
              'ikinci kez) + ÜRETİCİ ÜÇLÜ KOL YASASI (kapalı form: A&B · '
              '~A&~B · A⊕B · 18 bant) + A/B kaynak zinciri (boru parmak '
              'izi + zincirli-ikili-pay) — üreticinin kalan bilinmeyeni '
              'KAPANDI',
  },
  'SING': {
   'V432': 86.5, 'V433': 88.0,
   'kazanim': 'işçi MİNİMAL GRAMER: 46/46 kaçak imza ≤3 sabitle kapandı '
              '(veri-bağımlı sınıf BOŞ) · sabit sözlüğü 16 değer · BL-'
              'hipotezi yanlış-eşleşme tabanıyla reddedildi · V432 kalıntısı '
              '"~73 veri-bağımlı aday" çözüldü (çok-sabitli ailelermiş) — '
              'bayt grameri aile-düzeyinde TAM',
  },
  'GENEL': {
   'V432': 92.8, 'V433': 94.0,
   'formul': 'MOB×0.6 + SING×0.4',
  },
 },
 'kalan_basliklar': [
  'payload (post-OEP, host EXE) — ağırlık ~%20 (MOB) · ~%23 (SING); '
  'indirme 19. tur da 429 (üç şema)',
  'işçi sabitlerinin fetch-kökeni: dword akışından sabit üretimin kapalı '
  'formu (16-sabit sözlüğünün türetimi)',
  'üretici A/B novelty kökü: boru girdisi [EDI] kaynağı + OR-pay '
  'bileşenlerinin izi (0x1055ec91 girdileri)',
  'kampanya SING shard-0: 212/1303 (ağır birim — CPU paylaşımı), hit 0',
 ],
 'canli': {
  'kampanya': 'v418_2c tara 0 — arka planda; checkpoint 212 birim (sandbox '
              'geri-dönüşümünden sonra v414s3 bağımlılıkları v427u2 izinden '
              'deterministik geri-kuruldu — sha kayıtlı, iç assert 819/819 '
              'doğruladı)',
  'indirme': '19. tur sürüyor (deneme 1-2: üç şema da 429 — desen korunuyor)',
 },
 'v434_onerisi': [
  'b136 komit testi — bütçe 106,12M (Y385 üst-seviye, yeni rekor gövde '
  '45.024: b136 komiti ≤105.339.665 + zincir 39.494 + b137 komiti en kötü '
  '720.389) — tek koşuda 3-6 döngü',
  'işçi: 16-sabit sözlüğünün dword-akış türetimi (sabitlerin fetch kökeni)',
  'üretici: [EDI] boru girdisi + OR-pay kaynaklarının kök izi',
  'kampanya sürdürme · indirme 20. tur',
 ],
}
json.dump(ANALIZ, open(f'{W}/v433_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
shutil.copy2(f'{W}/v433_tamamlanma_analizi.json',
             '/home/z/my-project/download/v433_tamamlanma_analizi.json')
shutil.copy2(f'{W}/v433_kritik_bulgular.json',
             '/home/z/my-project/download/v433_kritik_bulgular.json')
print('→ v433_tamamlanma_analizi.json + v433_kritik_bulgular.json '
      '(work + download)')
