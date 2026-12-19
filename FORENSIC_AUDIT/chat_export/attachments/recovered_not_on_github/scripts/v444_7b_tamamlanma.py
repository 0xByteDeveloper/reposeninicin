#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V444-7b: TAMAMLANMA + KRİTİK BULGULAR (faz-uzatma + VERDİKT turu)."""
import json

D = '/home/z/my-project/download'
MOB_V443, SING_V443, GENEL_V443 = 100.0, 94.0, 97.6

MOB_V444 = 100.0     # zirve — VERDİKT YAKALANDI: bütünlük kapısının TAM
                     # yolu (yürüyüş→geçişler→stack-VM→MessageBoxW) izlendi
SING_V444 = 94.5     # stack-VM iki-imleç mimarisi (üretici/işçi yığında)
GENEL_V444 = round(MOB_V444 * 0.6 + SING_V444 * 0.4, 1)

tam = {
    'tur': 'V444 tamamlanma analizi (Katman 2 — Y375 etiketi) — faz-uzatma '
           '+ VERDİKT turu',
    'katman_2': {
        'MOB': {'V443': MOB_V443, 'V444': MOB_V444,
                'kazanim': 'VERDİKT OLAYI YAKALANDI: MessageBoxW '
                           '@#128.141.565 "File corrupted! …" — v435u1''den '
                           'beri süren hizalı koşuların İLK mesaj olayı; '
                           'bütünlük kapısının TAM YOLU uçtan uca izlendi '
                           '(yürüyüş b133-b197 → 6 geçiş → stack-VM 7,6M '
                           'talimat → mesaj üretimi 3M → argüman geri-sayımı '
                           '→ çağrı) · ON SEKİZİNCİ çapa 21.700.000/21.700.000 '
                           '· 6 geçiş çifti konum+sıra BİREBİR · B=0 sentinel '
                           'yeniden üretildi · b193-b197 beş üç-eksen yeniden '
                           'üretildi'},
        'SING': {'V443': SING_V443, 'V444': SING_V444,
                 'kazanim': 'STACK-VM FAZI KARAKTERİZE: İKİ İMLEÇ (esi '
                            '22.316 iterasyon · ebp 9.376) yığını 4-bayt '
                            'adımlarla tarıyor (0x2f7b58→0x2f70e0) · '
                            'push/ret dispatch 105/113 tekil handler · 257 '
                            'dönem dönüşümü (129 L1/128 L2 dönüşümlü) — '
                            'üretici/işçi çiftinin yığın-VM yansıması · '
                            'sabit 0x44c220fe dosyada 2 kez (0x17c843, '
                            '0x975c4e)'},
        'GENEL': {'V443': GENEL_V443, 'V444': GENEL_V444,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'verdikt_olayi': {
        'mesaj': 'File corrupted! This program has been manipulated and '
                 'maybe it''s infected by a Virus or cracked.',
        'insn': 128_141_565,
        'karar_mekanizmasi': 'EBX geri-sayımı 4→3→2→1→0 (argüman itme '
                             'döngüsü — V402''nin fail-başlatıcı modelinin '
                             'birebir teyidi) → eax=0x77a02bc0 '
                             '(MessageBoxW) → çağrı',
        'mesaj_uretimi': 'u16 yazımları [125.143.584, 128.136.725] — 4.125 '
                         'yazma · ~3M talimat (V396''nın T-çevrim üreticisi '
                         'ile aynı aile)',
        'kopya_durumu': 'FAIL — bilinen çatlak kopya (V376''dan beri '
                        'kanıtlı: imkânsız-crack)',
        'kapanis': 'mesaj sonrası 37K talimat: temizlik + pops/popfd/jmp → '
                   'ret (VM çıkışı) · son EBX=0',
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 429 sürüyor',
        'stack-VM handler cephesi (105/113 handler çözümlemesi — V445+)',
        'verdikt anahtar zincirinin stack-VM içindeki evrimi',
        'kampanya SING shard-0 sürüyor (hit 0)',
    ],
    'v445_onerisi': [
        'TEKRAR koşu (bütçe 128,2M): verdict olayının DETERMİNİZM kanıtı — '
        'ON DOKUZUNCU çapa 25.026.050 satır + MessageBoxW aynı talimanda',
        'stack-VM handler cenazusu (L1/L2 dispatch hedeflerinin sınıflandırılması)',
        'verdikt anahtar evrimi (keylog 120,5M-128,1M penceresi)',
        'dört-tur seans kapanışı (V442+V443+V444+V445)',
    ],
}
json.dump(tam, open(f'{D}/v444_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V443}→{MOB_V444} · SING {SING_V443}→{SING_V444} · "
      f"GENEL {GENEL_V443}→{GENEL_V444}")

bulgular = {
    'tur': 'V444',
    'verdikt_olayi': {
        'tip': 'MessageBoxW', 'insn': 128_141_565,
        'metin': 'File corrupted! This program has been manipulated and '
                 'maybe it''s infected by a Virus or cracked.',
        'geri_sayim': 'EBX 4→3→2→1→0 @128.141.508-559 (V402 argüman-itme '
                      'modeli teyit) · eax=0x77a02bc0 (MessageBoxW)',
        'onem': 'v435u1''den beri 9 hizalı koşunun İLK mesaj olayı — '
                'bütünlük kapısının tam yolu artık kanıtlı',
    },
    'on_sekizinci_capa': {
        'ham_iz_tamband': '21.700.000/21.700.000 satır birebir [101.0M, '
                          '124.8M) — v443u1''in TAMAMI; on üçüncü kez üst '
                          'üste',
        'determinizm_ongoruleri': '6 geçiş çifti konum+SIRA birebir · B=0 '
                                  'sentinel birebir · b193-b197 beş üç-eksen '
                                  'yeniden üretildi (Y422 tipi ilk koşu — '
                                  'TAM)',
        'olay_capalari': '4/4 · iz 25.026.050 satır · Δ≠1 = 12 (aynı 6 geçiş)',
    },
    'stack_vm_fazi': {
        'iki_imlec': 'L1 esi 22.316 iterasyon · L2 ebp 9.376 — ikisi de '
                     '0x2f7b58→0x2f70e0 aralığında çoğunlukla −4 adımlı',
        'dispatch': 'L1: 105 tekil handler (push edi/ret) · L2: 113 tekil '
                    '(push esi/ret)',
        'donemler': '257 dönüşüm (129 L1 / 128 L2) — dönüşümlü çalışma',
        'sabit': '0x44c220fe dosyada 2 kez (0x17c843, 0x975c4e)',
        'hipotez': 'yığın-VM yorumlayıcı — üretici/işçi çiftinin yeni '
                   'katmanı; verdict bu fazda hesaplanıyor',
    },
    'mesaj_uretimi': {
        'imza': '4.125 u16 yazma [125.143.584, 128.136.725] — V396 T-çevrim '
                'üreticisi ailesi',
        'hedefler': 'yığın metin tamponu (0x2f7102-0x2f710e baskın)',
    },
    'blok_durumu': {
        'yuruyus_bolgesi': 'b197 sonrası yeni blok YOK (bölge-sonu teyit)',
        'yeni_faz_uzunluk': 'yeni faz [124,8M+]: 3.326.049 talimat · toplam '
                            'faz 120,5M→128,18M ≈ 7,7M',
    },
    'v444_ongorusu_v445': {
        'tekrar_kosu': 'bütçe 128,2M — verdict determinizmi + ON DOKUZUNCU '
                       'çapa (25.026.050 satır)',
        'analizler': 'stack-VM handler cenazusu · verdikt anahtar evrimi · '
                     'seans kapanışı',
    },
}
with open(f'{D}/v444_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v444_tamamlanma_analizi.json + v444_kritik_bulgular.json')
