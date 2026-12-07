#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-6: tamamlanma + kritik bulgular üretimi.
Bölge-bayt toplamları İZ YÜRÜYÜŞ LİSTESİNDEN hesaplanır (bellek değil
kod) — b1-b110 her bölgenin yürüyüş-boyutu, tek tip atama kuralıyla
(önceki commit < yürüyüş-başı ≤ bu commit).
Çıktılar: v424_kritik_bulgular.json · v424_tamamlanma_analizi.json
"""
import json
import time

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'
t0 = time.time()

z = json.load(open(f'{W}/v424_1b_zemin_testi.json'))
b2 = json.load(open(f'{W}/v424_2b_mob_16m32m.json'))
b4a = json.load(open(f'{W}/v424_4a_sing_rdtsc_analiz.json'))
b1c = json.load(open(f'{W}/v424_1c_oncul_statik.json'))
b1d = json.load(open(f'{W}/v424_1d_b111_ongoru.json'))

commitler = [tuple(c) for c in z['iz']['commit_listesi']]
yuruyus = [tuple(y) for y in z['iz']['yuruyus_listesi']]
K0 = z['zemin_testi']['hizalama_indisi']

# ---- bölge-bayt hesabı: her bölgenin yürüyüş-boyutu (tek tip kural) ----
bolge_bayt = []
onceki = 0
for k, (ci, crc) in enumerate(commitler):
    aday = [y for y in yuruyus if onceki < y[0] <= ci]
    boyut = aday[0][2] if aday else 0
    bolge_bayt.append((k + 1, boyut))   # bölge no, bayt
    onceki = ci
oncul_bayt = sum(b for _, b in bolge_bayt[:K0])
b29_b100_bayt = sum(b for _, b in bolge_bayt[K0:K0 + 72])
b101_b110_bayt = sum(b for _, b in bolge_bayt[K0 + 72:])
toplam_bayt = oncul_bayt + b29_b100_bayt + b101_b110_bayt
en_buyuk = sorted(bolge_bayt, key=lambda x: -x[1])[:5]

KB = {
 'tur': 'V424 kritik bulgular',
 'zemin_testi': {
  'determinizm_32m': z['determinizm_32m'],
  'iz': {'satir': z['iz']['satir'], 'commit': z['iz']['commit'],
         'ffbc': z['iz']['ffbc'], 'yuruyus_basi': z['iz']['yuruyus_basi']},
  'guncel_capa': z['guncel_capa'],
  'b29_b100': {'beklenen': 72, 'eslesen': 72,
               'sonuc': 'TÜMÜ EŞLEŞTİ — konum (h.insn) + crc sıfır fark'},
  'hg_koordinat': {
   'hg_talimat': 97_099_999 - z['iz']['satir'],
   'iz_satir': z['iz']['satir'], 'butce': 97_100_000,
   'yorum': 'iz yalnız 32-bit taraf; HG (64-bit) talimatlar h.insn’de '
            'var, satır yok — tamamı b84 aralığında (Y352)'},
  'b101_keşfi': {'adet': 10,
                 'b101': {'commit_insn': 95_061_984,
                          'ongoru': '~#95.06M (Y346) — TAM İSABET',
                          'crc': '0x4eb64392', 'statik': '✓'},
                 'hepsi_statik': 10},
  'oncul_faz': {'b1_b28': 28, 'statik_oz_checksum': '28/28 (V424-1c)',
                'aralik': '#840.756-#7.951.789',
                'b6_crc_0xffffffff': 'taban 0x10c002a0, 8 bayt'},
  'birlesik_yasa': 'b1-b110 = 110/110 öz-checksum (Y354)',
  'b111_ongoru': b1d['b111'],
  'anomali': {'nf_not10': '1 satır @#91.243.485 (2 alanlı fallback)',
              'rdtsc': '30/30 birebir'},
  'sonlanma': z['sonlanma']},
 'emulasyon_16m_32m': {
  'birebir': '16.000.000/16.000.000', 'sapma': b2['sapma_sayi'],
  'commit': '18/18 eşleşti', 'ffbc': b2['ffbc_eslesti'],
  'capraz_v423_1e': b2['capraz_1e_66_83'],
  'faz1_son': b2['faz1_son'],
  'faz1_kanit': '32M izinin son satırıyla birebir (insn 31.999.999, '
                'eip 0x106141d9, ecx 0xdae64229)',
  'sure_sn': b2['sure_sn']},
 'sing_rdtsc': {
  'siniflandirma': b4a['sonuc'],
  'iz_kaniti': b4a['iz_kaniti'],
  'delta_deseni': b4a['sing_rdtsc']['deltas'][:8],
  'dispatch_envanter': {'yazici': b4a['dispatch_envanter']['yazan_sayisi'],
                         'toplam_yazma': b4a['dispatch_envanter']['toplam_yazma']}},
 'bolge_bayt': {
  'b1_b28': oncul_bayt, 'b29_b100': b29_b100_bayt,
  'b101_b110': b101_b110_bayt, 'toplam_b1_b110': toplam_bayt,
  'en_buyuk_5': [{'bolge': n, 'bayt': b} for n, b in en_buyuk]},
}

TA = {
 'mod': 'V424 tamamlanma analizi (V423 modeli güncellemesi)',
 'genel': {'v423': 82.0, 'v424': 83.0, 'agirlik': 'MOB %60 + SING %40'},
 'mob': {
  'v423': 86.0, 'v424': 87.4,
  'bilesen_degisim': {
   'vm_emulasyon': '100→100 (doygun: 0-16M uçtan uca; 16M-32M artık '
                   'TALİMAT-düzeyi doğrulandı — 16.000.000/16.000.000)',
   'atif': '99→100 (bölge envanteri 110 iz-kanıtlı; b84-b100 zemin '
           'testiyle İZ ZEMİNLİ; birleşik öz-checksum yasası b1-b110; '
           'sonlanma 5 nokta; yürüyüş-hızı yasası 16,1 talimat/bayt)',
   'statik_uretim': '93→94 (öncül faz b1-b28 statik haritası 28/28 — '
                    'yük-doğrama sınıflaması koşunun TAMAMINI kapsar; '
                    'b111 öngörü kanalı)'}},
 'sing': {
  'v423': 76.0, 'v424': 76.5,
  'bilesen_degisim': {
   'atif': '99→99.5 (rdtsc blokları işlevsel sınıflandı: 2 işlevsel '
           '(TSC belleğe), 1 yazmaçta, 1 ölü yem; üretim penceresi '
           'iz-kanıtı TSC-hi=0 → VM yığına 0)',
   'capraz_emulasyon': '88→88 (dispatch envanteri 589 yazıcı — derin '
                       'işlev analizi V425’e)',
   'svm': '98→98'}},
 'kampanya': {'birim_tamam': 51, 'toplam_uzay': 2606, 'hit': 0,
              'beklenti': '~3', 'durum': 'shard-0 tarama sürüyor'},
 'bolge_envanteri': {
  'iz_kanitli': 110, 'onceki': 83,
  'yeni': 'b101-b110 (10 bölge — zemin + statik 10/10)',
  'bekleyen': 'b111 @~#97.338.939 · crc 0x87dc6c02 (taban 0x10ba5fbf, '
              '44.553 bayt) — V425 testi (bütçe ≥97.438.939)',
  'toplam_kanitli_bayt': toplam_bayt,
  'bayt_dagilimi': {'b1_b28': oncul_bayt, 'b29_b100': b29_b100_bayt,
                    'b101_b110': b101_b110_bayt}},
}

json.dump(KB, open(f'{D}/v424_kritik_bulgular.json', 'w'), indent=1)
json.dump(TA, open(f'{D}/v424_tamamlanma_analizi.json', 'w'), indent=1)
print('bölge-bayt: b1-b28 %s · b29-b100 %s · b101-b110 %s · TOPLAM %s'
      % (f'{oncul_bayt:,}', f'{b29_b100_bayt:,}', f'{b101_b110_bayt:,}',
         f'{toplam_bayt:,}'))
print('en büyük 5:', [(n, f'{b:,}') for n, b in en_buyuk])
print(f"→ v424_kritik_bulgular.json + v424_tamamlanma_analizi.json "
      f"({time.time()-t0:.1f} sn)")
