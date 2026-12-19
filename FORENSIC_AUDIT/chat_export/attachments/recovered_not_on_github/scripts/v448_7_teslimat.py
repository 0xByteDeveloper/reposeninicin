#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V448-7: KRİTİK BULGULAR + TAMAMLANMA (teslimat üretici)."""
import json
import time

D = '/home/z/my-project/download'

bulgular = {
    'tur': 'V448',
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_iki_duzlemli_yapi': {
        'olay': 'tur = SABİT program + iki düzlem (anahtar/veri ayrımı)',
        'kanit': 'tur0↔tur1 satır diff: %83,6 özdeş · fark YALNIZ '
                 'ECX(3.543)/EAX(2.016)/EDX(1.210) satırlarında — EBX/ESI/'
                 'EDI/EBP yörüngeleri %100 sabit · EBX tur içinde 1.096 '
                 'tekil durum → TOHUMA DÖNER (V446-2''nin 1096''sının '
                 'kökeni: tur-döngüsel anahtar çizelgesi) · tur başı/başı '
                 'yazmaçlar 126 turda Δ=0',
        'onem': 'anahtar düzlemi tur-bağımsız (çizelge), veri düzlemi '
                'sayaç-bağımlı — turun işlevi: sayaç beslemeli veri '
                'işleme, anahtar çizelgesi eşliğinde (V448-1/1b, Y432)',
    },
    'tur_sayaci_adres_degeri': {
        'olay': 'tur sayacı 0x106c0000+t DEREF DEĞİL — adres-değeri '
                'karıştırma',
        'kanit': 'OKU-PENCERE hedefli koşusu (v448s1): [0x106bff00, '
                 '0x106c0200) bölgesinde turlar sırasında 0 okuma (tur-0 '
                 've tur-1) · 794 okumanın TAMAMI tur-öncesi: (a) erken '
                 'evre insn 11,17M-11,19M: 768 ardışık bayt okuma — '
                 'pencerenin TAMAMI, boşluksuz; (b) yürüyüş-sonu insn '
                 '120,52M: 1B/4B dönüşümlü 26 okuma @0x106c01bb+ (her '
                 'okuma FARKLI eip''den — talimat-başına tek okuma zinciri) '
                 '· 0x106c0000''ın tek okuması erken evrede (değer 0xff '
                 '= dosya baytı birebir)',
        'onem': '126 tur = 126 kod-baytı checksum YANLIŞ varsayım düzeltildi: '
                'sayaç ADRES DEĞERİ olarak veri düzlemine giriyor; bölge '
                'okumaları erken evre + yürüyüş-sonu taramalarında '
                '(V448-3, Y433)',
    },
    'yuruyus_dispatch_mimarisi': {
        'olay': 'yürüyüş = komit + sabit-24-handler çözme patlaması',
        'kanit': '79 komitin 78''inde dispatch patlaması TAM +18.496 '
                 'talimat sonra (tek istisna b197 — çıkış yolu) · patlama '
                 'yapısı: ~24 L2 dispatch · ~2.184 talimat · aralık '
                 '46-66 talimat/handler · 78 patlamanın İLK-8 handler '
                 'zinciri BİREBİR AYNI (0x1074e87f→0x10bd3dba→0x10be6537→'
                 '0x10bf5095→…) — stack-VM tur zinciriyle AYNI başlangıç · '
                 'yürüyüş+arabet: 2.632 dispatch · 175 tekil hedef · 5 '
                 'katman geçişi',
        'onem': 'blok-arası işleme = sabit çözme rutini (78 tekrar); '
                'yürüyüş ve stack-VM AYNI hesaplanmış-dispatch altyapısını '
                'paylaşıyor (V448-2)',
    },
    'tur_veri_tabani': {
        'olay': '0x10702ec6 tur tabanı = sabit tablo; imleç geniş yörünge',
        'kanit': "imaj içeriği yüksek-entropi dword'lar (0xefe3cbb0 vb.) · "
                 'tur içinde EDI yörüngesi 0x105535ec-0x10bf953f (geniş '
                 'kod aralığı), EBP imaj 0x10574298-0x1070a401 + yığın '
                 '0x2f70e0-0x2f7110 — ama yörüngeler turdan tura ÖZDEŞ',
        'onem': 'tur sabit hücre kümesi okuyor (adresler sabit), içerik '
                'sayaçla değişiyor (V448-1)',
    },
}

tam = {
    'tur': 'V448',
    'katman1_durum': 'MOB 100,0 · SING 96,0 · GENEL %98,4 (V447)',
    'katman2_degisim': {
        'MOB': '100,0 → 100,0 (korundu)',
        'SING': ('96,0 → 96,5 (+0,5 — iki-düzlemli tur yapısı + DEREF '
                 'yalanlaması + yürüyüş dispatch mimarisi)'),
        'GENEL': '98,4 → %98,6',
    },
    'seriler': {
        'yasa': '197/197', 'denklem': '117/117', 'zincir': '90/90',
        'a_cizelge': '65/65',
        'tur_yapisi': '126 tur · 33.488 talimat · %83,6 sabit + veri düzlemi',
        'yuruyus_patlama': '78/78 patlama (ilk-8 birebir) · +18.496 hizası',
    },
    'canli': {
        'sing_shard0': '386+/1303 birim · hit 0 · sürüyor',
        'indirme': '27. tur sürüyor (deneme 3+; 429 deseni)',
    },
    'kalan_basliklar': [
        'SING hedef k isabeti — kampanya ~%30',
        'orijinal dosya indirmesi — 429 sürüyor',
        'geniş-pencere tur-okuma testi (v448s2 — sürüyor): turların imaj '
        'okuma bölgesi nerede? (erken tarama + yürüyüş-sonu taramasının '
        'kapsamı)',
        'tur veri düzleminin hedefi: sayaç t''nin digest''e nasıl '
        'katkısı birikiyor (bellek yazımları tur bazında)',
    ],
    'v449_onerisi': [
        'v448s2 geniş-pencere sonucu: tur-okuma bölgesinin tam kapsamı + '
        'okuma hacmi tur başına; erken-evre tam taramanın bölge sınırı '
        '(pencereyi büyüt: tüm .text);',
        'tur veri çıkışı: tur başına bellek YAZIMLARI (yazma olayları '
        'tur pencerelerinde) — digest birikim hücresi kimliği;',
        'yürüyüş-sonu 1B/4B tarama zincirinin tam uzunluğu ve okuduğu '
        'bölge (b197 sonrası 120,52M) — bölge-sonu geçişinin veri kaynağı;',
        'seans kapanışı: V446+V447+V448+V449 dört-tur özeti.',
    ],
}

json.dump(bulgular, open(f'{D}/v448_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tam, open(f'{D}/v448_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('MOB 100,0 · SING 96,0→96,5 · GENEL 98,4→98,6')
