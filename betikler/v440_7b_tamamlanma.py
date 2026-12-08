#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V440-7b: TAMAMLANMA + KRİTİK BULGULAR (tek betik)."""
import json

D = '/home/z/my-project/download'
MOB_V439, SING_V439, GENEL_V439 = 100.0, 91.5, 96.6

MOB_V440 = 100.0     # zirve korundu — TEK KOŞUDA 11 üç-eksen (seans rekoru)
SING_V440 = 92.0     # p/q yasaları 17/17 + Q≤gövde kısıtı + 4590 ofseti 17/17
GENEL_V440 = round(MOB_V440 * 0.6 + SING_V440 * 0.4, 1)

tam = {
    'tur': 'V440 tamamlanma analizi (Katman 2 — Y375 etiketi)',
    'katman_2': {
        'MOB': {'V439': MOB_V439, 'V440': MOB_V440,
                'kazanim': 'b162-b172 ON BİR üç-eksen TEK KOŞUDA (yasa '
                           '172/172 · denklem 92/92 · zincir 63/63) — seans '
                           'rekoru · ON DÖRDÜNCÜ tam-band çapa 12.420.000/'
                           '12.420.000 (dokuzuncu kez) · b162 komit ÖNCÜL '
                           'birebir (konum 114.292.335 + crc 0x83fd827e — '
                           'ÜST ÜSTE ALTINCI tur) · b163 TABAN ÖNCÜL BİREBİR '
                           '(0x10bdf3a0 — BEŞİNCİ koşu-öncesi taban) · '
                           'A-çizelge 40/40 + ÖNCÜL 8/10 (b171/b172 için '
                           "öngörü yapılmamıştı — çizelge b170 dek okunmuştu) "
                           '· RVA çevrimi 10/10 (seri 31/31)'},
        'SING': {'V439': SING_V439, 'V440': SING_V440,
                 'kazanim': 'p/q yasaları 17/17 (b155-b172, üç izde): P⊥Q · '
                            '~w=P+Q · sahneleme=yürüyüş−4590 (17/17) · YENİ '
                            'KISIT: Q ≤ gövde (17/17 — rastlantı olasılığı '
                            '~10⁻⁴¹) · marker ve geçiş-sayımı hipotezleri '
                            'ÇÜRÜTÜLDÜ (b158/b164 farklı işaretçiler; geçiş '
                            'sayıları uymuyor) — Q kökeni VM-iç sayaç'},
        'GENEL': {'V439': GENEL_V439, 'V440': GENEL_V440,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 22. tur sürüyor, 23-24 kuyrukta',
        'Q kökeninin tam formülü: Q ≤ gövde her zaman; tek-bayt-uniform gövdeler '
        'Q=0 (b158: 0x00×4, b164: 0xFF×4); b157/b170 Q=gövde — blok başına '
        'değişen bayt-sınıfı/sayaç hipotezi (V441-2: b173+ örnekleri + '
        '16-komut şablonunun bayt-değerine göre mikro-yol varyasyonu)',
        'kampanya SING shard-0 sürüyor',
    ],
    'v441_onerisi': [
        'b173+ komit zinciri (b173 yürüyüş @115.785.587 · A=0x3d389b49 · '
        'B_b173=0x3d533c95 @115.743.333 → TABAN öngörüsü 0x106ba7dc)',
        'b173 TABAN ÖNCÜL testi (ALTINCI koşu-öncesi taban)',
        'p/q: b173-b177 örnekleri + 16-komut şablon varyasyon analizi (Q kökeni)',
        'ON BEŞİNCİ tam-band çapası (v441u1 ⊇ v440u1 tamamı — 14.766.026 satır)',
        'kampanya sürdürme · indirme 25. tur',
    ],
}
json.dump(tam, open(f'{D}/v440_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V439}→{MOB_V440} · SING {SING_V439}→{SING_V440} · "
      f"GENEL {GENEL_V439}→{GENEL_V440}")

bulgular = {
    'tur': 'V440',
    'b162_komit_uc_eksen': {
        'yuruyus_basi': 112908138, 'taban': '0x10bbba75', 'boyut': 86512,
        'zincir': '53/53 (+0)', 'commit': 114292335, 'denklem': '82/82 (+0)',
        'commit_crc': '0x83fd827e', 'yasa': '172/172',
        'oncul': 'komit konumu VE crc koşu-öncesi yazıldı — İKİSİ birebir '
                 '(ÜST ÜSTE ALTINCI tur: V435-b141 … V440-b162)',
    },
    'b163_TABAN_onculu': {
        'ongoru': '0x10bdf3a0 — A(çizelge)=0x11918758 ⊕ B(v439u1 izinden)='
                  '0x112c74f8 @112.907.031 — koşu-ÖNCESİ (v440_pre_ongoru)',
        'gercek': '0x10bdf3a0', 'sonuc': 'BİREBİR — BEŞİNCİ koşu-öncesi TABAN '
                                         '(b148, b152, b156, b160, b163)',
        'uc_eksen': 'TAM', 'yuruyus': 114331829, 'govde': 28902,
    },
    'b164_b172_dokuz_uc_eksen': {
        'ozet': 'b164 (4 B) · b165 (15.181 B) · b166 (8.479 B) · b167 (83 B) · '
                'b168 (1.581 B) · b169 (11.111 B) · b170 (12 B) · b171 (717 B) · '
                'b172 (103 B) — HEPSİ üç-eksen TAM; tek koşuda 11 blok (seans '
                'rekoru); çatlak yok',
        'b173_ongoru': 'yürüyüş @115.785.587 (bütçe dışı 19.561 komut!) · '
                       'A_b163=0x11918758 → B_b173=0x3d533c95 @115.743.333 → '
                       'TABAN 0x106ba7dc (V441 PRE malzemesi)',
    },
    'on_dorduncu_capa': {
        'ham_iz_tamband': '12.420.000/12.420.000 satır birebir [101.0M, '
                          '113.42M) — önceki izin (v439u1) TAMAMI; dokuzuncu '
                          'kez',
        'olay_capalari': '5/5 · iz 14.766.026 satır · Δ≠1 = 0',
    },
    'pq_yasalari_17': {
        'ayriklik_ve_aritmetik': 'P⊥Q ∧ ~w = P+Q — 17/17 (b155-b172, üç izde)',
        'sahneleme_ofseti': 'yürüyüş − 4.590 — 17/17',
        'yeni_kisit': 'Q ≤ gövde — 17/17 (kısıt rastlantı olasılığı ~10⁻⁴¹; '
                      'Q gövde-türetilmiş bir sayaç)',
        'curuten_hipotezler': 'tek-işaretçi bayt (b158=0x00, b164=0xFF — '
                              'farklı işaretçiler çürüttü) · geçiş-sayımı '
                              '(iç geçişler Q ile eşleşmiyor) · çizelge X/Y '
                              'düşük bitleri (eşleşme yok)',
        'dejenere_durumlar': 'Q=0 ⟺ 4-bayt uniform gövde (b158: 00×4, b164: '
                             'FF×4) · Q=gövde: b157, b170',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b172 = 40/40 (v440u1) — seri b117-b172 = 56/56',
        'oncul': 'b163-b170 = 8/8 ÖNCÜL (b171/b172 için öngörü yoktu — çizelge '
                 'b170\'e kadar okunmuştu)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b163-b172 = 10/10 yeni bant · toplam seri 31/31',
    },
    'b_formul_seri': {
        'ust_birlestirme': 'V440: 22/22 (11 gerçek B + 11 0xfffff7fX '
                           'housekeeping) — toplam 154/154',
        'y_kopru': 'w_b162 = 0x0d25a3ed (shld @112.904.606 = Y407 çözüm '
                   'tümleyeni) — çifte-yol dördüncü kez',
    },
    'v440_ongorusu_v441': {
        'b173_yuruyus': 115785587,
        'b173_taban': '0x106ba7dc — A_b173(çizelge 0x3d389b49) ⊕ B_b173 '
                      '(0x3d533c95 — v440u1 izinden @115.743.333)',
        'butce': '117.219.784 (Y385/Y395 — rekor gövde 86.512)',
    },
}
with open(f'{D}/v440_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v440_tamamlanma_analizi.json + v440_kritik_bulgular.json')
