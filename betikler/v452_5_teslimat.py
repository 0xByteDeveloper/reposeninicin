#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V452-5: TESLİMAT — kritik bulgular + tamamlanma analizi JSON'ları."""
import json
import time

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'
now = time.strftime('%Y-%m-%d %H:%M:%S')

kritik = {
    "tur": "V452",
    "zaman": now,
    "sembolik_yeniden_oynatma_sapma_0": {
        "olay": "126 turun char[t] üretimi BAĞIMSIZ uygulamada yeniden oynatıldı — "
                "126/126 doğru, sapma 0, mesaj harfi harfine özdeş",
        "kanit": "L4: char[t] = slot_icerigi(0x2f705c + ALU(img_t, bl_t)) → üretilen "
                 "mesaj == 'File corrupted! This program has been manipulated and "
                 "maybe\\nit's infected by a Virus or cracked. This file won't work "
                 "anymore.' (126 karakter, 59. pozisyon 0x0A dahil) · mesaj_ozdes=True",
        "onem": "V452'nin ana hedefi gerçekleşti: tablo + indeks + sahneleme zinciri "
                "artık yalnızca DOĞRULANMIŞ değil, YENİDEN ÜRETİLMİŞ — mekanizma "
                "semantik olarak kapalı (anlaşılması tamam)"
    },
    "indeks_sabitlik_teoremi": {
        "olay": "indeks = ALU(img, bl) = 12 — 126/126 tur; TÜM girdiler sabit: "
                "img=0x99 (tekil), bl@movzx=0xc0 (tekil), EDI@movzx=0x10607b5f (tekil)",
        "kanit": "img/bl/EDI dağılımları 126 turda tekil değer · ALU(0x99,0xc0)=12 "
                 "yeniden-hesap 126/126 · iz-EAX=12 126/126 · slot=ESP+EAX=0x2f7068 "
                 "126/126 (ESP=0x2f705c tekil)",
        "onem": "V451 hipotezi ('indeks sabit, tablo değişken') TEOREM seviyesine "
                "çıktı: 27 talimatlık ALU zinciri (ret→movzx→…→mov edx,[esp+eax]) "
                "SABİT-12 HESAPLAYICI — indeks tiyatrosu; t-bilgisi YALNIZ tablo "
                "içeriğinden (veri düzlemi) akıyor"
    },
    "tablo_doldurma_envanteri": {
        "olay": "slot 0x2f7068 tur başına 11 yazım — offset/eip/boyut profili 126 "
                "turda özdeş; karakter slota İKİ kez yazılıyor",
        "kanit": "+6287 (0x106d002d, 4B) değer==char 126/126 · +21551 (0x106e6cc7, "
                 "4B) değer==char 126/126 (doldurucu — okumaya 1961 insn önce) · "
                 "diğer 9 yazım ara-değerler",
        "onem": "tablo-doldurma tur envanteri tamamlandı: hangi hücreye hangi round "
                "hangi değer — 11×126 = 1.386 yazımın tam haritası"
    },
    "karakter_roleli_6_nokta": {
        "olay": "char[t] veri-düzlemi rölesi 6 kontrol noktasında 126/126 birebir",
        "kanit": "+5901 ilk-giriş 0x2f7108 (0x1074e857, u16) → +6287 slot-yazım #1 → "
                 "+21551 doldurucu → +22034 sahneleme 0x2f7102 (0x10593048, u16) → "
                 "+22702 UTF-16 0x2f711c+2t (0x10789d5a) → +23512 üretim okuması "
                 "(0x1061a460) — hepsi değer==char 126/126",
        "onem": "boru hattı offset/addr/eip profili turlar arası ÖZDEŞ — deterministik "
                "röle; 42 turun 'farklı yolu' üretime değil gezinme düzenine aitmiş: "
                "üretim okuması 126/126 TEK noktada"
    },
    "olay_iz_isn_hizalamasi": {
        "olay": "olay günlüğü insn sayacı = iz insn sayacı + 1 (erişim sonrası kayıt)",
        "kanit": "okuma olayı insn 123288316 ↔ iz satırı 123288315 (eip 0x1061a460); "
                 "ret olayı 123288290 ↔ iz 123288289; doldurucu yazım 123286355 ↔ iz "
                 "123286354 (0x106e6cc7) — üç bağımsız noktada tutarlı",
        "onem": "olay↔iz birleştirmesi insn eşitliğiyle DEĞİL EIP kimliğiyle yapılır "
                "(Y442); +1 kuralı bilinmeden pencere kayması sessiz hata üretir"
    },
    "uretim_okumasi_126": {
        "olay": "üretim okuması (mov edx,[esp+eax] @ 0x1061a460) 126/126 turda aynı "
                "tur-içi konumda (+23512), aynı slotu (0x2f7068) okuyor",
        "kanit": "V452-1: 0x1061a460 okuma olaylarından değer==mesaj[t] olanlar 126 "
                 "turda tekil · offset dağılımı {23512: 126}",
        "onem": "V450/V451'in 83+1 üretim yolu ayrımı kapanışa uğladı: OKUMA tek ve "
                "evrensel; turlar arası fark OKUMA SONRASI sahnede (0x2f70f4 parkı "
                "V451'de izlenen) değil üretim öncesi doldurmadadır"
    },
    "yontem": "tek geçişli iz-çekirdek çıkarımı (25 sn) + kendini-doğrulayan aday "
              "taraması (Y443) + 6-nokta röle denetimi + bağımsız yeniden-oynatma"
}

