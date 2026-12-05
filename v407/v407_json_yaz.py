#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407 kritik bulgular JSON'u."""
import json
import zlib

B = {
 "tur": "V407",
 "tarih": "5 Aralık 2026",
 "onceki": "V406 (commit 02d132f)",
 "kosular": {
  "v407k": "MOB doğal faz (113M, senaryosuz): CRCFETCH/CRCWRITE/OKPREG kanalları — erken 21 bölge (fetch 300k cap'i ilk 6M insn'de doldu)",
  "v407k2": "MOB doğal faz (113M): insn-filtreli tekrar (LO=109.5M) — geç 10 bölge; kayıt-bölgesi [0x106e453e,0x106f6d89) TAM yakalandı",
  "v407s": "SING el-sıkışma (@#141,307,707, EDX=δ_sing=0xf3d98eb0 ✓) + 1.313 senaryo: GMHA-eş×1.172 + GPA-eş×118 + fn1-eş×20 + 3 kontrol — 1.313/1.313 minihost-dönüş"
 },
 "gorev1_tablo_mimarisi": {
  "onem_siralamasi": "V406'nın '101 dispatch × 101 anahtar tablosu' okuması TAMAMEN REVİZE EDİLDİ: tablolar anahtar değil, standart CRC-32 tablosunun site-başı maskeli kopyaları",
  "desen_ailesi_taramasi": "mov r32,[r*4+imm32] TÜM kodlamaları (8 hedef × 7 indeks): MOB 223 ham site (201'i esi,esi kodlaması — V406'nın tek kodlamada bulduğu 101'ün neredeyse 2 katı) · SING 215 ham site",
  "crc_ailesi": {
   "MOB": "200 site × 200 farklı tablo — bölge dağılımı .retard1:100 + .retard0:100 (İKİ KATMAN simetrisi!)",
   "SING": "202 site × 201 farklı tablo — .UzA0:101 + .UzA2:100 + .text:1 (aynı çift-katman)"
  },
  "tek_master_kanunu": "TÜM tablolar normalize (S[i]^S[0]) sonrası BİREBİR aynı master'a indirgendi: MOB 200/200 + uniq-256 veri-load'lar 75/75; SING 124 sınıflı + 75/77; master = STANDART CRC-32 TABLOSU (poli 0xEDB88320, 256/256 giriş birebir) — MOB master == SING master (aynı üretici)",
  "s0_kanunu": "tüketici chunk'taki inline `xor KEY, sabit` sabiti == tablo[0] (maske) — MOB 90/90, SING 70/70 görünür durumda %100; runtime'da maske tam iptal → her site DERS KİTABI CRC-32 hesaplar: c'=(c>>8)^CRC32[(bayt^c)&0xff], c0=0, sonuç=~c = zlib.crc32(veri, 0xFFFFFFFF)",
  "anahtar_yazmaclar": "MOB: EDX 54, ECX 36, EAX 34, EBX 1 · SING: ECX 44, EDX 44, EAX 36 (V406'nın 'EDX/ECX/EBX?' öngörüsü düzeltildi: ağırlık EAX/ECX/EDX)",
  "imlec_yazmaclar": "MOB: EAX 54, ECX 45, EDX 26 · SING: ECX 52, EAX 38, EDX 34",
  "crc_disi": "MOB: 22 gerçek veri/switch tablosu (uniq<256; .text 15 + .retard0 sıfır-dizisi 7) + 1 switch-jmp · SING: 0x1097fc8a tablosu (2 site, .UzA0/.UzA2 İKİZLERİ — bayt-deseni yanılsaması, kod değil) + 0x100a4e90 adres tablosu",
  "v406_duzeltmesi": "V406 'üçüncü anahtar tablosu 0x1075d7e0 / ECX-anahtarlı opcode fetch' → GERÇEK: maskeli CRC-32 tablosu; 'ECX-anahtar' = CRC durumu; '16-talimat adım' = döngü gövdesi uzunluğu; 'anahtar-mutasyon S-kutuları' hipotezi DOĞRULANDI ama işlev CRC-32 çıktı"
 },
 "gorev3_kayit_desifresi": {
  "crc_dongusu_kimligi": "0x10721d6d (tablo 0x1075d7e0) = CRC-32 BÜTÜNLÜK döngüsü, yorumlayıcı dispatch DEĞİL — canlı doğrulama: 31/31 bölge zincir-TAM (her fetch'te ECX bir önceki adımın CRC'si), depolanan değer zlib.crc32 ile birebir",
  "bölge_haritasi": "iz3 döngüsü tek koşuda 161 bölge CRC'ledi (sonuçlar tek-tek [0x2f7b58] yığın slotuna): .retard1 kodu [0x10550000,0x10c00320) + PE-başlığı (0x1000001c/0x10000118/0x10000290 uçları) — .retard1-sonu 0x10c00320'de CRC=0xffffffff (sıfır-dolgu bölgesi)",
  "kayit_bolgesi": "[0x106e453e, 0x106f6d89) = 75.852 bayt — fn2 girişi (0x106e4c96) + 12-dword kayıt [0x106e4c6e..0x106e4c9a] + 75KB çevre kodu; #110.897.226-112.110.842 arasında CRC'lendi; depolanan = 0x06b4bc93; V406'nın '64 bayt' ölçüsü OKP penceresinin boyuydu (Y241)",
  "v406_hüküm_revizyonu": "'kayıt = SVM program bayt-kodu; tüketici = yorumlayıcı' → GERÇEK: kayıt CRC-KAPSAMLI bölgenin içindedir; okuyucu (0x10721d6d) bütünlük motorudur; fn2'nin 12-dword yazımı = CRC kapsamındaki kendi bölgesine bağlam gömmesi (öz-değiştiren, bütünlük-akışına bağlı)",
  "yeni_bulgu_svm_akisi": "#406.061-424.810'da GERÇEK yorumlanmış akış yakalandı: [0x106ea6aa, 0x106ea829) (383 bayt, 76 kayıt × 5 bayt) — (dword,bayt) kayıtları; her kayıt FARKLI polimorfik handler zinciriyle işleniyor (77 tekil EIP; dword-okuyucu: mov ecx,[edi]; xor ecx,ebx; ror ecx,1; sub ecx,0x31b03663 — TAŞIMA CEBİRİ ailesi deşifre; bayt-okuyucu: xor al,bl; ror al,1; inc; xor 0x8b; sub 0x68; xor 0xb); İKİ ÖZDEŞ geçiş (deşifre-değil-çift-okuma, Y242); EBP kayıt-başı +4 ilerliyor (VM çerçeveleri)",
  "v408_hedefi": "akışın tam deşifresi: xor-anındaki EBX anahtarını yakala (okuma-anındaki değil — çevrimdışı deneme 0xec4-0xec8 kümelendi, anahtar-zamanlaması kayması) + kayıt semantiği (dword=parametre/adres?, bayt=opcode?) + 161 CRC sonucunun karşılaştırma/besleme noktası (Δk ile bağ — dosya-bütünlük kapısı ile el-sıkışma arasındaki bağın çözümü)"
 },
 "gorev2_sing_gmha_gpa": {
  "giris_duzeltmesi": "SING GMHA-eş önerilen 0x10b920ba TALİMAT ORTASINDAYDI — gerçek giriş 0x10b920b6 (push ebp; mov ebp,esp; junk; sub esp,0x104; push esi/edi; mov edi,eax; lea eax,[ebp-0x104]); Y232 dersi KOŞUDAN ÖNCE uygulandı (Y240); GPA-eş 0x1058ed5a prolog doğrulandı: mov ebx,[ebp+0xc]; …; mov eax,0x343c3dc2 (SING SEED literal — MOB GPA'nın mov eax,0x37a93a62 aynası)",
  "sonuclar": {
   "gmha_es": "1.172/1.172 TAM (%100) — GetModuleHandleA arg0 = statik isim+NUL birebir",
   "gpa_es": "118/118 TAM (%100) — GetProcAddress arg1 = statik isim+NUL (her 10. yuva)",
   "fn1_es_saglama": "20/20 TAM — v406s sonucu yeni koşuda yeniden üretildi"
  },
  "kontroller": "üç null-kaynak kontrolü: fn1es-ctrl ve gmhaes-ctrl keystream'i ÖZDEŞ (c2850a14274b9321…) — SING'de de tablo paylaşımı + tek KDF çekirdeği; gpaes-ctrl arg0 = MZ başlığı (handle=imaj-tabanı) ✓",
  "istatistik": "1.313/1.313 minihost-dönüş · senaryo insn 119-7.204 (ort 799) · EIP çeşit 56-6.178 · API dağılımı: GetModuleHandleA 1.173 + GetProcAddress 119 + LoadLibraryA 21",
  "onem": "MOB'un üç-çözücü-canlı başarısı (521+521+53) SING'de TAM YANSILANDI (1.172+1.172+118) — iki DLL'de de çözücü üçlüsü aynı tek tabloyu paylaşıyor; semantik bölünme çağıranda"
 },
 "gorev4_orijinal_dosya": {
  "denemeler": "singu.space (ürün sayfası; indirme Discord-kapılı) · unknowncheats id=40993 (JS 'checking your browser' duvarı) · elitepvpers 5149223/5248669 (CF Verify You're Human) · metin2hub 3096 (CF Ray-ID) · yeni ayna araması: 2026 YouTube 'Metin2' videoları mobware değil (Auto Farm Bot + ESP Radar — MOB'un özellik listesiyle uyumsuz)",
  "hukum": "DEĞİŞMEDİ — insan oturumu gerekli (singu.space Discord + elitepvpers kayıtı); Δk tam bayt-atfı orijinal kopyaya bağlı"
 },
 "ortam_olayi": "koşular arası sandbox geri-dönüşümü work/binaries + emülatör yardımcı modüllerini (v367*/v369*/v372*) sildi — GitHub arşivinden (V406 commit'i DEEPSCAN/emulator kopyaları günceldi) geri yüklendi; ders: arşiv repo kurtarma kaynağıdır, kritik altyapı her tur push edilmeli",
 "duzeltmeler": [
  "V406 '101 dispatch × 101 farklı anahtar tablosu (≥101 alt sınır, V393 1.346-çözücüyle tutarlı)' → 200/202 CRC-32 bütünlük örneği × maskeli TEK CRC-32 tablosu (desen-ailesi taramasıyla 101→200/202; işlev: bütünlük, dispatch değil)",
  "V406 Görev 3 'kayıt = SVM bayt-kodu; tüketici = yorumlayıcı (0x10721d6d ECX-anahtarlı opcode fetch)' → 0x10721d6d = CRC-32 bütünlük yürüyüşü; kayıt-bölgesi gerçekte 75.852 bayt; gerçek yorumlanan akış [0x106ea6aa+) başka adreste (Y237/Y241)",
  "V407 önerisindeki SING GMHA-eş adresi 0x10b920ba → 0x10b920b6 (talimat ortası; prolog doğrulaması koşu öncesi yakaladı — Y240)"
 ],
 "emulator_kanallari": {
  "crcfetch": "V373_CRCFETCH=<eip-listesi> — EIP-eşleşmeli imaj-okuma kanalı (tüm yazmaçlarla); V373_CRCFETCHLO/HI insn penceresi (v407k'nın erken-cap dolumu dersi)",
  "crcwrite": "V373_CRCWRITE=<eip-listesi> — EIP-eşleşmeli yazma kanalı (CRC sonuç deposu)",
  "okpreg": "V373_OKPREG=1 — OKU-PENCERE okumalarında yazmaç anlık görüntüsü",
  "isimenv": "V388_ISIMENV=<yol> — isim envanteri seçilebilir (SING koşuları)"
 },
 "anlayis_payi": "MOB ~%99,99+ (CRC-bütünlük mimarisi çözüldü: 161-bölge haritası + maskeli-CRC32 kanunu; üç çözücü canlı; kalan: SVM akış kayıt semantiği + Δk — orijinal dosya) · SING ~%99+ (üç çözücü canlı 1.172+1.172+118; kalan: SING CRC-bölge haritası + akış deşifresi + k_design)",
 "v408_onerisi": [
  "SVM akışı [0x106ea6aa+) tam deşifre: xor-anında EBX yakalama kanalı (anahtar-zamanlaması düzeltmesi) + (dword,bayt) kayıt semantiği + polimorfik zincir eşlemesi (77 EIP ↔ V393 çözücü ailesi)",
  "161 CRC sonucunun tüketimi: karşılaştırma noktası (beklenen-değer akışı) + Δk bağlantısı — dosya-bütünlük kapısı ile el-sıkışma/verdict arasındaki kanalın tam haritası",
  "SING CRC-bölge haritası (MOB'un 161 bölgesinin SING karşılığı — GMHA-eş/GPA-eş CRCFETCH kanallarıyla aynı yöntem)",
  "orijinal dosya (insan oturumu) → Δk tam bayt-atfı"
 ]
}
json.dump(B, open('/home/z/my-project/download/v407_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print("yazıldı: v407_kritik_bulgular.json")
