#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-7b: TAMAMLANMA + KRİTİK BULGULAR (verdikt determinizmi + DÖRT-TUR
SEANS KAPANIŞI: V442+V443+V444+V445)."""
import json

D = '/home/z/my-project/download'
MOB_V444, SING_V444, GENEL_V444 = 100.0, 94.5, 97.8

MOB_V445 = 100.0     # zirve — VERDİKT DETERMİNİZMİ: iki koşuda MessageBoxW
                     # AYNI talimanda (128.141.565) + 19. çapa TAM
SING_V445 = 95.0     # handler cenazusu: 105/113 TAMAMEN AYRIK küme (0
                     # ortak — çift-işlemci) + anahtar evrimi 4,3× yoğunluk
GENEL_V445 = round(MOB_V445 * 0.6 + SING_V445 * 0.4, 1)

tam = {
    'tur': 'V445 tamamlanma analizi (Katman 2 — Y375 etiketi) — verdikt '
           'determinizmi + DÖRT-TUR SEANS KAPANIŞI (V442-V445)',
    'katman_2': {
        'MOB': {'V444': MOB_V444, 'V445': MOB_V445,
                'kazanim': 'VERDİKT DETERMİNİZMİ KANITLANDI: MessageBoxW '
                           '@#128.141.565 İKİ koşuda (v444u1+v445u1) AYNI '
                           'talimanda, aynı metinle · koşu doğal bitişi AYNI '
                           '(128.178.817) · ON DOKUZUNCU tam-band çapa '
                           '25.026.050/25.026.050 (iz TAMAMI — verdikt yolu '
                           'dahil; ondördüncü kez) · b193-b197 beş üç-eksen '
                           'yeniden üretimi (5/5)'},
        'SING': {'V444': SING_V444, 'V445': SING_V445,
                 'kazanim': 'HANDLER CENAZUSU: L1 105 · L2 113 tekil '
                            'handler — kümeler TAMAMEN AYRIK (0 ortak) = '
                            'çift-işlemci tasarımı (üretici/işçi ayrı '
                            'komut kümeleriyle) · ilk-komut aileleri: '
                            'L1 104 veri+1 arit · L2 111 veri+1 kontrol+1 '
                            'arit · ANAHTAR EVRİMİ: stack-VM fazında '
                            '182.867 EBX değişimi (23.899/M = yürüyüş '
                            'fazının 4,3 katı) · 21.304 tekil değer · son '
                            'yaklaşım 0xbe46cd03→4→3→2→1→0'},
        'GENEL': {'V444': GENEL_V444, 'V445': GENEL_V445,
                  'formul': 'MOB×0.6 + SING×0.4',
                  'dort_tur_seans_ozeti': {
                      'V442': 'sandbox kurtarması (118 dosya) + b179/b180 '
                              'öncülleri (7./7.) + b179-b192 14 üç-eksen + '
                              'Q KAPALI FORMÜLÜ + 16. çapa 16,22M',
                      'V443': 'b193/b194 öncülleri (8./8.) + b193-b197 beş '
                              'üç-eksen + Q|δ=gövde bölüşümü 18/18 + δ '
                              'enjeksiyonu + YÜRÜYÜŞ BÖLGESİ SONU b197 + 17. '
                              'çapa 18,78M',
                      'V444': 'VERDİKT YAKALANDI (MessageBoxW @128.141.565) '
                              '+ stack-VM iki imleç + 18. çapa 21,7M',
                      'V445': 'VERDİKT DETERMİNİZMİ (iki koşu aynı taliman) '
                              '+ handler cenazusu (ayrık kümeler) + anahtar '
                              'evrimi + 19. çapa 25,03M',
                      'seriler': 'yasa 192→197 · denklem 112→117 · zincir '
                                 '85→90 · A-çizelge 61→65 (b133-b197 bölge '
                                 'tamamı) · RVA 52→56 · B-formül 200→215 · '
                                 'GENEL 97,0→98,0'}},
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 429 deseni sürüyor',
        'stack-VM handler GÖVDELERİNİN tam çözümü (ilk-komut aileleri '
        'çıkarıldı — gövde semantiği V446+)',
        'verdikt anahtar zincirinin kapalı formülü (21.304 tekil değer — '
        'soy analizi)',
        'kampanya SING shard-0 sürüyor (hit 0 — desen beklenen aralıkta)',
    ],
    'v446_onerisi': [
        'stack-VM handler gövde semantiği (105+113 handler tam talimat '
        'dökümü)',
        'verdikt anahtar soy analizi (EBX evrim ağacı — yürüyüş anahtar '
        'ile ilişki)',
        'Y-tablosunun b197 sonrası durumu (çizelge b198-b419 girişleri '
        'tüketilmedi — ikinci bölge koşulu var mı?)',
        'orijinal dosya (indirme turları) — crack lokalizasyonu için '
        'temiz kopya',
    ],
}
json.dump(tam, open(f'{D}/v445_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V444}→{MOB_V445} · SING {SING_V444}→{SING_V445} · "
      f"GENEL {GENEL_V444}→{GENEL_V445}")

bulgular = {
    'tur': 'V445',
    'verdikt_determinizmi': {
        'olay': 'MessageBoxW @#128.141.565',
        'kanit': 'İKİ bağımsız koşu (v444u1 bütçe 130M + v445u1 bütçe '
                 '128,2M) AYNI talimanda olay · aynı metin · koşu doğal '
                 'bitişi 128.178.817 (ikisinde de) · iz kapanışı 128.141.564',
        'onem': 'bütünlük kapısının tam yolu (yürüyüş→stack-VM→verdikt) '
                'uçtan uca DETERMİNİSTİK — çapa zinciri verdikte birleşti',
    },
    'on_dokuzuncu_capa': {
        'ham_iz_tamband': '25.026.050/25.026.050 satır birebir — v444u1''in '
                          'TAMAMI (verdikt yolunu da kapsayan ilk çapa); '
                          'ondördüncü kez üst üste',
        'olay_capalari': '4/4 (v445u1↔v444u1) · Δ≠1=12 (aynı 6 geçiş çifti)',
        'blok_yeniden_uretimi': 'b193-b197 5/5 üç-eksen (aynı konum+crc)',
    },
    'handler_cenazusu': {
        'L1': '105 tekil handler · 22.316 dispatch · aileler: 104 veri + 1 '
              'arit',
        'L2': '113 tekil handler · 9.376 dispatch · aileler: 111 veri + 1 '
              'kontrol + 1 arit',
        'ortak': '0 — kümeler TAMAMEN AYRIK: çift-işlemci tasarımı '
                 '(üretici/işçi ayrı komut kümeleri)',
    },
    'anahtar_evolimi': {
        'stack_vm_fazi': '182.867 EBX değişimi · 23.899/M (yürüyüş fazının '
                         '4,3 katı) · 21.304 tekil değer',
        'sik_degerler': '0x10702ec6 (imaj adresi!) · 0xef8dc6d3/0xef8dc6d7 '
                        '(127''şer tekrar — döngüsel)',
        'son_yaklasim': '0xbe46cd03 → 0x4 → 0x3 → 0x2 → 0x1 → 0x0 (verdict '
                        'geri-sayımı)',
    },
    'dort_tur_seansi': {
        'turlar': 'V442 (kurtarma+Q formülü) · V443 (bölüşüm+bölge sonu) · '
                  'V444 (verdikt) · V445 (determinizm+kapanış)',
        'yeni_seriler': 'yasa 197/197 · denklem 117/117 · zincir 90/90 · '
                        'A-çizelge 65/65 (bölge tamamı) · RVA 56/56 · '
                        'B-formül 215/215',
        'capalar': '16.-19. çapalar: 16,22M + 18,78M + 21,70M + 25,03M — '
                   'hepsi TAM-BAND',
        'onecul_zinciri': 'komit ÖNCÜL 8 tur üst üste (b141→b193) · TABAN '
                          'ÖNCÜL 8 kez (b148…b194) — bölge sonuna kadar '
                          'kusursuz',
        'yontemler': 'Y418-Y424 (7 yeni: tümleyen-eşleştirme · şablon '
                     'tazeliği · bölüşüm-avi · kanun-kırılımı=sınır · '
                     'determinizm-öngörüsü · iki-imleç ayrıştırması · '
                     'olay-tekrarı kanıtı)',
        'altyapi': 'sandbox kurtarması (V442-0: 118 dosya + sha kanıtlı '
                   'v414s3 yeniden üretimi) · SING kampanyası ckpt '
                   '301''den devam · indirme 26. tur (429)',
    },
}
with open(f'{D}/v445_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v445_tamamlanma_analizi.json + v445_kritik_bulgular.json')