tamamlanma = {
    "tur": "V452",
    "katman1_durum": "MOB 100,0 · SING 98,5 · GENEL %99,0 (V451)",
    "katman2_degisim": {
        "MOB": "100,0 → 100,0 (korundu)",
        "SING": "98,5 → 99,0 (+0,5 — sembolik yeniden-oynatma sapma 0 + indeks "
                "sabitlik teoremi + röle 6×126/126)",
        "GENEL": "99,0 → %99,1"
    },
    "seriler": {
        "yasa": "197/197", "denklem": "117/117", "zincir": "90/90",
        "a_cizelge": "65/65",
        "uretim_okumalari": "126/126 (tek nokta +23512 · slot 0x2f7068 · indeks 12)",
        "role_kontrol_noktalari": "6 × 126/126 (+5901/+6287/+21551/+22034/+22702/+23512)",
        "tablo_envanteri": "11 yazım/tur × 126 tur = 1.386 yazım profilli",
        "indeks_alu": "ALU(0x99, 0xc0) = 12 · yeniden-hesap 126/126",
        "mesaj_yeniden_uretim": "126/126 karakter · sapma 0 · metin özdeş"
    },
    "canli": {
        "sing_shard0": "ckpt 387 kayıttan sürdürülecek (sandbox dönüşümü sonrası "
                       "yeniden başlatma gerekli)",
        "indirme": "28. tur düzeni — yeniden başlatılacak"
    },
    "kalan_basliklar": [
        "char DEĞERİNİN KÖKENİ: +5901 yazısının (0x1074e857) yazmaç kaynağı — "
        "değer hesaplaması zincirinin izlenmesi (V453 ana hedefi)",
        "anahtar çizelgesi bl osilasyonu: xor bl,al (c0→cc) tur içinde geri "
        "alınıyor — EBX düşük-bayt yörüngesinin tam çevrimi",
        "Y-tablosu b198-b419 girişleri (ikinci bölge koşulu)",
        "verdikt anahtar soyu (21.304 tekil değer)",
        "handler gövde semantiği (105+113)"
    ],
    "v453_onerisi": [
        "char değeri kökeni: +5901 penceresinin izlenmesi + değer doğuş talimatının "
        "çözümlenmesi (t-kanalın hesaplama düzlemine girişi);",
        "EBX bl-yörünge çevrimi (c0→cc→c0 geri alma noktası);",
        "SING shard-0 akışının yeniden başlatılması; indirme turları."
    ]
}

json.dump(kritik, open(f'{D}/v452_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tamamlanma, open(f'{D}/v452_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('v452_kritik_bulgular.json + v452_tamamlanma_analizi.json yazıldı')
