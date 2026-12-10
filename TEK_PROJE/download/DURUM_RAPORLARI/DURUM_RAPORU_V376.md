# DURUM RAPORU — V376 (1 Aralık 2026, gün devamı — 6 emülatör koşusu + statik analiz dalgası)

## V376 HEDEFİ (kullanıcı talimatı)
"Kapalı" faz satırlarını açmak: isim tablosu devirt'u (MOB slot→API + SING muadili),
crack-geri-alma araştırması, devirt derinleştirme (SING ana-thread + MOB ana-init),
bold97/vid köprüleri.

## ÖZET — BU TURDA ÇÖZÜLENLER

### 1) İSİM-KDF TAM ÇÖZÜLDÜ — şifreli isim tablosu ARTIK STATİK OKUNABİLİYOR (ana bulgu)
- NAMELOG kancası: GetModuleHandleA çağrı anında arg string'i bellekten döküldü:
  **'kernel32.dll'** @#87.853 ve **'ntdll.dll'** @#106.239 (KDF çıktısı stack @0x2f7a50).
- İsim-çözücü döngü tam izden çıkarıldı: **21 talimat/karakter** VMP-mutasyonlu döngü;
  `xor al,[edi+esi] → mov [esi],al → je (NUL'da çıkış!) → mov eax,SEED → rol eax,cl →
  add al,dl → döngü`.
- **FORMÜL: dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]**
  SEED: MOB=0x37A93A62, SING=0x343C3DC2 (dosya-başı sabit, döngüden okundu).
- Doğrulama: iki DLL'de de bilinen isimler bayt-bayt tuttu (13/13 + 10/10).

### 2) TAM-BLOB STATİK TARAMA — İKİ UYGULAMANIN TAM İSİM ENVANTERİ
- **MOB: 521 isim, 455 benzersiz, 23 modül** — user32, wtsapi32, dwmapi, SHLWAPI,
  GDI32, IMM32, SHELL32, d3d11, d3dx11_43, D3DCOMPILER_43, kernel32×3, USER32×2,
  WTSAPI32×2, ntdll + **SoftICE sürücü seti (sice/ntice/siwvid/iceext/syser)** +
  **sbiedll.dll (Sandboxie tespiti)** + CheckRemoteDebuggerPresent/IsDebuggerPresent
  + 11 Nt-API (NtQueryInformationProcess, NtSetInformationThread, NtProtectVirtualMemory…).
- **SING: 444 isim, 393 benzersiz, 29 modül** — api-ms-win-crt-×9, VCRUNTIME140,
  MSVCP140 (C++ çalışma-zamanı), d3dx9_43 (DX9 — MOB DX11), ole32, IMM32, sbiedll,
  SoftICE seti, ntdll.
- Deliverable: `mob/sing_sifreli_isim_tablosu_cozuldu.txt` + `*_isim_envanteri.json`
  + `*_import_manifesti.json` (vid-IAT statik uygulaması).
- Kalan: isim→slot SIRALAMASI kayıt zincirinde (VMP bayt-decode'lı rolling-key —
  xor/not/neg/sub-3/xor-0x73 zinciri tespit edildi, tam statik çözümü devirt bekliyor).

