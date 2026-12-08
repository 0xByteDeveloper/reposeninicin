#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V441-7b: TAMAMLANMA + KRİTİK BULGULAR (dört-tur seans kapanışı)."""
import json

D = '/home/z/my-project/download'
MOB_V440, SING_V440, GENEL_V440 = 100.0, 92.0, 96.8

MOB_V441 = 100.0     # zirve korundu — 6 üç-eksen + 6. TABAN öncülü + yeni ufuk tipi
SING_V441 = 92.5     # p/q yasaları 23/23 + Q-üretim bölgesi tanımlandı
GENEL_V441 = round(MOB_V441 * 0.6 + SING_V441 * 0.4, 1)

tam = {
    'tur': 'V441 tamamlanma analizi (Katman 2 — Y375 etiketi) — dört-tur seans kapanışı',
    'katman_2': {
        'MOB': {'V440': MOB_V440, 'V441': MOB_V441,
                'kazanim': 'b173-b178 ALTI üç-eksen (yasa 178/178 · denklem '
                           '98/98 · zincir 70/70) + b179 zinciri · ON BEŞİNCİ '
                           'tam-band çapa 14.766.026/14.766.026 (onuncu kez) · '
                           'b173 YÜRÜYÜŞ ÖNCÜLÜ birebir (115.785.587 — önceki '
                           'bütçenin 19.561 komut ÖTESİNDEN öngörüldü: Y405 '
                           'yeni ufuk tipi) · b173 TABAN ÖNCÜL BİREBİR '
                           '(0x106ba7dc — ALTINCI koşu-öncesi taban) · '
                           'A-çizelge 47/47 + ÖNCÜL 7/7 · RVA çevrimi 7/7 '
                           '(seri 38/38)'},
        'SING': {'V440': SING_V440, 'V441': SING_V441,
                 'kazanim': 'p/q yasaları 23/23 (b155-b179, dört izde): P⊥Q · '
                            '~w=P+Q · sahneleme=yürüyüş−4590 · Q≤gövde — '
                            'TÜMÜ evrensel · Q-üretim bölgesi tanımlandı '
                            '(0x10be9651-69: mov ecx,[ebp] → xor/shr/sar '
                            'zinciri) · yürüyüş 16-komut şablonu EIP-düzeyinde '
                            'tek düze (Q mikroyol sayacı değil — kanıtlandı)'},
        'GENEL': {'V440': GENEL_V440, 'V441': GENEL_V441,
                  'formul': 'MOB×0.6 + SING×0.4',
                  'seans_ozeti': 'V438-V441 dört tur: yasa 158→178 · denklem '
                                 '78→98 · zincir 48→70 · A-çizelge 27→47 · '
                                 'GENEL 96.4→97.0 · çatlak yok'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 22-25. turlar (429 deseni '
        'sürüyor)',
        'Q kökeninin tam formülü: 23/23 kısıtlar (Q≤gövde, P⊥Q, ~w=P+Q) + '
        'üretim bölgesi biliniyor; kapalı formül için 0x10be9651-69 girdi '
        'izlenebilirliliği (V442 hedefi)',
        'kampanya SING shard-0 sürüyor (hit 0 — desen beklenen aralıkta)',
    ],
    'v442_onerisi': [
        'b179 komit testi (denklem 117.628.586 · gövde 28.529)',
        'b180 TABAN ÖNCÜL testi (A_b180=0x93c255c0 ⊕ B_b180=0x937b73ea — '
        'v441u1 izinden @117.171.010 → 0x10b9262a — YEDİNCİ koşu-öncesi)',
        'Q kökeni: 0x10be9651-69 girdi zinciri (eax=0x28/ecx=0x49e50a '
        'sınıfı değerlerin izlenebilirliliği)',
        'ON ALTINCI tam-band çapası (v442u1 ⊇ v441u1 tamamı — 16.219.784 '
        'satır)',
    ],
}
json.dump(tam, open(f'{D}/v441_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V440}→{MOB_V441} · SING {SING_V440}→{SING_V441} · "
      f"GENEL {GENEL_V440}→{GENEL_V441}")

bulgular = {
    'tur': 'V441',
    'b173_oncul_yeni_ufuk': {
        'yuruyus_ongoru': 115785587, 'yuruyus_gercek': 115785587,
        'sonuc': 'BİREBİR — yürüyüş önceki bütçenin 19.561 komut ötesinden '
                 'öngörüldü (b173 gövdesi bilinmeden zincir denklemiyle)',
        'taban_onculu': '0x106ba7dc — ALTINCI koşu-öncesi TABAN (b148, b152, '
                        'b156, b160, b163, b173) — BİREBİR',
        'uc_eksen': 'TAM (komit @115.827.048 · denklem +0 · crc ✓ · gövde '
                    '2.591 koşuda okundu)',
    },
    'b174_b179': {
        'ozet': 'b174 (13 B) · b175 (18.394 B) · b176 (10.409 B) · b177 '
                '(2.338 B) · b178 (38.101 B) — BEŞİ üç-eksen TAM + b179 '
                'zinciri (28.529 B · komit denklem 117.628.586 → V442)',
    },
    'on_besinci_capa': {
        'ham_iz_tamband': '14.766.026/14.766.026 satır birebir [101.0M, '
                          '115.766.026) — önceki izin (v440u1) TAMAMI; onuncu '
                          'kez üst üste tam-iz',
        'olay_capalari': '5/5 · iz 16.219.784 satır · Δ≠1 = 0',
    },
    'pq_yasalari_23': {
        'ayriklik_ve_aritmetik': 'P⊥Q ∧ ~w = P+Q — 23/23 (b155-b179, dört '
                                 'izde kesintisiz)',
        'sahneleme_ofseti': 'yürüyüş − 4.590 — 23/23',
        'q_kisit': 'Q ≤ gövde — 23/23',
        'sablon_kaniti': 'yürüyüş 16-komut şablonu EIP-düzeyinde TEKDÜZE '
                         '(b167/b170/b172 analizinde yalnız 2 şablon:normal '
                         'döngü + son-bayt komit çıkışı) — Q mikroyol sayıcı '
                         'hipotezi KANITLA çürütüldü',
        'q_uretim_bolgesi': '0x10be9651-69: mov ecx,[ebp] (P-yanı değer '
                            'yükler) · xor al,dl · shr al,cl · sar ax,cl · '
                            'mov eax,[ebp+4] — Q bu zincirden çıkıyor; '
                            'b174 örneği: eax=0x28, sar ile 0 (Q=0)',
    },
    'a_cizelge_ekseni': {
        'dogrulama': 'b133-b179 = 47/47 (v441u1) — seri b117-b179 = 63/63',
        'oncul': 'b173-b179 = 7/7 ÖNCÜL (v441_pre_ongoru — koşu-öncesi)',
    },
    'rva_kapali_cevrim': {
        'dogrulama': 'b173-b179 = 7/7 yeni bant · toplam seri 38/38',
    },
    'b_formul_seri': {
        'ust_birlestirme': 'V441: 16/16 — toplam 170/170',
        'y_kopru': 'w_b172 = 0x77accf30 (shld @115.740.908 = Y407 çözümü '
                   'AYNI kök — beşinci çifte-yol, ilk kez tümleyen değil '
                   'birebir)',
    },
    'v441_ongorusu_v442': {
        'b179_komit_denklem': 117628586,
        'b180_yuruyus': 117668080,
        'b180_taban': '0x10b9262a — A_b180(çizelge 0x93c255c0) ⊕ B_b180 '
                      '(0x937b73ea — v441u1 izinden @117.171.010)',
        'butce': '118.672.533 (Y385/Y395 — rekor gövde 86.512)',
    },
}
with open(f'{D}/v441_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v441_tamamlanma_analizi.json + v441_kritik_bulgular.json')
