#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-5 — TESLİMAT JSON'ları (kritik bulgular + görev çıktıları)"""
import json
import os

DL = '/home/z/my-project/download'
W = '/home/z/my-project/work/v392'

kb = {
 "surum": "V410",
 "tarih": "2026-12-05",
 "kosular": {
  "v410k1": "MOB süpürme-sonrası: bütçe 120M · IZP [112.8M-114M] (tetik 0 — pencere bölge-geçisi kaçırdı) · SNAP 112.8M+200k (36 kare) · CRCWRITE (193 yazım!)",
  "v410k2": "MOB 62.6M boşluk sondası: bütçe 45M (boşluk ortasında son) · RINGEIP halkası #44.6M-45M = boşluğun kimliği · IZP [29.31M-29.6M] (tetik 0) · SNAP 29.3M+500k",
  "v410k3": "MOB süpürme-sonu avcısı: bütçe 128.1M · CRCWRITE 197 yazım (son #120,489,889; sonra 7.6M talimat sıfır) · RINGEIP = süpürme-sonrası kod kimliği · SNAP 119.9M+"
 },
 "ana_bulgular": {
  "B1_sweep_197_bolge": {
   "ozet": "V408/V409'un '161 CRC bölgesi' BÜTÇE ARTEFAKTIYDI: v410k1 (120M) 193, v410k3 (128.1M) 197 yazım yakaladı; son yazım #120,489,889 — ardından 7.6M talimatta SIFIR yazım → SÜPÜRME 197 BÖLGEDE BİTER. İlk 161 EAX değeri v408k2/v410k1/v410k3 üç koşuda birebir (determinizm). Tanımlayıcı-akışı [0x106f10dc+) 1.009 B = 201 (bayt,dword) çifti; 197 bölge = 1 (S15 slot-yazımı) + ~196 tanımlayıcı (+5 fazlalık başlık/dolgu adayı)",
   "kanit": "v410k1_crc_write.json (193) + v410k3_crc_write.json (197) + v408k2 (161) çapraz karşılaştırma"
  },
  "B2_62m_bosluk_dev_crc": {
   "ozet": "Yazım#83 (#29,322,267) ile #84 (#91,935,894) arası '62.6M boşluk' = TEK DEV CRC BÖLGESİ: v410k2 halkası (#44.6M-45M) motoru kesintisiz çalışırken yakaladı (0x10721d6d→0x105813c2→0x106141d9); 62.6M talimat / 15 talimat-bayt ≈ 4.17M bayt; EAX @#45M = 0x10878d29 (retard1 içi); sayfa-sayacı 0x1075d000 = 2.58M okuma (#45M'de) — hepsi tutarlı. Kullanıcının 'süpürme ≈#42M biter' önermesi düzeltildi: gerçek son #120.49M",
   "kanit": "v410k2_olay_ring.txt (motor döngüsü) + v410k2_sayfa_okuma.json + koşu-sonu yazmaçları"
  },
  "B3_sonrasi_coklu_motor": {
   "ozet": "SÜPÜRME-SONRASI (#120.5M+) FAZI = ÇOKLU-MOTOR BÜTÜNLÜK KASKADI: (a) IAT okuma patlamaları — #110.16M (24 ardışık IAT slotu), #120.55M (LoadLibraryA slotu 0x105cd070), #127.48M, #128.03M; (b) MOTOR-2: tablo 0x10780a9c · maske 0x3c791347 · okuyucu 0x10b77b24/0x10758680; (c) MOTOR-3 (baskın döngü, #128M'de 1.653 tur): tablo 0x10572628 · maske 0x6426319e · veri [ecx] ileri-yürüyen · eax geri-sayaç. ÜÇ MOTOR da AYNI master tablo (S[0] yasası: tablo[0]=maske birebir doğrulandı) — motor-2 = master⊕0x3c791347, motor-3 = master⊕0x6426319e (tablo1⊕tablo3 = 0x47a47f44 sabit tüm girdilerde)",
   "kanit": "v410k3_olay_ring.txt EIP dağılımı + statik tablo karşılaştırmaları (üç tablo da dosyadan çözüldü)"
  },
  "B4_lehce_bagimsiz_gramer": {
   "ozet": "YAZMAÇ-ROL DÖNÜŞÜMÜ keşfi: S0/S5 lehçesinde EBP=AKIŞ işaretçisi (bayt +1 / dword +4), ESI=çerçeve, ECX=değer, EDI=zincir-düğüm; S14'te EDI=akış, ESI=akümülatör; ana lehçede EBP=çerçeve, ESI=zincir. Genel gramer: `xor ebx,REG` ANAHTAR-GÜNCELLEMESi = çözülmüş değerin evrensel taşıyıcısı (17 formül ailesinin tamamında ortak). Sonuç: 1.475 adım (V409: 1.103) — S0 (69), S5 (76), S14 (64), S3 (64/29), S8 (40/22) KURTARILDI; doğrulama: ana lehçe 15/16 segment birebir (S2/S4: 63=harita, V409 61 eksikti)",
   "kanit": "v410_1e_tam_program.json + v410_1f_etki_matrisi_tam.json; S0 dökümü #400,012-400,057 elle okundu"
  },
  "B5_s2_esitligi_yalanci": {
   "ozet": "V409'un 'S2==S4 (farklı adreste aynı program)' iddiası ÇÜRÜTÜLDÜ: statik gövdeler 315 baytın 302'si farklı; dec_bayt dizileri 0/61 eşit; slot-hedef dizileri farklı; esi_delta işaret-yapısı 32/61. Doğru yasa: S1a/S1b, S6a/S6b, S12a/S12b (aynı adresten çift-geçiş) = aynı çözüm-akışı + aynı slot-dizisi + FARKLI değerler → 'AYNI PROGRAM, FARKLI VERİ' şablon yasası (çerçeve verisi geçişler arası değişiyor)",
   "kanit": "PE-düzeltmeli bayt karşılaştırması + dec_bayt/slot/esi_delta üçlü testi (v410_1f)"
  },
  "B6_is_anlamlari_cagrı_cercevesi": {
   "ozet": "13 alt-programın İŞİ = ÇAĞRI-ÇERÇEVESİ KURMA (16-slot argüman alanı [esp+0..0x40]): protokol sabitleri (0x200800a/0x3008016/0x6008030) + yığın tampon işaretçileri (0x2f7fa4/0x2f7fc4) + imaj adresleri + hesaplanan değerler. KANITLI VAKALAR: S13 = CRC-geçit çağrı hazırlığı (slot5+slot0←0x93c=2364=geçit uzunluğu BİREBİR; slot10←0x10000000 BASE; slot15/slot8←0x747efb & slot6←0x10747efb geçit adresi; slot12/13←yığın; geçitten sonra slot15←0x835c2f9b=sonuç); S15 = bölge-1 çağrı hazırlığı (SON adım slot15←0x105d9984=bölge-1 başlangıcı, süpürme başlangıcından 174 talimat önce; slot7←0xba42e463=bölge-1'in HESAPLANACAK CRC'si — hesaplamadan ÖNCE yazılmış = GÖMÜLÜ BEKLENEN-CRC)",
   "kanit": "v410_1d_is_anlamlari.json + v410k1_crc_write.json değer çakışması (0xba42e463 birebir)"
  },
  "B7_sing_slot_haritasi_duzeltildi": {
   "ozet": "V409'un SING slot-rol tablosu HATALIYDI: çıkarıcı her SLOT_YAZ'da indeks=EAX kaydetmiş (indeks yazmacı lehçeye göre değişir) → 3.025/3.725 kayıt çöp indeksliydi. Düzeltilmiş çıkarım: 3.725/3.725 yazım 16-slot alanında; değer sözlüğü MOB'la aynı (0x2×655, 0x6×533, 0x86×309, 0x82×276, 0x2f7fc4×106, 0x200800a×74, 0x1db1×60...). Her slot 181-302 yazım alıyor (MOB 29-108) — SING aynı çağrı-çerçevesi mimarisini 4 kat yoğun kullanıyor",
   "kanit": "v410_3a_sing_program.json (6.406 adım, düzeltilmiş indeks)"
  },
  "B8_sing_tanimlayici_adayi": {
   "ozet": "SING tanımlayıcı-akışı ADAYI bulundu: [0x10ae344f, 0x10ae35d1) = 380 B = 76 (dword,byte) çifti — izde 3 TAM GEÇİŞ (#446k-559k 405 okuma; #895k-899k 135; #1.37M-1.45M 405) 2424-geçidi (#451k) ve 83K-geçit (#535k+) İLE İÇ İÇE. İkinci aday: 0x10603f6a+ (328 çift, 6+ geçiş). SING akış yönü: (dword@A, byte@A+4) AŞAĞI yürüyen — MOB'un (bayt,dword) yukarı-yürüyen düzeninin aynası. Kesin semantik (bölge tanımlayıcısı mı / anahtar çizelgesi mi) V411'e kaldı",
   "kanit": "v409s2_izp_tetik.json geçiş-kümeleme + statik baytlar (rastgele-görünümlü, şifreli)"
  },
  "B9_orijinal_dosya": {
   "ozet": "YENİ KAYNAK: Joe Sandbox analizi 1413717 = metin2-mobware-v3.dll (CF duvarı — insan-oturum hedef listesine eklendi; sandbox raporları SHA256+davranış+örnek erişimi içerir). Yazar '.back' elitepvpers 5149223 sayfa 22/58/88'de yeniden doğrulandı (2024-2025 gönderileri). metin2hub 3096 'MOBWARE UPDATED - ONLY GAMEFORGE' — özellik güncellemeleri (Auto Login, Auto Revive, WaitHack'e Hit Players/Stones + kontrol) — CF duvarı. Tüm indirme kaynakları insan-oturumu gerektiriyor (değişiklik yok)",
   "kanit": "WebSearch/WebFetch dalgaları (joesandbox.com/analysis/1413717, elitepvpers sayfaları, metin2hub 3096)"
  }
 },
 "duzeltmeler": [
  "V408/V409 '161 bölge' → 197 (bütçe artefaktı; son yazım #120,489,889)",
  "V409 'S2==S4 aynı program' → çürütüldü (yalnız uzunluk-sınıfı örtüşmesi)",
  "V409 'S3/S8 slot-yazım YOK' → gramer artefaktı; 22 segmentin TAMAMI slot yazıyor (35/22)",
  "V409 SING slot-rol tablosu → EAX-indeks hatası; 3.725/3.725 düzeltildi",
  "Kullanıcı önermesindeki 'süpürme ≈#42M biter' → gerçek #120.49M; '62.6M boşluk' → dev CRC bölgesi"
 ],
 "determinizm": {
  "ilk161_eax": "v408k2 ↔ v410k1 ↔ v410k3: 161/161 birebir (üç koşu)",
  "crc_yazim_k1_vs_k3": "193 kaydın tamamı birebir (k3 197'ye uzuyor)"
 },
 "yontemler": "Y257-Y262 kataloğa işlendi",
 "anlayis": "MOB ~%99,998+ (süpürme tamamen kapandı: 197 bölge + dev-bölge + 3-motor kaskad; alt-program iş-anlamları çağrı-çerçevesi yasasıyla çözüldü; kalan: motor-2/3'ün bölge listeleri, motor-2/3 sonuç hedefleri, 0x1db0/0x1db1 kimliği) · SING ~%99,3+ (slot haritası düzeltildi + tanımlayıcı adayı; kalan: adayın semantiği, SING bölge listesi, k_design, Δk, orijinal dosya)"
}
os.makedirs(DL, exist_ok=True)
json.dump(kb, open(f'{DL}/v410_kritik_bulgular.json', 'w'), indent=1, ensure_ascii=False)
print('→ v410_kritik_bulgular.json')