### 3) Y61 DÜZELTMESİ — "thunk tablosu" aslında CFG-GUARD; importlar TAMAMEN sanallaştırılmış
- MOB 0x1010b334'nün 282 çağrısının deseni: `mov ecx,hedef; call [0x1010b334];
  mov ecx,this; call hedef` = **Control Flow Guard (__guard_check_icall_fptr)**;
  slot değeri `ret 0` (_guard_check_icall_nop) bunu kanıtlıyor.
- Yani .text'te 0 IAT referansı + 4 CFG slotu: uygulamanın TÜM import çağrıları
  VM içine gömülü; isim tablosu = gerçek import listesi (yukarıda çözüldü).
- SING muadilleri: 0x10086040/44/48/4c, 0x100860c8, 0x10086320 (+0x101b5218 .data).

### 4) PIVOT TEKNİĞİ — sanal fonksiyonlar soğuk-çalıştırıldı (yeni altyapı)
- Bütünlük kararı sonrası yürütmeyi istenen fonksiyona yönlendir (sentinel dönüş):
- **SING uygulama-check 0x1022c354 (yazarın 2. katmanı): 99.577 talimat koştu,
  EAX=0 = BAŞARISIZ döndü** — crack'i VMP'ten BAĞIMSIZ bu katman da yakalıyor.
  Hash bölgesi: **.UzA0 0x1035f07a-0x1036c590** (~50KB, 4.401 adres — çoğu tekil okuma).
- **MOB ana-init 0x10009cb0: 4,5M+ talimat koştu** — init-flag koruması, VM çağrıları
  (0x10163a82 erken-ret, 0x10395ed6 sonuçlü), 16-dword SSE anahtarı (0xb425ca74…),
  .data indeks tabloları (0x10179af0: 2,8,9,a,10,11,12…) — soğuk durumda OK-yolunun
  kuracağı durum eksikliğinden sıfır-bölgeye savruldu (bağımlılık haritası çıktı).

### 5) ÇEKİ-DELTA ANALİZİ — çatlak-geri-alma araştırması (pencere içi)
- Gerçek çeki deseni (ayna-vAdd): MOB tur-1 deltaları **[+2604,+4,+8,-2070,-2070,-1]**,
  MOB tur-2 (tablo @0x6d1eea) **[-2604,+2069,-2070,-65,-1]**, SING tur-1
  **[+2612,+4,+8,+2069,+2069]** (5 emülatör artefaktından offline).
- **check2/3 deltaları (+4/+8) iki DLL'de BİREBİR → TASARIM değerleri** (çatlak olsa
  rastgele dağılırdı); -2070 = ~2069 (bit-dümlemi tamamlama çifti) → motor yapısı.
- E-tablo yapıları çözüldü: MOB tablo-1 @0x6cf710 = anahtarlı SBOX prefiksi
  (K3=0xd3406c50, perm [0,3,2,5,4,7,6,9,8…]), tablo-2 @0x6d1ee0 = tam SBOX
  (K2=0xf974f27c), SING tablosu @0x7284aa = gerçek beklenen değerler; ana SBOX
  @0x1075d7e0 **256/256 sağlam** (kimlik permütasyonlu).
- HÜKÜM: görünen TÜM çekiler GEÇİYOR (rolling-anahtar her çeki noktasında doğru);
  **çatlak çekilerde DEĞİL — segment hash'leri doğrudan rolling-key'e karışıyor**
  (düz-metin beklenen-hash tablosu YOK: 512 E girişi ↔ 197 segment finali eşleşmiyor).
  → CRC tersine çevirmenin hedefi yok; çatlak lokalizasyonu anahtar-zinciri
  modellemesi gerektirir (yöntem hazır: keylog 162k güncelleme + update kaynak sınıflaması).
- Yöntem, crack-öncesi temiz kopya bulunursa ANINDA uygulanabilir durumda.

### 6) bold97 KÖPRÜSÜ + vid-IAT STATİK (V376-G aracı)
- `v376_bold97_kopru.py`: tohum-yakalama (bold97 yazmaç-tekniği) + tam-blob tarama +
  modül-bazlı import manifesti — yeni bir VMP 3.9.4 DLL'si için tek-komut pipeline.
- İki manifest üretildi (download/). Modül-gruplaması uzamsal yakınlıkça bulanık
  (kayıt zinciri şifreli); isim listeleri kesin.

## FAZ TABLOSU (V376 sonu — "kapalı" satırların açılışı)
| Katman | Singularity | Mobware |
|---|---|---|
| PE teşhisi + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi (CRC/segment/E/X/verdict) | %95 | %100 |
| Bütünlük GEÇİŞ (bu kopyada) | imkânsız-crack (+ uygulama-check'i de FAIL — kanıtlandı) | imkânsız-crack (kanıtlandı) |
| Statik imaj + VM giriş listesi | %90 | %90 |
| Handler taksonomisi | %80 | %80 |
| OEP | %100 — 0x1005F070 | %100 — 0x10009EB0 |
| Uygulama profili (statik istihbarat) | %85 → **%88** (+isim envanteri) | %85 → **%88** (+isim envanteri) |
| **Uygulama import mekânizması** | **— → %90** (isim tablosu TAM çözüldü: 444 isim/27 modül; CFG-slot yapısı net; kayıt-sırası devirt bekliyor) | **%80 → %90** (521 isim/23 modül + Y61 düzeltmesi: importlar sanallaştırılmış, manifest hazır) |
| **Runtime deşifre + IAT rebuild** | crack nedeniyle runtime kapalı; **statik yol AÇILDI** (isim envanteri + manifest = rebuild verisi) | aynı — **statik yol AÇILDI** (+ vid-IAT statik uygulandı) |

## KOŞU ENVANTERİ (bu tur — 6 koşu, ~28 dk saf x86 + statik dalgalar)
mname1 (MOB isim-avı: kernel32/ntdll yakalandı), mkdf1 (MOB KDF pencere+iz: döngü
çözüldü), skdf1 (SING KDF: SEED=0x343C3DC2), spiv1 (SING app-check PIVOT: EAX=0,
hash bölgesi), mpiv1 (MOB pivot — olay erken kesti), mpiv2 (MOB ana-init PIVOT: 4,5M
talimat) + offline analizler (çekü-delta üçlüsü, SBOX bütünlüğü, segment-beklenen
eşleştirme, FF15 sweep, CFG doğrulaması, isim taramaları, manifestler).

## SIRADAKİ ADIMLAR (V377)
1. **Kayıt-zinciri devirt'u**: isim→slot sıralaması (xor/not/neg/sub-3/xor-0x73
   rolling decode — keylog'la tohum durumu çözülebilir) → slot→API kesin eşleşme.
2. **Anahtar-zinciri modellemesi** (crack lokalizasyonu): 162.848 EBX güncellemesinin
   kaynak sınıflaması — segment hash'lerinin anahtara karışma noktası → ilk zehirli
   güncelleme → çatlak segment kümesi.
3. **Uygulama-check derinleştirme**: SING 0x1035f-0x1036c bölgesinin içeriği (hash
   algoritması + beklenen değerin konumu) — pivot + hedefli izlerle.
4. MOB ana-init'in savrulma noktası: hangi eksik durum (import çözümü mü, loader
   global'i mi) sıfır-atlamasına yol açtı → OK-yol bağımlılık haritası.
5. İmza-tabanlı çağrı-sitesi eşlemesi (CFG-hedef fonksiyonların API imzalarıyla
   eşleştirilmesi) — devirt öncesi pragmatik semantik.

## ALTYAPI (v373_diff.py'ye eklenenler — env-kapılı, geriye uyumlu)
- V376_NAMELOG (isim taşıyan API çağrılarında string dökümü), V376_KLO/KHI (pencere
  imaj-okuma kaydı), V376_PIVOT_EIP/PIVOT_AT (yapay çağrı + sentinel EAX yakalama)
- v376_* analiz scriptleri (12 adet): çekü taraması, üçlü delta, SBOX bütünlüğü,
  segment-beklenen, isim taraması, çift-DLL tarama, thunk yapı, bold97 köprüsü
