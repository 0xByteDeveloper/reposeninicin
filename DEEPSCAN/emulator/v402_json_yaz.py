#!/usr/bin/env python3
"""V402 kritik bulgular JSON'u — dört görevin kanıtlı sonuçları."""
import json

V = {
 "surum": "V402",
 "tarih": "2026-12-05",
 "baslik": "SLOT-YÜRÜYÜŞÜ TRANSFER CEBİRİ TAM ÇÖZÜLDÜ (anahtar=imleç bağlaşımı 43/43 kanıt) + TEK-SLOT YAMA TEOREMİ (YOK) + SING VERDICT DESENİ BULUNDU (cmp-DIŞI, dispatch-intrinsic; zehir-k_sing=0x8128c1fc) + REGPATCH OK-YOLU TAM HARİTASI (host el-sıkışma tavanı)",
 "kosular": {
  "v402a_mob_teorim": {
   "amac": "orta-zincir dword-slot yaması ile transfer cebiri öngörü-doğrulaması",
   "yama": "[0x10615b7e] = 0x33c6f10e @#128M (orijinal 0x0c37fa7f) → e'=0x00600000 (öngörülen)",
   "sonuc": "crash=FETCH-UNMAPPED 0x111c3f64 @insn 128,066,426 — ÖNGÖRÜ BİREBİR (adres+talimat-no); keylog: operand 0x00600000 birebir (EBX 0xf3d10ef1→0xf3b10ef1), EBP 0x10bc3f64+0x00600000=0x111c3f64; doğum #128,066,654'ten 228 talimat ÖNCE kırıldı → orta-zincir yaması dispatch'i kırıyor (teorem kanıtı)"
  },
  "v402b_sing_verdict": {
   "amac": "SING verdict avı — REGRING (yeni kanal: penceredeki TÜM talimatlar 8 yazmaçla)",
   "kanal": "REGRING [141.10M,141.33M] 215,899 kayıt + ring + keylog + cmp + EIPS 0x1070ddb4",
   "sonuc": "akış v401b ile birebir (olay #141,307,785, crash #141,315,897); 343 dispatch çekirdeği çıkarıldı; verdict bulundu"
  },
  "v402c_mob_okyolu": {
   "amac": "REGPATCH Δk ile OK-yolunun tam haritası (host el-sıkışma tavanı)",
   "konfig": "REGPATCH EBX⊕=0x8a231d78 @#128,066,700 (V378-b kanıtlı zamanlama)",
   "sonuc": "verdict GEÇTİ (EBX=0x79d9bb98 tasarım anahtarı) → dispatch VIP=0x042bb869 (HOST) → crash=FETCH-UNMAPPED 0x042bb869 @insn 128,096,464; OK-yolu: 29,764 talimat, TEK dispatch (verdict), 3,303-iterasyon hash2 CRC (bölge [0x10719ff3,0x1071a666)=1,651 B .retard1, tablo 0x10572628), EBX yalnız 2 değişim (REGPATCH + verdict xor'u), 0 API çağrısı, 0 modül-okuması"
  },
  "v402d_sing_aile": {
   "amac": "SING dispatch cebri öngörü-doğrulama + Δk aile testi",
   "konfig": "REGPATCH EBX⊕=0x8a231d78 (Δk_MOB) @#141,307,690 (bayt-xor sonrası, dword-xor öncesi)",
   "tahmin": "δ'=rol24-boru(w⊕k')=0xb8d58709 → hedef 0xc927b0c2 (eşlenmemiş) @~#141,307,707; NtRaiseHardError tetiklenmez",
   "sonuc": "crash=FETCH-UNMAPPED 0xc927b0c2 @insn 141,307,707 — ÖNGÖRÜ BİREBİR (adres+talimat-no); NtRaiseHardError HİÇ tetiklenmedi → SING dispatch cebiri uçtan-uca kanıtlandı + Δk_sing ≠ Δk_MOB (aile testi NEGATİF — iniş 0xc927b0c2 anlamlı bir OK-hedefi değil)"
  }
 },
 "gorev1_transfer_cebiri": {
  "hukum": "ANAHTAR-İMLEÇ BAĞLAŞIMI TAM KANİTLANDI — TEK-SLOT YAMASI YOK (teorem)",
  "yapi": {
   "yuruyus_handler": "0x106b6767: bayt adımı ([esi-1], bl karışımı, dispatch YOK) + dword adımı ([esi-4]): e=rol2(slot⊕EBX)+1 → EBX⊕=e; EBP+=e; push ebp;ret",
   "ebp_sabit": "her dword adımında EBP=0x106b6767 (handler girişi) → dispatch hedefi = 0x106b6767+e (İÇERİK-ADRESLİ dispatch)",
   "iterasyon_yapisi": "ön-çözme zinciri 7 iterasyon: herbiri ~64 EBX-xor'u (11 akış-dword dispatch'i + ~16 bayt adımı + ~33 iş-listesi/hesaplanmış xor) — herbiri AYNI operandla dispatch ediyor",
   "baglasim_kaniti": "son iterasyonda 43/43 dispatch inişi = EBP+operand birebir (ring gerçekliği vs keylog modeli)"
  },
  "teorem": {
   "soru": "anahtar+imleç ikilisini birlikte koruyan tek-slot yaması var mı?",
   "cevap": "HAYIR — üç kanalla kapalı:",
   "kanal_1_bayt_slot": "[0x10615b6b] 256 değer numaralandırıldı: TASARIM anahtarına (0x79d9bb98) ulaşan yama 0/256; doğal hedefi (0x10bca97f) koruyan tek yama orijinal değer (0x27)",
   "kanal_2_dword_slot": "[0x10615b67] (doğum): tasarımı zorlayan tek değer 0x1137732f → e'=0x8a725f60 → hedef 0x9addc6c7 EŞLENMEMİŞ (v401f koşu kanıtı)",
   "kanal_3_dogum_denklemi": "EBX⊕(rol2(slot⊕EBX)+1)=tasarım denkleminin TÜM çözümleri O(1) bit-dilim çözücüyle (4 durum, 20,000 brute-force çapraz doğrulama, 0 kaçırma): TEK çözüm EBX_6'=0xdb0b1de0 → hedef 0xb33e0ddf EŞLENMEMİŞ — bayt yamasıyla bile ulaşılamaz (üst 3 bayt farklı)",
   "genelleme": "erken slot yamaları: değişen operand = değişen dispatch → akış ilk değişen dispatch'te sapar (v402a kanıtı: öngörülen adreste crash); handler evreni seyrek (ring penceresinde 338 tekil iniş, ~10MB bölge)"
  }
 },
 "gorev2_on_cozme_zinciri": {
  "hukum": "ZİNCİR TAM KARAKTERİZE + TASARIM-TABANI ANALİZİ: DOSYA AKIŞTA ÇATILMIŞ DEĞİL — Δk ZİNCİR-ÖNCESİ/ÇEVRESEL",
  "tablo": "7 iterasyon [A1 #128,056,717 → doğum #128,066,654]: 341 EBX-xor'u, 94 bayt-xor, 263 akış-dword okuması; tüketilen akış [0x10615b67,0x10615fce) (seyrek: 358/1,127 bayt); herbir iterasyon ~1,4-1,9K talimat",
  "anahtar_evrimi": "EBX: 0xefe87a30 (zincir-başı) → 7 iterasyon → 0xf3abe4f8 (yürüyüş-başı) → doğum → 0xf3faa6e0 (zehir)",
  "oz_tutarlilik_argumanı": "akım akış TÜM dispatch'ler geçerli (doğal koşu verdict'e ulaşıyor) → akış baytları BU anahtar evrimiyle öz-tutarlı; akışta tek-bayt değişiklik dispatch'i kırar (v402a mekanizma kanıtı) → dosya akış-bölgesinde çatılmış olamaz",
  "dk_giris_kapatma": "akışı bozmayan tek serbest noktalar son-2 okuma ([0x10615b6b]/[0x10615b67]) — tasarım anahtarına ulaşamıyorlar (Görev 1) → Δk=0x8a231d78 zincir-öncesinde giriyor (süpürme-sonu → zincir-başı arası, EIPS #1-34 kümeleri dahil) ya da çevresel (emülatör bağlamı vs gerçek süreç)",
  "uz0_kontrol": "MOB'ta .UzA0 bölümü YOK; SING .UzA0 okumaları yalnız olay-sonrası çürüme fazında — anahtara girmiyor"
 },
 "gorev3_sing_verdict": {
  "hukum": "SING VERDICT DESENİ BULUNDU: cmp-DIŞI — KARAR DISPATCH'İN KENDİSİ",
  "desen": "karşılaştırma talimatı HİÇ YOK (MOB'taki gömülü cmp 0x5c454bb9 bile yok) — fail/OK seçimi tamamen anahtar-bağımlı dispatch ile",
  "dispatch_formulu": "δ = rol24( (((w ⊕ EBX) + 0x3e3939ae) ⊕ 0x1c005f1f) + 0x69c66569 ) — w=[ESI] akış dword'u; doğal değerlerde birebir doğrulandı (δ=0x0057a4af → 0x10a9ce68)",
  "bayt_formulu": "cl = (not(ror6(b ⊕ bl) + 0xec)) ⊕ 0xfa → bl ⊕= cl (birebir doğrulandı)",
  "verdict_dispatch": "#141,307,692-706: w=[0x1070ec39]=0x328c1d26, k=0x8128c1fc (ZEHİR-K_SING), EBP=0x105229b9 → δ=0x0057a4af → 0x10a9ce68 (fail başlatıcı)",
  "fail_baslatici": "0x10a9ce68: bayt adımı [0x1070ec3d]=0x87 → al=6 (ARGÜMAN SAYISI) → EBP=EDI (yığın argüman tablosu 0x2f6e84) → 6-argüman itme döngüsü (sub ebx,1) → call NtRaiseHardError(0x50000018,...) — V401'in 'geri-sayım 5..0' okuması DÜZELTİLDİ",
  "zehir_k_sing": "0x8128c1fc (verdict anındaki EBX)",
  "uzun_faz": "#141,220,521→#141,306,993 (86,471 talimat): 4,117-iterasyon hash döngüsü — bölge [0x10bee415, +4117), sayaç EAX, yuvarlanan EDX, EBX sabit a3129275 → hash2-SING",
  "dk_aile_testi": "Δk_sing ≠ Δk_MOB (v402d): Δk_MOB uygulanınca iniş 0xc927b0c2 (eşlenmemiş, host-bölgesi de değil) → Δk dosya-özel, aile-paylaşımlı değil"
 },
 "gorev4_ok_yolu": {
  "hukum": "OK-YOLU TAM HARİTALANDI — HOST EL-SIKIŞMA TAVANI KARAKTERİZE",
  "yol": "#128,066,700 (REGPATCH) → #128,096,464 (host): 29,764 talimat; TEK dispatch (verdict @0x1058d8f7); anahtar bu pencerede DOKUNULMAMIŞ (EBX yalnız REGPATCH + verdict xor'u)",
  "hash2": "3,303-iterasyon CRC döngüsü (site 0x105824db, tablo 0x10572628, +xor 0x6426319e/bayt): bölge [0x10719ff3, 0x1071a666) = 1,651 bayt SÜREKLİ .retard1 → EDX=0x28381adf (v379a/v388a ile birebir)",
  "verdict_dispatch_yapisi": "lea esi,[esi−4] (0x10615b67→0x10615b63 w-slot!) → mov ecx,[esi] → xor ecx,ebx → sub 0x4b994f98 → rol 1 → not → cmp 0x5c454bb9 (gömülü sabit, bayraklar kullanılmıyor) → neg → add 0x68d63ccd → not → dec → xor ebx,ecx → add ebp,ecx → jmp ebp",
  "host_sozlesmesi": "EIP=0x042bb869 · EAX=0 · EBX=0x8ab6b572 (verdict-sonrası anahtar) · ECX=δ=0xf36f0eea · EDX=hash2=0x28381adf · ESI=0x10615b63 (akış konumu — host tüketmeye devam eder) · EDI=0x2f7104 (iş-listesi) · EBP=0x042bb869 · ESP=0x2f705c · [ESP]=0 (dönüşsüz)",
  "api_cevabi": "OK-yolunda 0 API çağrısı, 0 modül-okuması, 0 shim-yazması — host'a devir HAM VIP sıçramasıdır; beklenen API YOK, beklenen DEĞER = akış konumu (ESI) + yuvarlanan anahtar (EBX) + hash2 (EDX)",
  "tavan": "0x042bb869 DLL imajı dışında (0x10000000-tabanlı, 0xC03000 boyut) → DLL-tek-başına emülasyonda yapısal tavan; v388'in 43-senaryo mini-host süpürmesiyle tutarlı (devam yalnız host kodunda)"
 },
 "duzeltmeler": [
  "V401 'SING geri-sayım 5..0 (@0x1070ddb4)' → aslında NtRaiseHardError ARGÜMAN-İTME DÖNGÜSÜ (ebx=6 argüman sayısı, sub ebx,1 iterasyon başına; yazıcı 0x1070ddb4 = döngü gövdesi)",
  "V401 'slot-yürüyüşü 9 adım [0x10615b7e→0x10615b67]' → yürüyüş-handler'ın son gövdesi 2 akış-okuması ([0x10615b6b] bayt + [0x10615b67] dword); tam iterasyon = 64 EBX-xor'u; zincir = 7 iterasyon/341 xor — adım-sayımı çerçevesi düzeltildi",
  "V401 'SING'de EBX çizik-yazmaç (geri-sayım)' → EBX=argüman-sayacı (fail-başlatıcı mekanizmasının parçası); anahtar verdict-öncesi 0x8128c1fc",
  "V401 'Δk aile testi: cmp taraması 0 aday' → verdict cmp-DIŞI çıktı (dispatch-intrinsic) — bu yüzden cmp taraması boştu; REGRING ile dispatch üzerinden çözüldü"
 ],
 "yeni_kanallar": {
  "V373_RRLO/RRHI/RRMAX": "REGRING — penceredeki TÜM talimatlar 8 yazmaç anlık görüntüsüyle (cmp-dışı verdict desenleri için; v402b'de 215,899 kayıt)"
 },
 "anlayis_payi": "MOB ~%99,99 (transfer cebiri + teorem + OK-yolu kapandı; kalan: Δk'in zincir-öncesi giriş noktasının tam konumu) · SING ~%98 (verdict deseni + zehir-k + dispatch cebiri kapandı; kalan: k_design_sing — gömülü sabit ipucu yok, OK-hedef bilinmiyor)",
 "v403_onerisi": "(1) Δk'in zincir-öncesi girişi: EIPS #1-34 kümelerinin (diğer delta-yürüyüşleri) tam analizi + süpürme-sonu→zincir-başı EBX evriminin keylog'lanması (geniş pencere koşusu); (2) SING k_design: OK-hedef hipotezlerinin sistematik tükenmesi (imaj-içi handler'lar + host-bölgesi) veya uzun-faz hash2'sinin anahtara karışım noktasından geri-türetilim; (3) çevre-hipotezi testi: emülatör başlangıç-bağlamının (yığın/TEB/PEB/DllMain argümanları) anahtar evrimine duyarlılığı — kontrollü bağlam varyasyonları; (4) v388 mini-host'un genişletilmesi: 0x042bb869'da T-tablosu sondası (MOB'un 67-boru kataloğuyla)"
}
json.dump(V, open('/home/z/my-project/download/v402_kritik_bulgular.json', 'w'), indent=1, ensure_ascii=False)
print("→ download/v402_kritik_bulgular.json yazıldı:", len(json.dumps(V)), "bayt")