# Özet görev çıktıları (büyük dosyalar work/v392'de)
ozet = {
 'gorev1': {
  'etki_matrisi': 'work/v392/v410_1f_etki_matrisi_tam.json (1.475 adım)',
  'is_anlamlari': 'work/v392/v410_1d_is_anlamlari.json',
  'tam_program': 'work/v392/v410_1e_tam_program.json',
  'kanitli_vakalar': {
   'S13': 'CRC-geçit çağrısı: slot5+slot0←0x93c(2364), slot10←BASE, slot6←0x10747efb, sonuç slot15←0x835c2f9b',
   'S15': 'bölge-1 çağrısı: son adım slot15←0x105d9984, beklenen-CRC slot7←0xba42e463 (hesaptan önce)'
  }
 },
 'gorev2': {
  'sweep_sonu': '#120,489,889 (197. yazım) — 128.1M bütçesine kadar 7.6M talimat sıfır yazım',
  'bolge_listesi': 'v410k3_crc_write.json (197 kayıt, EAX uç-işaretçileri)',
  'dev_bolge': '#29.32M-#91.94M = ~4.17M bayt tek-pass CRC (motor-1)',
  'sonrasi_faz': 'IAT patlamaları (#110.16M 24-slot, #120.55M LoadLibraryA, #127.48M, #128.03M) + motor-2 (0x10780a9c/0x3c791347) + motor-3 (0x10572628/0x6426319e, baskın)'
 },
 'gorev3': {
  'sing_slot': '3.725/3.725 düzeltildi — 16 slot, değerler MOB sözlüğü',
  'tanimlayici_aday': '[0x10ae344f,0x10ae35d1) 76 çift × 3 geçiş; ikinci aday 0x10603f6a+',
  'akis_yonu': '(dword,byte) aşağı-yürüyen — MOB aynası'
 },
 'gorev4': {
  'yeni': 'Joe Sandbox 1413717 (metin2-mobware-v3.dll raporu) — insan-oturum hedefi',
  'yazar': '.back — elitepvpers 5149223 s.22/58/88 yeniden doğrulama',
  'ozellik': 'metin2hub 3096: Auto Login, Auto Revive, WaitHack Hit Players/Stones + kontrol',
  'durum': 'tüm indirmeler insan-oturumu gerektiriyor'
 }
}
json.dump(ozet, open(f'{DL}/v410_gorev_ciktilari.json', 'w'), indent=1, ensure_ascii=False)
print('→ v410_gorev_ciktilari.json')

