#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V438-7b: TAMAMLANMA + KRİTİK BULGULAR (tek betik)."""
import json
import time

D = '/home/z/my-project/download'
MOB_V437, SING_V437, GENEL_V437 = 100.0, 90.5, 96.2

MOB_V438 = 100.0     # zirve korundu (4 üç-eksen + 3. TABAN öncülü + p/q soy ağacı)
SING_V438 = 91.0     # P⊥Q ayrışma yasası + ~w=P+Q aritmetik bölüşüm + iki
                     # dedicated röle sitesi — üretici-işçi cebiri derinleşti
GENEL_V438 = round(MOB_V438 * 0.6 + SING_V438 * 0.4, 1)

tam = {
    'tur': 'V438 tamamlanma analizi (Katman 2 — Y375 etiketi)',
    'katman_2': {
        'MOB': {'V437': MOB_V437, 'V438': MOB_V438,
                'kazanim': 'b155-b158 DÖRT üç-eksen (yasa 158/158 · denklem '
                           '78/78 · zincir 48/48) + b159 zinciri (yeni rekor '
                           'gövde 75.852) · ON İKİNCİ tam-band çapa '
                           '8.860.000/8.860.000 (yedinci kez önceki izin '
                           'tamamı) · b155 komit ÖNCÜL birebir (konum '
                           '110.082.162 + crc 0xb6985e30 — ÜST ÜSTE DÖRDÜNCÜ '
                           'tur) · b156 TABAN ÖNCÜL BİREBİR (0x105a7866 — '
                           'üçüncü koşu-öncesi taban) · A-çizelge 27/27 + '
                           'ÖNCÜL 4/4 · RVA çevrimi 4/4 (seri 18/18)'},
        'SING': {'V437': SING_V437, 'V438': SING_V438,
                 'kazanim': 'p/q soy ağacı çözüldü: P⊥Q (bit-ayrık, 5/5) · '
                            '~w = P + Q (ARİTMETİK bölüşüm — De Morgan '
                            'üretimi toplama formunda) · w-sahneleme = '
                            'yürüyüş−4.590 (sabit) · P yalnız 0x1057cd42, Q '
                            'yalnız 0x10b44d93 rölesinden (dedicated) · '
                            'Q_b157 = gövde_b157 · P_b158 = Y_b158 (Q=0 '
                            'dejenere durumunda w = ~Y)'},
        'GENEL': {'V437': GENEL_V437, 'V438': GENEL_V438,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 22. tur sürüyor (429 deseni)',
        'P/Q köklerinin TAM kapalı formu (b155-b159 serisi: P bazen Y, Q '
        'bazen gövde — b160-b163 örnekleriyle sınırlandırılacak)',
        'kampanya SING shard-0 sürüyor',
    ],
    'v439_onerisi': [
        'b159 komit testi (denklem 112.110.862 — rekor gövde 75.852)',
        'b160 TABAN ÖNCÜL testi (A_b160=0x3d2ce396 ⊕ B_b160=0x3d47ea2b — '
        'v438u1 izinden üretildi @110.896.118 → 0x106b09bd)',
        'p/q soy ağacı devamı: b160-b163 P/Q çiftleri + P=Y/Q=gövde '
        'koşullarının sınıflandırması',
        'ON ÜÇÜNCÜ tam-band çapası (v439u1 ⊇ v438u1 tamamı — 10.130.000 satır)',
        'kampanya sürdürme · indirme 23. tur',
    ],
}
json.dump(tam, open(f'{D}/v438_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V437}→{MOB_V438} · SING {SING_V437}→{SING_V438} · "
      f"GENEL {GENEL_V437}→{GENEL_V438}")

bulgular = {
    'tur': 'V438',
    'b155_komit_uc_eksen': {
        'yuruyus_basi': 109758173, 'taban': '0x1075309d', 'boyut': 20249,
        'zincir': '44/44 (+0)', 'commit': 110082162, 'denklem': '75/75 (+0)',
        'commit_crc': '0xb6985e30', 'yasa': '158/158',
        'oncul': 'komit konumu VE crc koşu-öncesi yazıldı — İKİSİ birebir '
                 '(ÜST ÜSTE DÖRDÜNCÜ tur: V435-b141, V436-b147, V437-b151, '
                 'V438-b155)',
    },
    'b156_TABAN_onculu': {
        'ongoru': '0x105a7866 — A(çizelge)=0x92b85e76 ⊕ B(v437u1 izinden)='
                  '0x92e22610 @109.757.066 — koşu-ÖNCESİ (v438_pre_ongoru)',
        'gercek': '0x105a7866', 'sonuc': 'BİREBİR — ÜÇÜNCÜ koşu-öncesi TABAN '
                                         '(b148, b152, b156)',
        'uc_eksen': 'TAM (yasa 156/158 · denklem 76/78 · zincir 46/48 içinde)',
        'yuruyus': 110121656, 'govde': 126,
    },
    'b157_b159': {
        'b157': {'yuruyus': 110163171, 'taban': '0x105cd0a8', 'boyut': 40937,
                 'commit': 110818168, 'uc_eksen': 'TAM'},
        'b158': {'yuruyus': 110857662, 'taban': '0x10c0031c', 'boyut': 4,
                 'commit': 110857731, 'uc_eksen': 'TAM'},
        'b159': {'yuruyus': 110897225, 'taban': '0x106e453e', 'boyut': 75852,
                 'zincir': '48/48 (+0) — YENİ REKOR GÖVDE (59.653→75.852) · '
                 'komit denklem 112.110.862 (V439)'},
        'ozet': 'tek koşuda 4 üç-eksen (b155-b158) + b159 zinciri — çatlak yok',
    },
    'on_ikinci_capa': {
        'ham_iz_tamband': '8.860.000/8.860.000 satır birebir [101.0M, '
                          '109.86M) — önceki izin (v437u1) TAMAMI; yedinci '
                          'kez üst üste tam-iz',
        'olay_capalari': '5/5 (yazma/okuma/rdtsc/keylog/ham-iz) · iz '
                         '10.130.000 satır · Δ≠1 = 0',
    },
    'pq_soy_agaci': {
        'uretim_zinciri': 'mov ecx,[ebp] (P) · mov eax,[ebp+4] (Q) · not ecx '
                          '· not eax · and ecx,eax → w = ~(P|Q) · sahneleme '
                          'mov [ebp+4],ecx @0x10b6bd91',
        'yasa_1_ayrisma': 'P ⊥ Q (bit-ayrık) — 5/5 (b155-b159)',
        'yasa_2_aritmetik': '~w = P + Q (arıtmetik toplam — P⊥Q sayesinde '
                            'P+Q = P|Q) — 5/5',
        'yasa_3_zaman': 'w_k sahnelenmesi = yürüyüş_k − 4.590 (SABİT) — 4/4',
        'yasa_4_dedicated_relay': 'P yalnızca 0x1057cd42, Q yalnızca '
                                  '0x10b44d93 rölesi tarafından yuvaya yazılır '
                                  '— 4/4',
        'ipuclari': 'Q_b157 = gövde_b157 (40.937) · P_b158 = Y_b158 (Q=0 '
                    'dejenere: w = ~Y → B_b159 = ~ROL(w,7)) · Q değerleri '
                    'küçük (0-40937), P değerleri tam-32-bit',
        'kaynak_pencereler': 'P/Q üretimi 0x10be9651-69 bölgesinde: ecx '
                             'kaynak değeri w⊕Q (= ~P|Q) taşır, sonra P, '
                             'sonra Q — iki-geçişli hesap',
        'anlam': 'w üretimi artık YALNIZ (P,Q) çiftine indirgendi — De Morgan '
                 'üretimi aynı zamanda bir ARİTMETİK BÖLÜŞÜM; P ve Q '
                 'köklerinin statik kaynakları (çizelge Y / gövde) b160-b163 '
                 'örnekleriyle sınıflandırılacak',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b159 = 27/27 (v438u1) — seri b117-b159 = 43/43',
        'oncul': 'b156-b159 = 4/4 ÖNCÜL (v438_pre_ongoru — koşu-öncesi)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b156-b159 = 4/4 yeni bant · toplam seri 18/18 — '
                     'TABAN = 0x10000000|(A⊕B) kesintisiz',
    },
    'b_formul_seri': {
        'ust_birlestirme': 'V435: 100/100 · V436: 8/8 · V437: 8/8 · V438: '
                           '8/8 — toplam 124/124',
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — r=7 sabit; V438 '
                   'PRE dosyasında w_b155 = 0x4048f4f0 hem izden (shld '
                   '@109.754.641) hem Y407 yörünge çözümünden BAĞIMSIZ aynı '
                   'değer — çifte-yol doğrulaması',
    },
    'v438_ongorusu_v439': {
        'b159_komit_denklem': 110897225 + 16 * 75852 + 5,
        'b160_yuruyus': 110897225 + 16 * 75852 + 5 + 39494,
        'b160_taban': '0x106b09bd — A_b160(çizelge 0x3d2ce396) ⊕ B_b160 '
                      '(0x3d47ea2b — v438u1 izinden üretildi @110.896.118)',
        'butce': '113.413.993 (Y385/Y395 — rekor gövde 75.852 ile yeniden '
                 'kalibre)',
    },
}
with open(f'{D}/v438_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v438_tamamlanma_analizi.json + v438_kritik_bulgular.json')
