#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V437-7b: TAMAMLANMA + KRİTİK BULGULAR + RAPOR (tek betik)."""
import json
import time

D = '/home/z/my-project/download'
MOB_V436, SING_V436, GENEL_V436 = 100.0, 90.0, 96.0

MOB_V437 = 100.0     # zirve korundu (4 üç-eksen + 2. TABAN öncülü + w-kökü yapısı)
SING_V437 = 90.5     # w = ~(p|q) De Morgan birleşimi — işçi ailesiyle tam özdeşlik
GENEL_V437 = round(MOB_V437 * 0.6 + SING_V437 * 0.4, 1)

tam = {
    'tur': 'V437 tamamlanma analizi (Katman 2 — Y375 etiketi)',
    'katman_2': {
        'MOB': {'V436': MOB_V436, 'V437': MOB_V437,
                'kazanim': 'b151-b154 dört üç-eksen (yasa 154/154 · denklem '
                           '74/74 · zincir 42/42) + b155 zinciri · ON BİRİNCİ '
                           'tam-band çapa 7.750.000/7.750.000 (altıncı kez '
                           'önceki izin tamamı) · b151 komit ÖNCÜL birebir '
                           '(konum 108.811.974 + crc 0x1b7443bd — ÜST ÜSTE '
                           'ÜÇÜNCÜ tur) · b152 TABAN ÖNCÜL BİREBİR '
                           '(0x10bb228d — ikinci koşu-öncesi taban) · '
                           'A-çizelge 23/23 + ÖNCÜL 4/4 · RVA çevrimi 3/3 '
                           '(seri 14/14) · w kökünün üretimi çözüldü: '
                           'w = ~(p|q) — De Morgan birleşimi (ECX_kolu '
                           'işleyici sitesi 0x10b6bd91)'},
        'SING': {'V436': SING_V436, 'V437': SING_V437,
                 'kazanim': 'w-üretimi ~(p|q): işçi-kol ailesiyle (ECX_kolu = '
                            '~A&~B) TAM özdeş yapı — üretici ve işçi aynı '
                            'De Morgan cebirini paylaşıyor; kampanya sürüyor'},
        'GENEL': {'V436': GENEL_V436, 'V437': GENEL_V437,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 21. tur başlatıldı (429 beklentisi)',
        'p/q kökleri (w-üretim girdileri) — derin VM durumu; boru simülasyonu',
        'kampanya SING shard-0: 213/1303 · hit 0',
    ],
    'v438_onerisi': [
        'b155 komit testi (denklem 110.082.122)',
        'b156 TABAN ÖNCÜL testi (A_b156=0x92b85e76 ⊕ B_b156=0x92e22610 — '
        'v437u1 izinden üretildi → 0x105a7866)',
        'p/q köklerinin soy ağacı (w-üretim girdileri)',
        'ON İKİNCİ tam-band çapası (v438u1 ⊇ v437u1 tamamı — 8.860.000 satır)',
        'kampanya sürdürme · indirme 22. tur',
    ],
}
json.dump(tam, open(f'{D}/v437_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V436}→{MOB_V437} · SING {SING_V436}→{SING_V437} · "
      f"GENEL {GENEL_V436}→{GENEL_V437}")

bulgular = {
    'tur': 'V437',
    'b151_komit_uc_eksen': {
        'yuruyus_basi': 108657265, 'taban': '0x10718f48', 'boyut': 9669,
        'zincir': '40/40 (+0)', 'commit': 108811974, 'denklem': '71/71 (+0)',
        'commit_crc': '0x1b7443bd', 'yasa': '151/151',
        'oncul': 'komit konumu VE crc koşu-öncesi yazıldı — İKİSİ birebir '
                 '(ÜST ÜSTE ÜÇÜNCÜ tur: V435-b141, V436-b147, V437-b151)',
    },
    'b152_TABAN_onculu': {
        'ongoru': '0x10bb228d — A(çizelge)=0x2271c188 ⊕ B(v436u1 izinden)= '
                  '0x22cae305 — koşu-ÖNCESİ',
        'gercek': '0x10bb228d', 'sonuc': 'BİREBİR — İKİNCİ koşu-öncesi TABAN',
        'uc_eksen': 'TAM (yasa 152/152 · denklem 72/72 · zincir 41/41)',
        'yuruyus': 108851468,
    },
    'b153_b155': {
        'b153': {'yuruyus': 109149447, 'taban': '0x1056598c', 'boyut': 28329,
                 'commit': 109602716, 'uc_eksen': 'TAM (153/153 · 73/73 · 42/42)'},
        'b154': {'yuruyus': 109642210, 'taban': '0x10bb0f8a', 'boyut': 4779,
                 'commit': 109718679, 'uc_eksen': 'TAM (154/154 · 74/74 · 43/43)'},
        'b155': {'yuruyus': 109758173, 'taban': '0x1075309d', 'boyut': 20249,
                 'zincir': '44/44 (+0) — komit denklem 110.082.122 (V438)'},
        'ozet': 'tek koşuda 4 üç-eksen (b151-b154) + b155 zinciri — çatlak yok',
    },
    'on_birinci_capa': {
        'ham_iz_tamband': '7.750.000/7.750.000 satır birebir [101.0M, 108.75M) '
                          '— önceki izin (v436u1) TAMAMI; altıncı kez',
        'olay_capalari': '4/4 önek birebir · iz 8.860.000 satır · Δ≠1 = 0',
    },
    'w_koku_uretimi': {
        'kesif': 'w = ~(p | q) — yine De Morgan birleşimi!',
        'komutlar': 'mov ecx,[ebp] · mov eax,[ebp+4] · not ecx · not eax · '
                    'and ecx,eax (0x105a1088-92) · mov [ebp+4],ecx '
                    '(0x10b6bd91 — ECX_kolu İŞLEYİCİ SİTESİ)',
        'ornek_b147': 'p=0x490d0038 · q=0x0000c801 → w=0xb6f237c6 ✓',
        'anlam': 'üreticinin B-kökü (w) ile işçi-kol değeri (ECX_kolu = '
                 '~A&~B) AYNI VM işleyicisinde, AYNI formül ailesinde '
                 'üretiliyor — MOB üretici-anlayışı ile SING işçi-grameri '
                 'tek De Morgan/rotasyon cebirinde birleşiyor',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b155 = 23/23 (v437u1) — seri b117-b155 = 39/39',
        'oncul': 'b152-b155 = 4/4 ÖNCÜL (v437_pre_ongoru — koşu-öncesi)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b153-b155 = 3/3 yeni bant · toplam seri 14/14 — '
                     'TABAN = 0x10000000|(A⊕B) kesintisiz çalışıyor',
    },
    'b_formul_seri': {
        'ust_birlestirme': 'V435: 78/78+22/22 · V436: 8/8 · V437: 8/8 — '
                           'toplam 116/116',
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — r=7 sabit (V436)',
    },
    'v437_ongorusu_v438': {
        'b155_komit': 109758173 + 16 * 20249 + 5,
        'b156_yuruyus': 109758173 + 16 * 20249 + 5 + 39494,
        'b156_taban': '0x105a7866 — A_b156(çizelge 0x92b85e76) ⊕ B_b156 '
                      '(0x92e22610 — v437u1 izinden üretildi @109.757.065)',
        'butce': '~110,2M (Y385/Y395 — rekor gövde 59.653 hâlâ rekor)',
    },
}
with open(f'{D}/v437_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v437_tamamlanma_analizi.json + v437_kritik_bulgular.json')
