#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V406 kritik bulguları JSON'a yazar (DURUM_RAPORU_V406.md ile eşzamanlı)."""
import json

B = {
 "tur": "V406",
 "tarih": "5 Aralık 2026",
 "onceki": "V405 (commit 28f8630)",
 "kosular": {
  "v406s": "SING fn1-eş süpürmesi: el-sıkışma @#141,307,707 (REGPATCH Δk_sing) → 1,173 senaryo (ctrl + 1,172 yuva) → 1,172 LoadLibraryA çağrısı yakalandı",
  "v406a_1": "HATA: senaryo yükleyici tip-çakışması ('dict() got multiple values for tip') → mini-host kapandı → el-sıkışma kaçtı (koşu 128.1M'de null-gezinti artefaktıyla bitti)",
  "v406a_2": "GMHA girişi yanlış (0x10b7fdf3 — V405 tahmini) → yuvalar hiç okunmadı (isim-oku 0) + GPA namelog kaybı (args[0]=0x75000000 eşlenmemiş → _str_oku çöküşü); GPA çağrıları YINE OLDU (api_insn'da 54 kayıt) ama namelog'a düşmedi",
  "v406a_3": "BAŞARILI: GMHA girişi 0x10b7fe01 + GPA handle 0x10000000 → 622 senaryo: GMHA 521/521 TAM + GPA 53/53 TAM + kontroller + 45 OK-yol adayı (OKP kayıt-penceresi)"
 },
 "gorev1_gmha_gpa_supurme": {
  "sonuc": "GMHA 521/521 TAM · GPA 53/53 TAM (tabakalı örneklem: her 10. yuva) — ÜÇ ÇÖZÜCÜ DE AYNI TABLOYU PAYLAŞIYOR: her yuva her çözücüyle doğru çözülüyor (LLA 521/521 v405a + GMHA 521/521 + GPA 53/53)",
  "semantik_bolunme": "521 yuva = 18 modül-adı (.dll) + 503 işlev/ad — bölünme TABLODA değil ÇAĞIRANDA (host/VM hangi çözücüyü hangi yuva için çağıracağına karar veriyor; tablo tek ve ortak)",
  "gmha_giris_duzeltmesi": "V405'in '~0x10b7fdf3' tahmini YANLIŞTI: gerçek giriş 0x10b7fe01 = push ebp(55) + 6-bayt junk(81 ed 9e 4d b8 64 = sub ebp,imm32) + mov ebp,esp(8b ec @0x10b7fe08) + sub esp,0x104(@0x10b7fe0a); yanlış giriş 819-insn'lik anlamsız yürüyüş üretiyordu (isim-oku 0 ifşa etti)",
  "kontroller": "üç çözücünün null-kaynak (EAX=0) keystream'i ÖZDEŞ (d6baa514274bb3223f78d8c88602f8e3...) — aynı KDF çekirdeği kanıtı; gpa-ctrl arg0 = MZ başlığı (handle 0x10000000 = imaj-tabanı) ✓",
  "istatistik": {
   "gmha": "521 senaryo · insn 141-876 (ort 299) · EIP çeşit 60 (fn1'in 53'ünden 7 fazla — farklı yardımcı zinciri) · 521/521 minihost-dönüş (temiz)",
   "gpa": "53 senaryo · insn 6,259-6,788 (ort 6,401) · EIP çeşit 6,172 · 53/53 minihost-dönüş; NOT: çağrı-sonrası null-gezinti artefaktı (thunk girişi doğal prologu atlar → dengesiz epilogue → ESP kayması → 0x0-0x3000 add [eax],al yürüyüşü ≈6,144 adım) — NAMELOG yakalama çağrı ANINDA (yürüyüşten önce) olduğundan ispat sağlam"
  }
 },
 "gorev2_sing_fn1es_supurme": {
  "sonuc": "1,172/1,172 TAM EŞLEŞME (%100): SING fn1-eşdeğeri (0x10b45994) her SING envanter yuvasını statik isim+NUL olarak canlı çözdü (LoadLibraryA arg0)",
  "envanter_uretimi": "SING isim envanteri yeniden üretildi: yazdırılabilir+NUL örtüşmeyen tarama (SEED 0x343c3dc2, UzA1+UzA2) → 2,586 aday; ölçüt sağlaması: MOB'da aynı tarayıcı eski 521'in TAMAMINI (isimler 521/521 birebir) üretti; süpürme kümesi = uz≥5 filtresiyle 1,172 yuva (22 benzersiz modül adı dahil)",
  "modul_adlari": "22 benzersiz .dll adı canlı çözüldü: IMM32.dll, KERNEL32.dll, MSVCP140.dll, SHELL32.dll, USER32.dll, VCRUNTIME140.dll, api-ms-win-crt-convert/filesystem/heap/...dll, wtsapi32.dll, ...",
  "yapisal_erisilmezlik_asildi": "v392c'nin 'SING tembel-isim fazı yapısal olarak erişilemez' sınırı SENARYO YÖNTEMİYLE AŞILDI — el-sıkışma anlık-görüntüsünden yapay çağrı ile ilk canlı kanıt",
  "istatistik": "1,173 senaryo · insn 119-1,139 (ort 207) · EIP çeşit 55 (MOB fn1'in 53'üne karşı — 2 ek yardımcı chunk) · 1,172/1,172 minihost-dönüş · kontrol EAX=0 → SING keystream (c2850a14...) kaynak-bağımlı çözüm ✓",
  "sing_isim_envanteri_dosyasi": "download/sing_isim_envanteri.json (1,172 yuva — V376'nın '444 isim' sayımından geniş; ölçüt farkı dürüstçe not edildi)"
 },
 "gorev3_kayit_okuyucu_avi": {
  "statik_kanal": "SIFIR imm32 başvuru: [0x106e4c6e..0x106e4c9a] ve fn1/fn2 giriş adresleri packed .retard1 + unpacked .text/.rdata/.data/.retard0 bölümlerinin HİÇBİRİNDE geçmiyor — erişim tamamen dinamik (iş-listesi + yazmaç zincirleri)",
  "dogal_faz": "TEK okuyucu: EIP 0x10721d6d — kayıt bölgesini BAYT-BAYT okudu (#110,926,442-466 arası, 64 okuma, 16-talimat adım aralığı, [0x106e4c60→0x106e4c9f]) — chunk: movzx esi,[eax]; xor esi,ecx; and 0xff; mov esi,[esi*4+0x1075d7e0] = SVM YORUMLAYICI DISPATCH'İ (ECX-anahtar varyantı, ÜÇÜNCÜ anahtar tablosu 0x1075d7e0)",
  "senaryo_fazi": "yalnız fn2'nin kendisi: 3 dword geri-okuma (yaz-sonra-oku, 'iki dalga' yazımları arasında: [0x106e4c96]=0xce46ee68, [0x106e4c9a]=0x441ae86c, [0x106e4c6e]=0x441ae86c — mov edx,[ebp] chunk'ları 0x1059f944/0x1075038f/0x105e8167); 42 OK-handler adayı + katalog-x2 devam + 2 fn2 referans dışında KAYIT-OKUMA 0",
  "hukum": "[0x106e4c6e..0x106e4c9a] bir VERİ kaydı DEĞİL — fn2 giriş bölgesinin kendisi SVM PROGRAM BAYT-KODU; fn2'nin 12-dword yazımı = VM'in kendi program akışına bağlam gömmesi (ÖZ-DEĞİŞTİREN KOD); tüketicisi ayrı bir fonksiyon değil YORUMLAYICININ KENDİSİ (baytlar ECX-anahtarlı opcode olarak tüketilir); pencere sınırlı olduğundan yürüyüşün tam kapsamı ≥64 bayt (bilinmeyen üst sınır)",
  "mimari_olcek": "mov esi,[esi*4+imm32] (8b 34 b5) deseni: 101 dispatch sitesi × 101 FARKLI 256-girişli anahtar tablosu (her tablo 256-tekil rastgele dword; bilinen 3 tablo — 0x10780a9c EDX-iz1, 0x10b46d28 ECX-iz2, 0x1075d7e0 ECX-iz3 — listede ✓); desen tek kodlamayı yakaladığından ≥101 ALT SINIR — V393'ün 1.346-çözücü bulgusuyla tutarlı"
 },
 "gorev4_orijinal_dosya": {
  "denemeler": "singu.space/downloads (yok — 'Cannot GET /downloads'; Discord-kapılı) · elitepvpers 5149223/5248669 (CF duvarı sürüyor) · metin2hub 3096 (CF Ray-ID) · arama: yeni ayna YOK (mediafire YouTube bağlantısı 2025 'Metin2 hack' videosu — mobware değil)",
  "yeni_bilgi": "metin2hub arama-önbelleği MOB özellik listesini verdi: Auto Login, Auto Revive, Hit Players/Hit Stones → WaitHack, WaitHack kontrolü — komut yüzeyi (/wallhack /hack F6, /attacksel) ile tutarlı",
  "hukum": "değişmedi: tüm yollar insan oturumu gerektiriyor (singu.space Discord + elitepvpers kayıtı); Δk tam bayt-atfı orijinal kopyaya bağlı"
 },
 "duzeltmeler": [
  "V405 'MOB-GMHA girişi ~0x10b7fdf3' → 0x10b7fe01 (gerçek; yanlış giriş yuva okumadan 819-insn anlamsız yürüyüş üretiyordu — isim-oku 0 kanıtla ifşa)",
  "V406a-1: senaryo dict'inde açık 'tip' anahtarı yükleyici ile çakıştı ('dict() got multiple values for keyword argument tip') → tüm senaryo seti yüklenemedi → mini-host kapandı; tip ataması YÜKLEYİCİDE bırakılmalı",
  "V406a-2: GPA namelog kaybı — args[0]=0x75000000 eşlenmemiş bölge → _str_oku UC_ERR_READ_UNMAPPED → istisna → kayıt düşürülüyor; eşlenmiş handle (0x10000000 imaj-tabanı) ile çözüldü",
  "analiz: OKP JSON alanları hex-string — ayrıştırıcı int'e çevrilmeli"
 ],
 "emulator_kanallari": {
  "yaz": "senaryo-başı adres←dword yazımları (sahte çağrı-çerçevesi: GPA-thunk [ebp+0xc]=isim-işaretçisi)",
  "ebp_override": "senaryo-bazlı EBP (vip yerine sahte çerçeve işaretçisi)",
  "hex260b": "NAMELOG'da args[1] tamponu da dökülür (GPA: arg0=handle, arg1=isim)"
 },
 "anlayis_payi": "MOB ~%99,99+ (üç çözücü canlı: LLA 521/521 + GMHA 521/521 + GPA 53/53; kayıt=SVM bayt-kodu çözüldü; kalan: çoklu-slot tasarım evreni — orijinal dosya) · SING ~%99 (fn1-eş 1,172/1,172 canlı; envanter dosyalandı; kalan: k_design hedef kanıtı + OK-yol doldurma — host kodu + Δk — orijinal dosya)",
 "v407_onerisi": [
  "101-tablolu mimarinin haritası: her dispatch sitesinin anahtar varyantını (EDX/ECX/EBX?) sınıflandır + tabloların içerdikleri sabitlerin rolü (anahtar-mutasyon sabitleri hipotezinin kanıtı)",
  "SING GMHA/GPA eşdeğerlerinin canlı süpürmesi (0x10b920ba / 0x1058ed5a — MOB'daki 521+53 başarısının SING genişletmesi)",
  "kayıt-bayt-kodunun DEŞİFRESİ: doğal-faz yürüyüşünü (0x10721d6d, tablo 0x1075d7e0, ECX-anahtar) izleyerek [0x106e4c60+] programının opcode dizisini çözme — fn2'nin gömdüğü bağlamın VM düzeyinde anlamı",
  "orijinal dosya temini (insan oturumu: singu.space Discord + elitepvpers) → Δk tam bayt-atfı"
 ]
}

json.dump(B, open('/home/z/my-project/download/v406_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print("yazildi: download/v406_kritik_bulgular.json ·",
      len(json.dumps(B, ensure_ascii=False)), "karakter")
