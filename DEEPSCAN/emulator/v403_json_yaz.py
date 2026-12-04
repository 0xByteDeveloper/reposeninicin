#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403 JSON — kritik bulgular (makine-okunur). Sonuçlar koşular bitince
güncellenir; bu ilk taslak statik bulguları kapsar."""
import json

BULGULAR = {
 'tur': 'V403',
 'tarih': '5 Aralık 2026',
 'onceki': 'V402 (commit 6ca16cf)',
 'gorevler': {
  'gorev1_delta_k_girisi': {
   'ebx_yanilsama_duzeltmesi': 'süpürme-sonu→zincir-başı arasında EBX 181.477 kez değişir (çoğu çizik); anahtar soyu zincir-başından önce YENİDEN doğar',
   'mob_tohum': {'deger': '0x10615fe0', 'an': 128056235, 'yazici': '0x10bb2276',
                 'talimat': 'mov ebx,esi (ADRES-tohum, iş-listesi okuması 0x10732c2a mov esi,edx)'},
   'mob_tohum_hesabi': {'formul': '[0x106d4d51] + 0xc69fde07',
                        'imaj_okumasi': '0x49c181d9 = [0x106d4d51] (tek okuma, işaretçi iş-listesinden)',
                        'akumulator': '0xc69fde07 = pipe(imaj_okuması ⊕ yürüyüş-anahtarı)',
                        'adres': '#128,055,310 add ecx,edx → #128,055,312 iş-listesine yazma'},
   'sing_tohum': {'deger': '0x1070e1ff', 'an': 141198249, 'yazici': '0x10babed6',
                  'talimat': 'mov ebx,esi'},
   'sing_tohum_hesabi': {'formul': '[0x1072d428] + 0x01f9bee7',
                         'imaj_okumasi': '0x0e772318 = [0x1072d428]',
                         'adres': '#141,197,206 add edx,ecx'},
   'hukum': "verdict anahtarı = F(dosya baytları) — tohumdan verdict'e kadar soy YALNIZ imaj okumaları + yazmaç dönüşümleri (mekanizma düzeyi); Δk DOSYADA pişmiş (çevresel/öncül-yürüyüş alternatifleri kapanıyor — fark-koşularıyla mühürlenecek)",
  },
  'gorev2_sing_kdesign': {
   'boru_tersinirliği': 'δ = rol24((((w⊕EBX)+0x3e3939ae)⊕0x1c005f1f)+0x69c66569) her yönde doğrulandı',
   'gomulu_sabit': 'YOK — verdict borusunda tasarım ara-değeri kontrolü yok (ara-değer 0xedde4997 doğal)',
   'host_vip_hipotezi': {'hedef': '0x042bb869', 'delta': '0xf3d98eb0',
                          'ebx_req': '0x0702c7c1', 'dk_sing': '0x862a063d'},
   'bilinen_sabit_taraması': 'host-bölgesi [0x0400000,0x0800000) taraması: EBX_req bilinen sabit/keylog-gözlenen değerlerle eşleşme şans-düzeyi (16/4M beklenti, 16 bulundu); tam-ASCII EBX_req: 0',
   'imaj_ici_evren': '104 tekil REGRING inişi tarandı — hepsi fail-yolu; OK inişi hiç yürütülmedi (gözlenemez)',
   'sing_w_slot_dosya_birebir': '[0x1070ec39] dosya=çalışma-zamanı=0x328c1d26 ✓',
   'v403s_kosu': 'ÖNGÖRÜ BİREBİR DOĞRULANDI: REGPATCH EBX:0x862a063d@141307690 (keylog 0x8128c1fc→0x0702c7c1) → FETCH-UNMAPPED 0x042bb869 @#141,307,707 (adres+talimat-no tam isabet); NtRaiseHardError 0',
   'hukum': "k_design_sing dosyadan türetilemez (gömülü sabit yok); OK-hedef hipotezleri listelendi; en yapısal aday aynı-istemci host-VIP — v403s koşusuyla öngörü-doğrulama yapılır"
  },
  'gorev3_cevre_hipotezi': {
   'kanal_kapama': {
    'gmfnw_tampon_icerigi': 'OKUNUYOR ama anahtara GİRMEZ — word-okuma döngüsü #127,916,482+ (yol UTF-16 VM yığına kopyalanır, ~13.6K talimat işleme) — v403b fark-koşusu: keylog 185.488/185.488 BİREBİR, #127,930,085’ten sonra tam yakınsama, verdict/olay aynı',
    'stack_rd_duzeltmesi': 'İLK ANALİZ YANLIŞTI: stack_rd kanalı yalnız 4-bayt okuma logluyordu — word-okuma döngüsü görünmezdi; fark-koşusu gerçeği gösterdi (Y218 dersi)',
    'gmfnw_donus_degeri': 'CANLI — GMFNW-2 dönüşü 29 (yol uzunluğu!) #127,477,386’da VM’ye okundu, [ESP+0x34]’e yazıldı',
    'gpws_donus_degeri': 'CANLI — 1 değeri #128,029,240’ta ECX’e okundu',
    'gwoi_donus_degeri': 'CANLI — 1 değeri #128,042,759’da okundu',
    'gwoi_bayrak_tamponu': '4-bayt okuma 0; değerler gerçek-WinSta0 ile aynı (WSF_VISIBLE) — atıf',
   },
   'fark_kosulari': {
    'v403b_sonuc': 'İÇERİK kanalı ANAHTAR için ölü: keylog 185.488/185.488 BİREBİR; fark penceresi #127,916,483-#127,930,085 (13.602 talimat, word-kopya döngüsü + işleme, yalnız EAX/ECX/EDX); tam yakınsama; verdict 0xf3faa6e0 + olay #128,141,565 aynı',
    'v403c_sonuc': 'UZUNLUK kanalı (GMFNW dönüşü 29→30) da ANAHTAR için ölü: keylog BİREBİR; fark penceresi #127,477,355-#127,484,995 (7.640 talimat); tam yakınsama',
    'v403e_sonuc': 'GPWS TANITICI kanalı (1→0x66) da ölü: keylog BİREBİR; pencere #128,029,202-#128,042,710 (13.508 talimat); tam yakınsama',
    'hukum': 'ÜÇ FARK-KOŞUSU DA NULL — tüketilen tüm çevresel değerler sınırlı pencerelerde işlenir (~7-14K talimat) ve anahtar soyuna HİÇ girmez; GWOI dönüşü gerçek süreçte de 1 (Δ yok) → ÇEVRE-HİPOTEZİ VERDICT ANAHTARI İÇİN ÖLÜ; Δk %100 dosyada pişmiş',
   },
   'v378_duzeltmesi': 'V378’in "API sonuçları anahtara girmiyor" hükmü tamponlar için doğru, dönüş değerleri için eksikti — iki kanal ayrılmalı (Y218)',
  },
  'gorev4_minihost_ttablo': {
   'statik_filtre': {
    'dalga1': '299 boru × 18 kaynak × 3 anahtar-modu × 5 taban ≈ 80K kombinasyon → 219 imaj-içi iniş; site-evreni (2.822) isabeti: 0',
    'dalga2': 'yeni kaynaklar (yukarı akış [ESI+4k] dosyadan, iş-listesi [EDI+k], yığın [ESP+k]) → 435 iniş; 2 zayıf isabet (★1, şans-düzeyi)',
    'hukum': 'host devamı DLL boru-cebiriyle (kaynak⊕anahtar → boru → taban+) İFADE EDİLEMEZ — v388’in 4-hipotez-elemesinin 20x genişletilmiş doğrulaması',
   },
   'is_listesi_isaretcileri': {
    'edi_arti_4': '0x106c4817 — hiç yürütülmemiş doğal fonksiyon (push ebp/mov ebp,esp/lea esp-0x104 — 260-bayt çerçeve = GMFNW nSize!), v388’İN 43 SENARYOSUNDA YOK',
    'edi_arti_8': '0x106e4c96 — push 0x6cce46ee/call 0x105590ba — kod-benzeri, hiç yürütülmedi',
    'is_listesi_yapisi': '[EDI]=hash2 · [EDI+4]=fn-işaretçisi · [EDI+8]=fn-işaretçisi · [EDI+12]=0x10000000 · [EDI+16]=0 · [EDI+20]=0x800c',
    'v403d_kosu': "8 senaryo KOŞULDU — iş-listesi işaretçi fonksiyonları GERÇEK BÜYÜK kod yolları: 0x106c4817 6.175 tekil EIP yürüttü (v388'in tipik 2-38 EIP'sinden 200× büyük!), 0x106e4c96 4.342-9.565 EIP; ancak çözümleme olayı 0 (isim/modül/API) — hesap-yalnız; T-tablo zayıf isabetleri 10-34 talimatta çöktü (statik hüküm doğrulandı)",
   },
  },
 },
 'duzeltmeler': [
  'V402 çerçevesi "Δk zincir-öncesi evrimle girer (süpürme-anahtarından)" — YANLIŞ: zincir anahtarı kendi kendine tohumlanır (adres-tohum); süpürme anahtarı zincire AKMAZ; Δk dosyadan gelir',
  'V378 "API sonuçları anahtara girmiyor" — tamponlar için doğru, DÖNÜŞ DEĞERLERİ için eksik: 29/1/1 VM akışına okundu (uzunluk-kanalı canlı)',
  'BU TURUN KENDİ HATASI: "GMFNW tamponu HİÇ okunmadı" iddiası — stack_rd kanalı yalnız 4-bayt okuma logluyordu; word-okuma döngüsü (#127,916,482) görünmezdi. v403b fark-koşusu düzeltti: içerik okunuyor-işleniyor ama anahtara girmiyor. Kanal formatını kod-kaynağından doğrulamadan analiz yapma (Y218)',
  'Yerel ayrıştırma hataları: son_okuma değer/eip dizin karışması (iki kez zıt sonuca götürdü) ve SING PE eşlemesi (.retard1 tabanı yanlış uygulanmıştı; .UzA2 doğru)',
 ],
 'anlayis_payi': {'MOB': '~%99,99+ (verdict anahtarı = F(dosya): mekanizma + DÖRT fark-koşusu null ile mühürlü; kalan: çatlak-yerelleştirme — orijinal dosya gerektirir)',
                  'SING': '~%98+ (boru tersinir + host-VIP hipotezi Δk_sing=0x862a063d arşivli; kalan: k_design hedef kanıtı — host kodu gerektirir)'},
 'kosular': ['v403a (baz — REGRING 700.001 + geniş keylog 185.488 + iş-listesi EIPS; v400b ile keylog BİREBİR = determinizm)',
             'v403b (içerik-testi — NULL)', 'v403c (uzunluk-testi — NULL)', 'v403e (GPWS tanıtıcı-testi — NULL)',
             'v403d (mini-host 8 senaryo — iş-listesi işaretçileri 6.175 EIP yürüttü, çözümleme 0)',
             'v403s (SING host-VIP — öngörü BİREBİR: FETCH-UNMAPPED 0x042bb869 @#141,307,707)'],
 'yontemler': 'Y216-Y220',
}

json.dump(BULGULAR, open('/home/z/my-project/download/v403_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('v403_kritik_bulgular.json yazıldı (ara sürüm)')