# Süpürme zaman çizelgesi (görev-2 çekirdek veri)
import json as j
cw3 = j.load(open(f'{W}/v410k3_crc_write.json'))
cw1 = j.load(open(f'{W}/v410k1_crc_write.json'))
zaman = {
 'yazimlar': [{'i': i+1, 'insn': r[0], 'crc': r[4], 'eax': r[5]} for i, r in enumerate(cw3)],
 'onemli_noktalar': [
  {'olay': 'süpürme başlangıcı (bölge-1)', 'insn': cw3[0][0]},
  {'olay': '7.9M ara (yazım#71→#72)', 'insn': 18157719},
  {'olay': 'dev-bölge başlangıcı (yazım#83)', 'insn': 29322267},
  {'olay': 'dev-bölge bitişi (yazım#84)', 'insn': 91935894},
  {'olay': 'SÜPÜRME SONU (yazım#197)', 'insn': cw3[-1][0]},
  {'olay': 'IAT LoadLibraryA okuması', 'insn': 120550757},
  {'olay': 'IAT (0x105cd070)', 'insn': 127477172},
  {'olay': 'IAT (0x105cd09c)', 'insn': 128029024}
 ],
 'motorlar': {
  'motor1': {'tablo': '0x1075d7e0', 'maske': '0x23824eda', 'okuyucu': '0x10721d6d', 'rol': '197-bölge süpürmesi'},
  'motor2': {'tablo': '0x10780a9c', 'maske': '0x3c791347', 'okuyucu': '0x10b77b24', 'rol': 'süpürme-sonrası kaskad'},
  'motor3': {'tablo': '0x10572628', 'maske': '0x6426319e', 'okuyucu': '0x105824db', 'rol': 'süpürme-sonrası kaskad (baskın, geri-sayaç)'}
 }
}
j.dump(zaman, open(f'{DL}/v410_supurme_zaman_cizelgesi.json', 'w'), indent=1)
print('→ v410_supurme_zaman_cizelgesi.json (197 yazım)')
