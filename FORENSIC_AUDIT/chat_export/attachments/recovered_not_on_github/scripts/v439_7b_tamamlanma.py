#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V439-7b: TAMAMLANMA + KRİTİK BULGULAR (tek betik)."""
import json

D = '/home/z/my-project/download'
MOB_V438, SING_V438, GENEL_V438 = 100.0, 91.0, 96.4

MOB_V439 = 100.0     # zirve korundu (3 üç-eksen + 4. TABAN öncülü + 8/8 seri)
SING_V439 = 91.5     # p/q yasaları 8/8 seri + evrensel sahneleme ofseti
GENEL_V439 = round(MOB_V439 * 0.6 + SING_V439 * 0.4, 1)

tam = {
    'tur': 'V439 tamamlanma analizi (Katman 2 — Y375 etiketi)',
    'katman_2': {
        'MOB': {'V438': MOB_V438, 'V439': MOB_V439,
                'kazanim': 'b159-b161 ÜÇ üç-eksen (yasa 161/161 · denklem '
                           '81/81 · zincir 52/52) + b162 zinciri (gövde '
                           '86.512 = İKİNCİ kez yeni rekor bu seansta) · ON '
                           'ÜÇÜNCÜ tam-band çapa 10.130.000/10.130.000 '
                           '(sekizinci kez) · b159 komit ÖNCÜL birebir (konum '
                           '112.110.862 + crc 0x06b4bc93 — ÜST ÜSTE BEŞİNCİ '
                           'tur) · b160 TABAN ÖNCÜL BİREBİR (0x106b09bd — '
                           'DÖRDÜNCÜ koşu-öncesi taban) · A-çizelge 30/30 + '
                           'ÖNCÜL 3/3 · RVA çevrimi 3/3 (seri 21/21)'},
        'SING': {'V438': SING_V438, 'V439': SING_V439,
                 'kazanim': 'p/q yasaları SERİLENDİ: P⊥Q ∧ ~w=P+Q 8/8 '
                            '(b155-b161) · w-sahneleme = yürüyüş−4.590 7/7 · '
                            'Q kökeni gövde ile birebir yalnız b157 (1/7) — '
                            'karmaşık köken ipucu · P=Y yalnız Q=0 dejenere '
                            'durumunda (b158)'},
        'GENEL': {'V438': GENEL_V438, 'V439': GENEL_V439,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 23. tur kuyrukta (22. tur '
        'sürüyor)',
        'Q kökeninin tam formülü (gövde ile 1/7 birebir — blok gövdesinin '
        'iç yapısına inilmesi gerekiyor)',
        'kampanya SING shard-0 sürüyor',
    ],
    'v440_onerisi': [
        'b162 komit testi (denklem 114.292.335 — rekor gövde 86.512)',
        'b163 TABAN ÖNCÜL testi (A_b163=0x11918758 ⊕ B_b163=0x112c74f8 — '
        'v439u1 izinden üretildi @112.907.031 → 0x10bdf3a0)',
        'p/q soy ağacı: Q kökeni için blok gövdesi iç-yapı analizi (opcode '
        'sayımı hipotezi) + b163-b165 örnekleri',
        'ON DÖRDÜNCÜ tam-band çapası (v440u1 ⊇ v439u1 tamamı — 12.420.000 '
        'satır)',
        'kampanya sürdürme · indirme 24. tur',
    ],
}
json.dump(tam, open(f'{D}/v439_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V438}→{MOB_V439} · SING {SING_V438}→{SING_V439} · "
      f"GENEL {GENEL_V438}→{GENEL_V439}")

bulgular = {
    'tur': 'V439',
    'b159_komit_uc_eksen': {
        'yuruyus_basi': 110897225, 'taban': '0x106e453e', 'boyut': 75852,
        'zincir': '49/49 (+0)', 'commit': 112110862, 'denklem': '79/79 (+0)',
        'commit_crc': '0x06b4bc93', 'yasa': '161/161',
        'oncul': 'komit konumu VE crc koşu-öncesi yazıldı — İKİSİ birebir '
                 '(ÜST ÜSTE BEŞİNCİ tur: V435-b141 … V439-b159)',
    },
    'b160_TABAN_onculu': {
        'ongoru': '0x106b09bd — A(çizelge)=0x3d2ce396 ⊕ B(v438u1 izinden)='
                  '0x3d47ea2b @110.896.118 — koşu-ÖNCESİ (v439_pre_ongoru)',
        'gercek': '0x106b09bd', 'sonuc': 'BİREBİR — DÖRDÜNCÜ koşu-öncesi '
                                         'TABAN (b148, b152, b156, b160)',
        'uc_eksen': 'TAM', 'yuruyus': 112150356, 'govde': 13039,
    },
    'b161_b162': {
        'b161': {'yuruyus': 112398479, 'taban': '0x10bd0c7a', 'boyut': 29385,
                 'commit': 112868644, 'uc_eksen': 'TAM'},
        'b162': {'yuruyus': 112908138, 'taban': '0x10bbba75', 'boyut': 86512,
                 'zincir': '52/52 (+0) — gövde 86.512 = seansta İKİNCİ yeni '
                 'rekor (75.852 → 86.512) · komit denklem 114.292.335 (V440)'},
        'ozet': 'tek koşuda 3 üç-eksen (b159-b161) + b162 zinciri — çatlak yok',
    },
    'on_ucuncu_capa': {
        'ham_iz_tamband': '10.130.000/10.130.000 satır birebir [101.0M, '
                          '111.13M) — önceki izin (v438u1) TAMAMI; sekizinci '
                          'kez',
        'olay_capalari': '5/5 · iz 12.420.000 satır · Δ≠1 = 0',
    },
    'pq_yasalari_seri': {
        'ayriklik_ve_aritmetik': 'P⊥Q ∧ ~w = P+Q — 8/8 (b155-b161, iki izde)',
        'sahneleme_ofseti': 'w_k sahnelenmesi = yürüyüş_k − 4.590 — 7/7',
        'dedicated_relay': 'P←0x1057cd42 · Q←0x10b44d93 — 7/7',
        'q_kokeni': 'Q=gövde yalnız b157 (1/7); Q değerleri: 2825, 56, 40937, '
                    '0, 2112, 4289, 25097 — küçük tamsayılar; gövde iç '
                    'yapısına bağlı hipotez (opcode sayımı) V440-2 hedefi',
        'p_kokeni': 'P=Y yalnız b158 (Q=0 dejenere); P tam-32-bit; çizelge '
                    'A/X/Y ± kombinasyonlarla (ROL/xor/+) eşleşme yok — köken '
                    'VM iç durumda',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b162 = 30/30 (v439u1) — seri b117-b162 = 46/46',
        'oncul': 'b160-b162 = 3/3 ÖNCÜL (v439_pre_ongoru — koşu-öncesi)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b160-b162 = 3/3 yeni bant · toplam seri 21/21',
    },
    'b_formul_seri': {
        'ust_birlestirme': 'V438: 8/8 · V439: 8/8 — toplam 132/132',
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)); w_b159 = 0x7077e6ad '
                   'shld @110.893.693 = Y407 çözüm TÜMLEYENİ (tek-yörünge '
                   'denkleminin iki kökü) — çifte-yol yine kapandı',
    },
    'v439_ongorusu_v440': {
        'b162_komit_denklem': 112908138 + 16 * 86512 + 5,
        'b163_yuruyus': 112908138 + 16 * 86512 + 5 + 39494,
        'b163_taban': '0x10bdf3a0 — A_b163(çizelge 0x11918758) ⊕ B_b163 '
                      '(0x112c74f8 — v439u1 izinden üretildi @112.907.031)',
        'butce': '115.766.026 (Y385/Y395 — rekor gövde 86.512 ile kalibre)',
    },
}
with open(f'{D}/v439_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v439_tamamlanma_analizi.json + v439_kritik_bulgular.json')
