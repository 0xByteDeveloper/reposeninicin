#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-7b: TAMAMLANMA ANALİZİ + KRİTİK BULGULAR (tek betik).
Kazanımlar (V436):
  MOB: b147-b150 DÖRT üç-eksen (yasa 150/150 · denklem 70/70 · zincir 38/38)
       + b151 yürüyüş/zincir · ONUNCU tam-band çapa 5.930.000/5.930.000
       (beşinci kez önceki izin tamamı) · b148 TABAN ÖNCÜL BİREBİR (ilk
       koşu-öncesi taban öngörüsü) · b147 ÖNCÜL birebir (konum+crc) ·
       A-çizelge 19/19 + ÖNCÜL 4/4 · Y-KÖPRÜSÜ: B_{k+1} = Y_k ⊕ (w_k ⊕
       ROL(w_k,7)) — r=7 SABİT, 12/12 kapanış, u=ROL(w,r) 77/77
  SING: üretici-anlayışının B-mekanizması tamamen yapılandırıldı (shld
       kökü + çizelge Y bağı) — işçi modeline köprü
"""
import json
import time

D = '/home/z/my-project/download'
MOB_V435, SING_V435, GENEL_V435 = 99.5, 89.5, 95.5

MOB_V436 = MOB_V435 + 0.5      # 4 üç-eksen + TABAN öncülü + Y-köprüsü
SING_V436 = SING_V435 + 0.5    # B-mekanizma yapısı (SING köprüsü)
GENEL_V436 = round(MOB_V436 * 0.6 + SING_V436 * 0.4, 1)

tam = {
    'tur': 'V436 tamamlanma analizi (Katman 2 — Y375 etiketi)',
    'katman_1_not': 'koruma/loader akış anlaşışırlığı değişmedi',
    'katman_2': {
        'MOB': {'V435': MOB_V435, 'V436': MOB_V436,
                'kazanim': 'b147-b150 dört üç-eksen (yasa 150/150 · denklem '
                           '70/70 · zincir 38/38) + b151 zinciri · ONUNCU '
                           'tam-band çapa 5.930.000/5.930.000 (beşinci kez '
                           'önceki izin tamamı) · b148 TABAN ÖNCÜL BİREBİR '
                           '(0x106d325c — ilk koşu-öncesi taban öngörüsü) · '
                           'b147 ÖNCÜL birebir (konum 107.703.498 + crc '
                           '0x10c057bb) · A-çizelge 19/19 + ÖNCÜL 4/4 · '
                           'Y-KÖPRÜSÜ: B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — '
                           'r=7 sabit, 12/12 kapanış, shld 77/77'},
        'SING': {'V435': SING_V435, 'V436': SING_V436,
                 'kazanim': 'B-üretim mekanizması tamamen yapılandırıldı: '
                            'üç-seviye birleştirme → XNOR → ROL(w,7) shld '
                            'kökü + çizelge Y bağı — üretici-anlayışı SING '
                            'işçi-boru modeline tam köprü; kampanya sürüyor'},
        'GENEL': {'V435': GENEL_V435, 'V436': GENEL_V436,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 21. tur; 429 deseni sürüyor',
        'w_k kökünün üretimi — boru programı simülasyonu (tek kalan 32-bit bilinmeyen)',
        'kampanya SING shard-0: 213/1303 · hit 0',
    ],
    'canli': {
        'kampanya': 'v418_2c tara 0 sürüyor',
        'indirme': '21. tur V437 kapanışında başlatılacak',
    },
    'v437_onerisi': [
        'b151 komit testi (denklem 108.811.944)',
        'b152 TABAN ÖNCÜL testi (A⊕B — B v436u1 izinden biliniyor)',
        'w_k kökü üretimi — boru programı çözümlemesi (fetch→xor EBX→+imm zinciri)',
        'ON BİRİNCİ tam-band çapası',
        'kampanya sürdürme · indirme 21. tur',
    ],
}
json.dump(tam, open(f'{D}/v436_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V435}→{MOB_V436} · SING {SING_V435}→{SING_V436} · "
      f"GENEL {GENEL_V435}→{GENEL_V436}")

bulgular = {
    'tur': 'V436',
    'b147_komit_uc_eksen': {
        'yuruyus_basi': 106749045, 'taban': '0x1070a63f', 'boyut': 59653,
        'zincir': '35/35 (+0)',
        'commit': 107703498, 'denklem': '67/67 (+0)',
        'commit_crc': '0x10c057bb', 'yasa': '147/147',
        'oncul': 'komit konumu VE crc degeri kosu-oncesi yazildi — IKISI '
                 'birebir (ust uste ikinci tur)',
        'govde_hizi': '16.0 talimat/bayt (rekor gövde 59.653)',
    },
    'b148_TABAN_onculu': {
        'ongoru': '0x106d325c — A(çizelge)=0x69b686bc ⊕ B(v435u1 izinden '
                  'üretildi)=0x69dbb4e0 — koşu-ÖNCESİ hesaplandı',
        'gercek': '0x106d325c',
        'sonuc': 'BİREBİR — İLK koşu-öncesi TABAN öngörüsü doğrulandı',
        'yuruyus_ongoru': 107742992, 'yuruyus_gercek': 107742992,
        'uc_eksen': 'TAM (yasa 148/148 · denklem 68/68 · zincir 36/36)',
    },
    'b149_b151': {
        'b149': {'yuruyus': 107895259, 'taban': '0x10556f88', 'boyut': 8538,
                 'commit': 108031872, 'uc_eksen': 'TAM (149/149 · 69/69 · 37/37)'},
        'b150': {'yuruyus': 108071366, 'taban': '0x105ddee1', 'boyut': 34150,
                 'commit': 108617771, 'uc_eksen': 'TAM (150/150 · 70/70 · 38/38)'},
        'b151': {'yuruyus': 108657265, 'taban': '0x10718f48', 'boyut': 9669,
                 'zincir': '39/39 (+0) — komit bütçe dışı (V437)'},
    },
    'onuncu_capa': {
        'ham_iz_tamband': '5.930.000/5.930.000 satır birebir [101.0M, 106.93M) '
                          '— önceki izin (v435u1) TAMAMI; beşinci kez',
        'olay_capalari': '4/4 önek birebir · iz 7.750.000 satır · Δ≠1 = 0',
    },
    'y_koprusu': {
        'kesif': 'çizelge Y hanesi B-üretimine BAĞLI: Y_k = w_k ⊕ s_k',
        'formul': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k, 7))',
        'r_sabit': '7 — tüm bantlarda sabit (shld cl=0x07; PRE-state okuma '
                   'düzeltmesi: 0x76 eski değerdi)',
        'dogrulama': 'B-zinciri kapanışı 12/12 (b120-b121, b141-b150) · '
                     'u = ROL(w,r) 77/77 shld olayı · D_k rotasyon-farkı '
                     'çözülebilirliği: tüm D_k popcount-çift (tek-yörünge '
                     'ailesi)',
        'anlam': "B'nin bilinmezliği tek 32-bit w köküne indi; çizelge Y "
                 'hanesi statik katkı sağlıyor — TABAN_{k+1} = '
                 '0x10000000 | (A_{k+1} ⊕ Y_k ⊕ (w_k ⊕ ROL(w_k,7)))',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b151 = 19/19 (v436u1) — seri b117-b151 = 34/34',
        'oncul': 'b148-b151 = 4/4 ÖNCÜL (v436_pre_ongoru — koşu-öncesi)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b149-b151 = 3/3 yeni bant + tüm seri 11/11 — '
                     'TABAN = 0x10000000|(A⊕B) mekanik olarak çalışıyor',
    },
    'w_koku': {
        'durum': 'tek kalan bilinmeyen — çizelge dwordlarının tek-dönüşümü '
                 'değil (tarama negatif); VM veri-akışı (boru) ürünü',
        'kanitli_w_dizisi': 'b141: 0x09768d7a · b142: 0x33e4faf0 · b143: '
                            '0xc663ecda · b144: 0xb4e8f8ec · b145: 0xdde4a0f3 · '
                            'b146: 0x32d48777 · b147: 0xb6f237c6 · b148: '
                            '0xdba12ffe · b149: 0x220785ca · b150: 0xc8a525a5',
        'v437_hedef': 'w üretiminin boru çözümlemesi (fetch→xor EBX→+imm→...)',
    },
    'v436_ongorusu_v437': {
        'b151_komit': 108657265 + 16 * 9669 + 5,
        'b152_yuruyus': 108657265 + 16 * 9669 + 5 + 39494,
        'b152_taban': 'A_b152(çizelge 0x2271c188) ⊕ B_b152(0x22cae305 — '
                      'v436u1 izinden üretildi) → koşu-öncesi hesaplanacak',
        'butce': '109,86M (Y385/Y395 — rekor gövde 59.653)',
    },
}
with open(f'{D}/v436_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v436_tamamlanma_analizi.json + v436_kritik_bulgular.json')
