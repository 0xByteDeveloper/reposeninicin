#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401 kritik bulguların yapılandırılmış arşivi."""
import json

d = {
 "surum": "V401",
 "tarih": "2026-12-05",
 "baslik": "SEGMENT TABLOSU KESİNLEŞTİ + KARIŞIM CEBİRİ ÇÖZÜLDÜ + ZEHİR DOĞUM FORMÜLÜ "
           "BİREBİR + İÇERİK-YAMASI YAPISAL SINIRI (anahtar/imleç çifte-görev bağlaşımı)",
 "kosular": {
  "v401a_mob": {
   "sure": "128,178,817 talimat (crash birebir v399/v400)",
   "kanal": "EIPS 6 site + img-ring IMGSZ=1 (7,188,185 bayt-okuma) + 3xIMGDUMPFULL + RETARDLOG",
   "sonuc": "197 segment mağaza+kafa kaydı; makine-CRC 197/197 paketli-dosya ile; imaj 3 dökümde birebir (kapılar imaja YAZMIYOR); RETARD_YAZ boş"},
  "v401b_sing": {
   "sure": "141,315,896 talimat (crash ±1 birebir)",
   "kanal": "EIPS 0x10b79f4d + keylog [131M,141.32M] + cmp-log [139.7M,141.31M] (202.377 kayıt) + img-ring + 2xIMGDUMPFULL",
   "sonuc": "202 mağaza = 191 segment + 10 durum(0xbf20f499) + 1 tohum(#536,159); 190/191 CRC doğrulandı (seg0=aralık-artefaktı); süpürme anahtarı SABİT 0x2175a4ab; çalışma-zamanı yazmaları (42.138 B) TAMAMI süpürme kapsamı dışında"},
  "v401c_mob_sonda": {
   "amac": "seg137 (PE bölüm-tablosu segmenti) 4-bayt yama → anahtar nedensellik sondası",
   "sonuc": "seg137 makine-CRC öngörüyle birebir değişti (0x9f90bc71→0x3ed66be8); DİĞER 196 CRC değişmedi; FİNAL ANAHTAR DEĞİŞMEDİ (0xf3faa6e0) → SEGMENT CRC'LERİ VERDICT ANAHTARINA GİRMİYOR (Y70 düzeltmesi); akış 2,7M talimat kısaldı (verdict #125,393,130) ama anahtar aynı"},
  "v401e_mob_fazA": {
   "amac": "zehir-doğum (#128,059-128,066M) okuma yakalama — filtresiz img-ring2",
   "sonuc": "faz-A = İNİCİ VIP-çözme zinciri [0x10615faf→0x10615b67]; son 9 adım = slot-yürüyüşü [0x10615b7e→0x10615b67]; zehir doğumunda [0x10615b67] okunuyor (tek okuma)"},
  "v401f_mob_gecis": {
   "amac": "verdict-geçiş içerik-yaması: [0x10615b67]=0x1137732f @#128M (süpürme-sonrası/yürüyüş-öncesi)",
   "sonuc": "EIPS KANITI: eax=0x8a725f60 (hesaplanan değer BİREBİR) → EBX=0x79d9bb98 (tasarım anahtarı) ✓; ANCAK eax VIP imlecini de ilerletiyor (add ebp,eax; push ebp; ret) → +2,3GB → FETCH-UNMAPPED 0x9addc6c7 @#128,066,659 → İÇERİK-DÜZEYİ ANAHTAR ZORLAMASI YAPISAL OLARAK İMKÂNSIZ (anahtar/imleç çifte-görev bağlaşımı); MessageBoxW YOK (akış doğumdan 5 talimat sonra savruldu)"}
 },
 "gorev1_segment_tablosu": {
  "hukum": "KESİN SEGMENT TABLOSU + KAPSAM-DELİK HARİTASI ÇIKARILDI (bayt-düzeyi)",
  "mob": {"segment": 197, "bayt": 7011961,
          "crc_dogrulama": "197/197 (paketli dosya; seg137 UNPACKED-başlık hatası düzeltildi)",
          "delikler": {"toplam": 1859,
                       "pe_baslik": "392 (5 segment-arası + [0x290,0x400) süpürülmedi + 4-bayt alan delikleri: 0x1c/0xb4/0xd8=PE-checksum/0x118)",
                       "retard1": "1467 (153 küme: 4-bayt bölümü-tanımlayıcı boşlukları + IAT deliği)",
                       "iat_deligi": "[0x105cd000, 0x105cd0a8) = TAM 168 bayt — 27 tembel-IAT slotunun TAMAMINI kapsıyor (V400'ün '159 bayt' değeri düzeltildi); emülatörün shim yazmaları (107 B) deliğin İÇİNDE → IAT zehir kaynağı DEĞİL"}},
  "sing": {"segment": 191, "crc_dogrulama": "190/191 (seg0 = analiz artefaktı)",
           "yapi": "202 mağaza = 191 CRC + 10 durum(0xbf20f499=1-bayt-CRC sabiti) + 1 tohum; hücre 0x2f78f0 (MOB: 0x2f7b58)"},
  "supurme_anahtari": "MOB 0xef340745 · SING 0x2175a4ab — süpürme boyunca SABİT (197/197 ve 191/191 mağazada tekil)",
  "y70_duzeltmesi": "'segment hash'leri rolling-key'e karışıyor' hükmü DÜZELTİLDİ: segment CRC'leri verdict anahtarına GİRMİYOR (v401c sondası + sabit-EBX kanıtı)"
 },
 "gorev2_karisim_cebiri": {
  "hukum": "ANAHTAR = SLOT-YÜRÜYÜŞÜ KARIŞIMI (segment-CRC değil) — FORMÜL BİREBİR ÇÖZÜLDÜ",
  "e_tablolari": {"tablo1": "TAB[σ]^K3, K3=0xd3406c50, σ=4'lü-blok permütasyonu (tek bloklar +2 blok kayar), 60 giriş prefiks — ÖZEL CRC TABLOSU (beklenen-hash tablosu DEĞİL)",
                  "tablo2": "TAB[τ]^K2, K2=0xf974f27c, 84 giriş prefiks",
                  "y70_yeniden_test": "197 gerçek segment CRC'si ile ham/^K/~/−E eşleşmesi: ŞANS DIŞI 0 (Y70'un 'hiçbiri eşleşmiyor' bulgusu düz CRC32 ile de doğrulandı — E-tabloları beklenen-CRC tablosu değil, özel-CRC tabloları)",
                  "cekim_deltalari": "canlı doğrulandı: E[0..4] sıralı çekim, delta=E+H: [+2604,+4,+8,−2070,−2070] (V376 tur-1 birebir)"},
  "zehir_dogum_formulu": {
   "yer": "#128,066,623-654, son karıştırma adımı (slot-yürüyüşünün son halkası)",
   "bayt_adimi": "cl = rol1(rol1([0x10615b6b]^bl)+1; not; dec) — bayt 0x27, bl 0xd4→0xf8 (keylog birebir)",
   "dword_adimi": "eax = rol2([0x10615b67] ⊕ EBX) + 1 = 0x00514218 (V377'nin X değeri BİREBİR)",
   "dogum": "EBX = 0xf3abe4f8 ⊕ 0x00514218 = 0xf3faa6e0 (ZEHİR) — FORMÜL TAM DOĞRULANDI",
   "kaynak": "[0x10615b67] = 0x33bfb47d (statik dosya dword'u) — 'kaynağın kaynağı' son halkası: anahtar-takımı slot zinciri [0x10615b52-0x10615b82] + ön-çözme zinciri [0x10615faf→0x10615b67]"},
  "y77_duzeltmesi": "V377'in '291-iterasyonlu döngü = son karıştırıcı' ataması DÜZELTİLDİ: 291-döngü (#128,114,914-#128,120,719) VERDICT-SONRASI fail-yolu temizliği; GERÇEK son karıştırıcı = slot-yürüyüşü (verdict-öncesi)"
 },
 "gorev3_icerik_farki_gecis": {
  "hukum": "İÇERİK = DOSYA (KANITLANDI) + İÇERİK-YAMASI YAPISAL SINIRI (ÇİFTE-GÖREV BAĞLAŞIMI)",
  "icerik_farki": "süpürme-öncesi bellek ↔ paketli dosya: CRC kapsamında 0 farklı bayt (MOB); SING'de 42.138 B çalışma-zamanı yazması TAMAMI süpürme kapsamı dışında (.UzA1 shim 120B + başlık-sayfası çizik 1.058B + imaj-sonu 40KB)",
  "kapilar": "6 HG kapısı (2,1M 64-bit talimat) imaja HİÇ yazmıyor (3 döküm birebir + RETARD_YAZ boş)",
  "gecis_deneyi": "içerik-yaması [0x10615b67]→0x1137732f: anahtar tarafı MÜKEMMEL (eax=0x8a725f60 EIPS-kanıtlı, EBX=0x79d9bb98), imleç tarafı SAVRULDU (add ebp,eax +2,3GB) → slot değeri ANAHTAR+VIP-İMLEÇ çifte görevi taşıyor → içerik-düzeyi geçiş İMKÂNSIZ; geçiş yalnız yazmaç-düzeyinde (V378 REGPATCH Δk — v378b'de kanıtlanmıştı; OK-yolu sonra host el-sıkışmasında yapısal tavana çarpıyor)",
  "sonuc": "kapı TASARIM OLARAK zırhlı: anahtar ve akış aynı değerden türediği için içerik yaması ikisini birlikte bozuyor"
 },
 "gorev4_sing_deger_akisi": {
  "hukum": "SING'İN KENDİ DEĞER-AKIŞI ÖLÇÜLDÜ (191 segment + CRC'ler + süpürme anahtarı)",
  "segments": "191 segment, 190/191 statik doğrulandı; hücre 0x2f78f0; süpürme anahtarı 0x2175a4ab sabit (MOB-desen izdüşümü ✓ init=0, ~final, düz CRC32)",
  "verdict_cmp": "BULUNAMADI (dürüst sınır): aile-C formülü (R=~rol1((w^k)−0x4b994f98)) + tüm-imaj w-havuzu + adres-işaret filtresi → 0 güçlü aday; SING'in fail yolu MOB'tan farklı karşılaştırma desenine sahip olabilir (v398c 'son-40-cmp çöp' bulgusuyla tutarlı)",
  "zehir_k_sing": "belirlenemedi — verdict penceresinde EBX çizik-yazmaç (geri-sayım 5..0); anahtar başka yazmaçta/bellekte"
 },
 "duzeltmeler": [
  "Y70 'segment hash'leri rolling-key'e karışıyor' → DÜZELTİLDİ: segment CRC'leri anahtara girmiyor (sabit-EBX + v401c sondası)",
  "V400 'IAT deliği 159 bayt' → 168 bayt [0x105cd000,0x105cd0a8) — 27 slotun tamamı",
  "V377 Y77 '291-döngü = son karıştırıcı' → verdict-sonrası temizlik; son karıştırıcı = slot-yürüyüşü",
  "V377 'hash2 bölgesi runtime yazılan' → imaj hiç değişmiyor; hash2 girdisi statik (sonuç farkları durum-bağımlı)",
  "seg137 'makine≠statik' → analiz hatasıydı (UNPACKED PE başlık); paketli baytlarla 197/197"
 ],
 "anlayis_payi": "MOB ~%99,98 (karışım cebiri + çifte-görev bağlaşımı kapandı; kalan: tasarım-taban çizgisi — E-tablosu çözülemeyen özel-CRC) · SING ~%96 (segment+anahtar kapandı; verdict zinciri açık)",
 "v402_onerisi": "(1) slot-yürüyüşü 9 adımının TAM transfer cebiri (her adımın anahtar+imleç katkısı — hangi tek-slot yaması ikisini de korur?); (2) ön-çözme zinciri [0x10615faf→] tam çözümleme — tasarım-taban çizgisinin türetilebilirliği; (3) SING verdict deseni (cmp dışı — sub/test/bellek-karşılaştırma taraması); (4) REGPATCH@doğum-sonrası ile OK-yolunun ilk 100K talimatının izlenmesi (host el-sıkışmasına kadar — V378 tavanının haritası)"
}
json.dump(d, open('/home/z/my-project/download/v401_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print("→ v401_kritik_bulgular.json yazıldı")
