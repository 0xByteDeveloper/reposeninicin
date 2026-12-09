#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-7b: TAMAMLANMA + KRİTİK BULGULAR (kurtarma + b179/b180 turu)."""
import json

D = '/home/z/my-project/download'
MOB_V441, SING_V441, GENEL_V441 = 100.0, 92.5, 97.0

MOB_V442 = 100.0     # zirve korundu — 14 üç-eksen + 7. komit öncülü + 7. TABAN öncülü
SING_V442 = 93.5     # Q KAPALI FORMÜLÜ: Q = gövde & ~in1 (13/13) · in2=~gövde
                     # (13/13) · P⊆in1 · δ⊆gövde · P∩gövde=0 — Q≤gövde teorem oldu
GENEL_V442 = round(MOB_V442 * 0.6 + SING_V442 * 0.4, 1)

tam = {
    'tur': 'V442 tamamlanma analizi (Katman 2 — Y375 etiketi) — kurtarma + '
           'b179/b180 turu',
    'altyapi_kurtarmasi': {
        'sorun': 'sandbox geri-dönüşümü (8 Ara 23:22): work/binaries/ (4 DLL), '
                 'scripts/v373_diff.py + 5 bağımlılık, .gh_token, SING '
                 'kampanya süreçleri kayboldu',
        'cozum': 'V442-0: GitHub arşivinden (reposeninicin) 118 dosya '
                 'kurtarıldı — DLL''ler (PARTIAL_REVERSED), emülatör '
                 '(DEEPSCAN/emulator V429 kopyası — son arşivlenen), v43x '
                 'betikleri, kampanya zinciri (v418_2c→v417_2a→v416_2b); '
                 'v433_0_gerikurulum deterministik yeniden üretimle v414s3 '
                 'dosyalarını kurdu (sha c7b759c8 V433 kaydıyla birebir); '
                 'duman testi EP 0x1078777d birebir; SING kampanyası ckpt '
                 '301''den + indirme turu 26 yeniden başlatıldı',
        'kanit': 'kurtarılan emülatörün doğruluğu ON ALTINCI tam-band çapası '
                 'tarafından kanıtlandı: v442u1 [101.0M,117.219.784) = '
                 'v441u1''in TAMAMI 16.219.784 satır birebir'},
    'katman_2': {
        'MOB': {'V441': MOB_V441, 'V442': MOB_V442,
                'kazanim': 'b179-b192 ON DÖRT üç-eksen (yasa 192/192 · '
                           'denklem 112/112 · zincir 85/85) + b193 zinciri · '
                           'b179 komit ÖNCÜL BİREBİR (konum 117.628.586 + crc '
                           '0x9279017b — YEDİNCİ tur üst üste) · b180 TABAN '
                           'ÖNCÜL BİREBİR (0x10b9262a — YEDİNCİ koşu-öncesi '
                           'taban: b148,b152,b156,b160,b163,b173,b180) · ON '
                           'ALTINCI tam-band çapa 16.219.784/16.219.784 (on '
                           'birinci kez) · A-çizelge 61/61 (b133-b193) · RVA '
                           '14/14 (seri 52/52) · B-formül 30/30 (seri '
                           '200/200)'},
        'SING': {'V441': SING_V441, 'V442': SING_V442,
                 'kazanim': 'Q KAPALI FORMÜLÜ ÇÖZÜLDÜ: Q = gövde & ~in1 · '
                            'bölge 0x10be9651-69''un girdileri kanıtlandı: '
                            'in2 = ~gövde (13/13 birebir) · in1 = P|δ · '
                            'P⊆in1 (13/13) · δ⊆gövde (13/13) · P∩gövde=0 '
                            '(13/13) · Q≤gövde yasası (V440, olasılık '
                            '~10⁻⁴¹) ARTIK TEOREM (bit-VE alt-kümesi) · '
                            'bölge evrensel De Morgan ailesi (296/296: '
                            '~(in1|in2))'},
        'GENEL': {'V441': GENEL_V441, 'V442': GENEL_V442,
                  'formul': 'MOB×0.6 + SING×0.4',
                  'duzeltme': 'olay-çapası karşılaştırma çifti v439''dan beri '
                              'stale (v438↔v437) idi — V442''de düzeltildi; '
                              'v441↔v440 geriye dönük 4/4 önek-birebir '
                              'DOĞRULANDI (gizli sorun yoktu)'},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 26. tur sürüyor (429 deseni)',
        'δ''nin kökeni: in1 = P|δ''de δ ⊆ gövde alt-maski — üretim noktası '
        'V443 hedefi (girdi yazarları: 0x106ba3c1/0x10bf9421/0x10718327 '
        'ailesi)',
        'Q=0 kısa-yolu: b180/b185 (gövde 1/4 B) bölge eşleşmesi yok — trivial '
        'üretim yolu ayrı (V443 küçük not)',
        'kampanya SING shard-0 sürüyor (301+/1303 birim · hit 0)',
    ],
    'v443_onerisi': [
        'b193 komit testi (denklem 119.807.236 · gövde 29.110 · crc öngörüsü '
        '0x4478552e — SEKİZİNCİ tur üst üste hedefi)',
        'b194 TABAN ÖNCÜL testi (A=0x1737f034 ⊕ B=0x1757ae0c — v442u1 '
        'izinden @119.340.364 → 0x10605e38 — SEKİZİNCİ koşu-öncesi taban)',
        'δ kökeni: in1 üretim zinciri (yazar EIP''lerin girdi izi)',
        'ON YEDİNCİ tam-band çapası (v443u1 ⊇ v442u1 — 18.780.000 satır)',
    ],
}
json.dump(tam, open(f'{D}/v442_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V441}→{MOB_V442} · SING {SING_V441}→{SING_V442} · "
      f"GENEL {GENEL_V441}→{GENEL_V442}")

bulgular = {
    'tur': 'V442',
    'sandbox_kurtarmasi': {
        'kayip': 'binaries + emülatör + bağımlılıklar + token + süreçler '
                 '(8 Ara 23:22 geri-dönüşümü)',
        'geri_kurulum': '118 dosya GitHub arşivinden; v414s3 sha-birebir '
                        'yeniden üretim; duman testi EP birebir; kanıt = 16. '
                        'çapa 16.219.784 satır birebir',
    },
    'b179_komit_oncul': {
        'konum_ongoru': 117628586, 'konum_gercek': 117628586,
        'crc_ongoru': '0x9279017b', 'crc_gercek': '0x9279017b',
        'sonuc': 'BİREBİR — YEDİNCİ tur üst üste komit ÖNCÜLÜ (b141→b179)',
        'uc_eksen': 'TAM (gövde 28.529 · 456.464 talimat = bütçe modelinin '
                    '%32,98''i)',
    },
    'b180_taban_oncul': {
        'ongoru': '0x10b9262a', 'gercek': '0x10b9262a',
        'sonuc': 'BİREBİR — YEDİNCİ koşu-öncesi TABAN (b148,b152,b156,b160,'
                 'b163,b173,b180) · w_b179 çifte-yol: shld kökü 0x220204e5 '
                 'r=7 @117.168.585 = Y407 tümleyen-çifti 0xddfdfb1a',
        'b180_govdesi': '1 BAYT (gövde-1 ilk kez görüldü — b180 komiti 21 '
                        'talimat sonra)',
    },
    'b179_b192_on_dort_uc_eksen': {
        'ozet': 'b179 (28.529) · b180 (1) · b181 (9.539) · b182 (1.484) · '
                'b183 (8.555) · b184 (14.530) · b185 (4) · b186 (12.485) · '
                'b187 (817) · b188 (6) · b189 (12) · b190 (233) · b191 (12) '
                '· b192 (24.816) — hepsi üç-eksen TAM · b193 zinciri '
                '(29.110 · komit denklem 119.807.236 → V443)',
        'yasa_seri': '192/192 · denklem 112/112 · zincir 85/85 — çatlak yok',
    },
    'q_kapali_formulu': {
        'bölge': '0x10be9651-69: mov ecx,[ebp] → xor al,dl → shr al,cl → sar '
                 'ax,cl → mov eax,[ebp+4] → not ecx → not eax → and ecx,eax '
                 '→ jmp Q-relay (0x10b44d93)',
        'formul': 'Q = gövde & ~in1',
        'kanitlar': {'in2_tumugu_govde': '13/13 (in2 = ~gövde — birebir)',
                     'P_in1_alt_kumesi': '13/13 (in1 = P|δ)',
                     'delta_govde_alt_kumesi': '13/13 (δ = in1&~P ⊆ gövde)',
                     'P_govde_kesisim_sifir': '13/13',
                     'q_formul_kanit': '13/13 (Q = gövde & ~in1)'},
        'q_kucuk_govde_teoremi': 'V440''ın ~10⁻⁴¹ olasılıklı kısıtı ARTIK '
                                 'TEOREM: Q, gövdenin bit-VE alt-kümesi',
        'demorgan_ailesi': 'bölge 296/296 çalıştırmada ~(in1|in2) — w = '
                           '~(P|q) ile aynı De Morgan ailesi (üretici-işçi '
                           'birliği)',
        'ornek': 'b179: gövde 28.529 (0x6f71) · in1=0xddfd946b (P=0xddfd900a '
                 '| δ=0x461) · in2=0xffff908e (~gövde) → Q=0x6b10 '
                 '(= 0x6f71 & ~0xddfd946b)',
    },
    'on_altinci_capa': {
        'ham_iz_tamband': '16.219.784/16.219.784 satır birebir [101.0M, '
                          '117.219.784) — önceki izin (v441u1) TAMAMI; on '
                          'birinci kez üst üste tam-iz',
        'olay_capalari': '4/4 (DÜZELTİLMİŞ çift v442↔v441) · iz 18.780.000 '
                         'satır · Δ≠1 = 0',
    },
    'olay_capasi_duzeltmesi': {
        'hata': 'v439_1''den beri olay-çapası karşılaştırması stale çifti '
                '(v438u1↔v437u1) test ediyordu',
        'duzeltme': 'V442-1''den itibaren doğru çift (yeni↔önceki); v441↔v440 '
                    'geriye dönük DOĞRULANDI: yazma/okuma/rdtsc/keylog 4/4 '
                    'önek-birebir — gizli sorun YOKTU (izler deterministik '
                    'idi)',
        'ders': 'kopyalanan test şablonlarında değişken isimleri her tur '
                'güncellenmeli — Y419',
    },
    'a_cizelge_ve_rva': {
        'a_cizelge': '61/61 (b133-b193) · ÖNCÜL b180-b190 11/11',
        'rva_cevrim': 'b180-b193 = 14/14 yeni bant · toplam seri 52/52',
        'b_formul': '30/30 yeni olay · toplam 200/200',
    },
    'v442_ongorusu_v443': {
        'b193_komit_denklem': 119807236,
        'b193_crc_ongoru': '0x4478552e',
        'b194_yuruyus': 119846730,
        'b194_taban': '0x10605e38 — A(0x1737f034) ⊕ B(0x1757ae0c — v442u1 '
                      'izinden @119.340.364)',
        'butce': '121.280.927 (Y385/Y395 — rekor gövde 86.512)',
    },
}
with open(f'{D}/v442_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v442_tamamlanma_analizi.json + v442_kritik_bulgular.json')
