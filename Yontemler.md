# YONTEMLER.md — VMProtect 3.5.1/3.9.4 Tersine Mühendislik Yöntem Kumbaresi

**Kaynak:** 7 günlük sohbet (V301→V346, 23-29 Kasım 2026) + TersineCevirici projesi + GOD_SSS_TIER yamalı motor.
**Kapsam:** Bu belge, projede **kanıtlanmış** her yöntemi tek tek listeler. Hiçbiri teorik değil; hepsi bir turda koşulmuş ve sonuç sayısıyla doğrulanmıştır. Kural: ölçülmemiş yöntem "çalışıyor" sayılmaz.
**Kanıt arşivleri:** `download/v32x_kanit … v346_surum`, MyRepo, GOD_SSS_TIER_MVP_3.5.1_TO_VMP3.9.4, TersineCevirici repo.

---

## A) TESPİT / TEŞHİS YÖNTEMLERİ

### YÖNTEM A1 — İlk-bayt koruma teşhisi
**Ne:** Korumalı fonksiyonun ilk baytına göre koruma sınıfı ve çözüm stratejisi seçimi.
**Nasıl:** `E9` = mutasyon (jmp rel32 gövdeye), `E8` = sanallaştırma CALL-stub, `CC/00` = pack/empty, `FF25/FF15` = import thunk. + Bölüm tablosunda RSZ=0 kalıbı (sanal bölüm, içerik pakette).
**Kanıt:** TersineCevirici `teshis` komutu — mutation→"Mutasyon E9→0x62EB" ✓, ALL→"5/7 RSZ=0 + PACKER_INFO 5 akış" ✓ (V336).
**Uyarı:** Bölüm ADINA güvenme — isimler derleme-başı rastgele (`.FYP`/`.cqM`/`.vmp00`); RSZ kalıbı ve içerik imzasına bak.

### YÖNTEM A2 — Dedektör çıktısı = gösterge, kanıt değil
**Ne:** Packer Finder / VMPStatic gibi araçların "vX.X" teşhidi tek başına raporlanmaz.
**Nasıl:** Dedektör sonucu + ham bölüm tablosu (isim/VA/VSZ/RSZ) + içerik imzaları birlikte raporlanır.
**Kanıt:** V317-V318 — yamalı motor "3.5.1 algılanmayı bıraktı" ama asıl kanıt `.vmp0` + `0x68000020` bayrak paritesiydi.

### YÖNTEM A3 — Çoklu-koşu determinizmi
**Ne:** Aynı dosyanın/akışın deterministik olup olmadığının kanıtı → "dosya-içi mekanizma mı, dış-etki mi" ayrımı.
**Nasıl:** Aynı konfigürasyon N kez koştur/üretil; talimat dizileri karşılaştır. 2 farklı tohum tamamen farklı akış üretir (tohum-kanıt), koşu-içi akış dosya-başına determinist.
**Kanıt:** V320-V321; 9'luk giriş matrisi (EFLAGS × RCX × [RSP]) 9/9 aynı → antidebug değil dosya-içi mekanizma (V327).

---

## B) PACK / UNPACK YÖNTEMLERİ (LZMA + İMPORT + OEP)

### YÖNTEM B1 — LZMA formatını KAYNAKTAN oku (S1/S2 tarama hatası dersi)
**Ne:** VMProtect packer'ının LZMA akış formatı ALONE başlıklı DEĞİL.
**Nasıl:** 3.5.1 kaynağı `packer.cc/loader.cc`'den: props 5 bayt AYRI (0x5D, level=9, dictSize=1<<24), akış başlıksız ve BOYUT ALANI YOK (end-marker'lı). Statik imza taraması 13-baytlık ALONE başlığı aradığı için boş çıkar.
**Kanıt:** V328 — "S1/S2 boş çıkma nedeni" çözüldü; 4-5 LZMA akışı statik decode edildi.

### YÖNTEM B2 — PACKER_INFO tablosu bulma
**Ne:** Paketin dizini: `{uint32 Src, uint32 Dst}` 8-baytlık girdiler.
**Nasıl:** İlk girdi ÖZEL: Src=props_RVA, Dst=props bayt sayısı (5). Sonraki girdiler Src=RVA→Dst=bölüm RVA. Tablo dosyada DÜZ uint32 dizisi olarak durur; props imzası (`5D 00 00 10 00` civarı) tek aday bulunur → tablo ofseti oradan çözülür.
**Kanıt:** V328-V332: `@0x1164D4C` → 5 akış (.text/.rdata/.data/.pdata/.FYP). 3.9.4'te Dst'ler koşu-anı anahtarlı olabilir (statik decode 'Corrupt input' → B5'e bak).

### YÖNTEM B3 — İstatik dekompres pivotu (koşu-yaklaşımı 3 kez düşünce)
**Ne:** Emülatörde saatlerce koşmak yerine paketi statik çöz.
**Nasıl:** PACKER_INFO'daki Src'lerden akışları oku → props'u ilk girdiden al → `LzmaDecode(..., -1, ...)` (end-marker modu) → Dst bölümüne yaz.
**Kanıt:** V332: ALL-3.5.1 statik çözüldü; V334: 3.9.4 orijinal ALL aynı yöntemle — .text %88.1 birebir, farkların TAMAMI bilinçli kategori.
**Kural:** Aynı yaklaşım 3 kez başarısızsa yaklaşımı değiştir (V329-V332: 43+64 dk emülasyon kızakları → statik pivot → çözüm).

### YÖNTEM B4 — Known-plaintext import anahtarı saldırısı
**Ne:** Import şifresi (EncryptString) dosya-başına rastgele ama anahtar tek geçişte çıkarılabilir.
**Nasıl:** Bilinen bir DLL adı (ör. "KERNEL32.dll" — her import tablosunda var) şifreli hâlde bulunur; bilinen düz metnin 0/8/16/24. baytları (stratejik konumlar) anahtar dilimlerini verir → key tek geçişte türetilir. False-positive'e karşı **zincir-filtre**: ≥3 ardışık geçerli kayıt.
**Kanıt:** V333: 3.5.1 key=0xADF33A3C, 3.9.4 key=0x7114E936 (dosya-başına rand32 teyit); 5617-36.753 string çözüldü (DLL seti + anti-debug sürücüleri: sbiedll, Zw API'leri). İkinci key ORJ IMPORTPROTECTION'ta 0xE3AEAD25.
**Uyarı:** Anahtar her dosyada değişir — yöntem transferdir, anahtar değil.

### YÖNTEM B5 — İstisna-tabanlı unpacker teşhisi (AV-tuzağı)
**Ne:** 3.9.4 ALL'un emülatörde çözülemezliği antidebug DEĞİL — bilinçli null-okuma tuzağı.
**Nasıl:** `movzx r9d,[rdx+r9*2-0xf187d1a]` tipi `[base+idx*scale-K]` desenleri (idx·scale = sabit → EA=page-0) koşu-anında ACCESS_VIOLATION üretir; VEH istisna bağlamından değer üretip yığın-LUT'a (`mov r9d,[rcx+r9*4]`) indeksler. Emülatörde AV yok → yanlış LUT → `jmp r8` kızak.
**Kanıt:** V327 (6 emülatör + 9 matris) + V328 kaba kuvvet: sayfa-0'ı K ile doldur, 256 koşu → 58 kızaksız K'nın TAMAMI bit-3 set; K=0xE0/E8 → 7.5M talimat (21× normal).
**Alternatif:** statik `avtuzak-loader` taraması (TersineCevirici, V336: resmî ALL'da 40+ aday).

### YÖNTEM B6 — OEP doğrulama (32/32 ölçütü)
**Ne:** OEP iddiası tek tahminle değil, 32 noktalı doğrulamayla konur.
**Nasıl:** OEP bölgesindeki talimat baytları/başlangıç dizisi orijinalle 32/32 eşleşmeli. OEP=0x13B0 iki sürümde de aynı çıktı.
**Kanıt:** V333-V337: her unpack-tam koşusu "OEP 32/32" ile raporlandı (5 varyant kapalı döngü dahil).

### YÖNTEM B7 — .pdata (exception table) 3.9.4 farkı
**Ne:** 3.5.1'de .pdata kısmen düz; 3.9.4'te TAMAMEN şifreli (decode akışı rastgele görünümlü: `85 75 ca d6...`), loader koşu-anında yeniden yazar.
**Nasıl:** Statik unpack'te .pdata'yı orijinal iskeletten al (unpacked çıktıda böyle yapılıyor); koşu-anı şifresi araştırılırsa rolling-key v2 tasarımı WORKLOG'da.
**Kanıt:** V334 fark_351_vs_394.json.

---

## C) MUTATION DEVİRT YÖNTEMLERİ

### YÖNTEM C1 — İmza = opkod + RIP-göreli hedefin ÇÖZÜLMÜŞ ADRESİ
**Ne:** Mutasyon gövdesinden birebir çıkarma (42/42 talimat + 3/3 dal).
**Nasıl:** (1) Her-hiza Capstone decode (hatalı hizaya rağmen). (2) İmza eşleme: opkod + RIP-göreli hedefin çözülmüş adresi (disp baytları DEĞİL). (3) Derleyici-eşdeğer tanıma: `add rcx,rdx` ≡ `lea rcx,[rcx+rdx]`. (4) Junk sınıflandırma: ölü-yazmaç / ölü-bayrak / akış-jmp.
**Kanıt:** V324: 42/42 talimat, 3 dal, 9 RIP-hedef birebir; junk ~%55-60 sınıflandırıldı (kalanı engellemedi).

### YÖNTEM C2 — Oracle birebir doğrulama
**Ne:** Çıkarılan disassembly'nin doğruluğunun kanıtı.
**Nasıl:** Emülatör koşusu (Unicorn) ile doğal koşunun .data olay dizisi değer-değer karşılaştırılır. Orijinal referans (42 satırlık liste + golden değerler) şart.
**Kanıt:** V323: resmî 3.9.4 sanallaştırılmış MovePlayer 111.170 adım, 51 dispatch, 12/12 olay birebir; V326: 4 sanallaştırılmış varyant 42/42 satır iz-kanıtıyla üretildi.

---

## D) VIRTUALIZATION DEVİRT YÖNTEMLERİ

### YÖNTEM D1 — VM girişini bulma (sahte iç-köprü tuzağına dikkat)
**Ne:** Doğru vmenter noktası yanlış noktadan ayrı edilmelidir.
**Nasıl:** Gerçek vmenter deseni: `push r11; pushfq; movabs <anahtar>; test/jge` (3.9.4) — E8-CALL stub'ından gelir. İç-köprüler (ör. 0x1400CD444) sahte: "tutarlı" akış üretir ama konuk 0 olay.
**Kriter: 0 olay = aldatmaca; ≥1 olay = doğru yol** (V323'te doğdu, tüm sonraki turlarda kullanıldı).

### YÖNTEM D2 — VIP / dispatch / VM-yazmaç tespiti
**Ne:** VM mimarisinin parametreleri izden türetilir, sabit kodlanmaz.
**Bilinen değerler:** 3.5.1 motorumuz: VIP=RSI, VM-yığını=RDI, dispatch=jmp rbx (FF E3), VIP geriye-yürür. 3.9.4 resmî VIRT/ULTRA: **VIP=r11 İLERİ-yön** (V346 keşfi), E8-CALL stub girişi. 3.8.4 (reu kanıtı): dispatch=jmp rsi, VIP=r8 geriye, rolling-key=rbp, handler=[r11+rcx*8-0x40].
**Uyarı (B.6 kuralı):** işleyici tablosu SÜRÜMLER ARASI TAŞINMAZ; her sürümde yeniden türetilir.

### YÖNTEM D3 — Semantik zaman çizelgesi (dispatch-düzeyi iz)
**Ne:** Her dispatch'te 16 GPR + flags + RSP + yığın penceresi + VIP tüketimi dökümü → komutların VM izinden yeniden inşası.
**Kanıt:** V324-D, V326 (GODPLUS-1): 859 komutluk ULTRA dahil tüm varyantlar.

### YÖNTEM D4 — Süperoperatör/defüzyon farkındalığı
**Ne:** Aynı 42 satır, 4 farklı komut sayısına derlenir: VARSAYILAN 51, c100 8, ultra 859, ultra_c100 23 — füzyon dosya-başına parametredir.
**Durum:** Semantik çözüm KANITLI (7/7 + 14/14 olay birebir); otomatik talimat-düzeyi defüzyon (çoklu-etki işleyici bölme) HENÜZ kodlanmadı — açık eksik, dürüst işaretlendi.

---

## E) ANTI-ANALİZ ATLATMA YÖNTEMLERİ

### YÖNTEM E1 — TEB/PEB/Ldr/KUSER gerçek değerlerle kurulum
**Ne:** PEB-tabanlı anti-debug atlatma ortamı.
**Nasıl:** BeingDebugged=0, NtGlobalFlag=0, NtQueryInformationProcess(DebugPort)→0, gerçek Ldr listesi ve KUSER_SHARED_DATA değerleri emülatör belleğine kurulur.
**Kanıt:** V326 (A.6 negatif-kanıt): kurulunca FARK YOK → PEB-anti-debug YOK (yanlış teşhisi eleme yöntemi).

### YÖNTEM E2 — Negatif-kanıt yöntemi
**Ne:** Bir hipotezi çürütmek de kanıttır; deney matrisi kurulmadan neden iddia edilmez.
**Kanıt:** V327: "antidebug kaynaklı mı?" → 6 emülatör + 9 matris → HAYIR. Ders: yanlış teşhis bir tur yaktı.

---

## F) DİFFERENTİAL MOTOR ANALİZ YÖNTEMLERİ (V341-V346 — en yeni kumpas)

### YÖNTEM F1 — ORJ vs kendi çıktı bölüm profili karşılaştırması
**Ne:** "Aynı sonuç vermiyor" şikâyetinin nicelleştirilmesi.
**Nasıl:** İkili PE bölüm tabloları yan yana (VA/VSZ/RSZ + bayraklar); özellik-bazlı çıktı boyutları; ORJ ile oran.
**Kanıt:** V341: çıktılar ORJ'nin %42-51'i; V345-V346'da kök nedenler kapatıldı: memoryprotection ORJ 12.1MB / V341 6.1MB / V345 3.2MB / V346 11.8MB (%93).

### YÖNTEM F2 — Opcode dağılım profilleme (junk imzası)
**Ne:** ORJ VM kodunun komut profili → hangi koruma mekanizmasının ürettiği.
**Nasıl:** VM bölümlerindeki talimat dağılımı: ORJ %47 kısa 2-bayt ALU (add %30 + or %10 + adc %8 + sbb %5); ortalama 2.6B/komut. Bizim eski motor: 7-bayt rex81 imm32 × 338 tekrar.
**Kanıt:** V343-V345 — cpEncryptBytecode (lisans-kapılı) + cryptor tip eksikliği + junk profili = 5 kök neden.

### YÖNTEM F3 — Instances (vm_count) modeli
**Ne:** ORJ 3.9.4'ün etkili varsayılanı 2 VM kopyası; özellik başına ek instance ağırlıkları ölçülebilir.
**Nasıl:** vi=1/2/3/10 ölçekleme koşuları → kopya-başı artış (229-324KB); özellik ağırlıkları: memory +4.9, debugger +3.8, import +2.9, pack +2.3 instance.
**Kanıt:** V343-V346; **KRİTİK DERS: kalibrasyon bayraklı yapılıp varsayılan yolsuz teslim edilirse kullanıcı 3.2MB çöküşü yaşar (D1 hatası).**

### YÖNTEM F4 — FileStream/WriteToFile instrumentasyonu
**Ne:** "Çıktı neden bu kadar büyük?" sorusunun kesin cevabı.
**Nasıl:** Yazma çağrılarına stack-trace + boyut sayacı göm → 2.89MB'lık tek seferde dev yazmanın kaynağı `CommandBlock::WriteToFile` → 392.000 komut / 77.581 blok / `AddEndHandlerCommands` çiftleri.
**Kanıt:** V343 kanıt zinciri (entropi sanısı → çürütüldü → gerçek kök).

### YÖNTEM F5 — Kapalı döngü (kendi motorunun çıktısını kendi çözücünle doğrula)
**Ne:** Yamalı motor → pack'li çıktı → kendi unpack-tam → OEP 32/32.
**Kanıt:** V335 (ilk), V336 (5 varyant: et0/et1/pd0/pd1/de1 hepsi OEP 32/32), V346 (varsayılan koşu 11.8MB, wine'da Windows ikilisi aynı sonucu verdi).

### YÖNTEM F6 — K1 bayrak paritesi
**Ne:** Yama setimizin ORJ'ye yapısal yakınlığının ölçüsü.
**Kanıt:** V336: yamalı .vmp2 bayrağı 0x68000060 ≡ resmî 3.9.4 .cqM 0x68000060.

---

## G) MOTOR YÜKSELTME YÖNTEMLERİ (3.5.1 → 3.9.4)

### YÖNTEM G1 — Kaynak-fark eşlemesi (changelog + ikili gözlem)
125+ yama noktası: rastgele bölüm adı, VMVersion/Instances/Complexity, fonksiyon Complexity, RandomSeed (determinizm hatası + saveProject gömme tuzağı), Lua/konsol/Qt anahtarları, early-thunk (ioValueThunk biti 0x1000, -et), .pdata obfuscation (-pd), cpEncryptBytecode (-de), early-thunk K5 ailesi (0x105A/0x1E45 `48 8b 3d` → e8).
**Kanıt:** GOD_SSS_TIER repo (yama_kayitlari.json 125 nokta; V337'de 114/115 noktaları kapandı; ff25 35/35→0, e8 94→136).

### YÖNTEM G2 — Lisans-kapılı davranış keşfi
**Ne:** `cpEncryptBytecode` (core.cc:1802) yalnız `VMProtectGetSerialNumberState()==SERIAL_STATE_SUCCESS` + `#ifndef DEMO` altında → resmî 3.9.4'ün şifreli .FYP'si ile bizimki arasındaki anahtar fark. ORJ (lisanslı) her derlemede açık.
**Kanıt:** V337 nokta 115 (-de 1: 1.26MB→1.92MB, +%52) + V345 (kayıtsızda koşulsuz açıldı).

---

## H) ORTAM / DERLEME YÖNTEMLERİ

### YÖNTEM H1 — Root'suz MinGW çapraz derleme
`apt download` + `dpkg-deb -x` (sudo yok). GCC 14-win32 toolchain kullanıcı alanına. .gitignore notu: `*.zip/*.rar/*.exe/*.dll` engelleyebilir — web upload bypass'lar ama komit edilmez.
**Tuzaklar:** `stdio.h` symlink hedefi iki yerde dağıtım; `-include core/precompiled.h` ZORUNLU; `VMP_GNU_FORCE` ABI (HPROCESS int/void*); `strncpy_s` şablon çakışması (runtime/precommon.h:117 guard'sız — MinGW'de korumalı olmalı); `libgcc_s_seh-1.dll` → **-static şart**; lzma için `-D_7ZIP_ST`.

### YÖNTEM H2 — Qt 5.15 statik derleme (MinGW)
Debian'ın GCC14-yamalı 5.15.15'i (veya GitHub `v5.15.9-lts-lgpl`) — 5.15.2 açık kaynak GCC14 ile derlenmez (qfloat16/numeric_limits). GitHub tarball'da `.git` yok → configure syncqt'yi atlar → `mkdir .git` çözümü; syncqt `-outdir` çift-include tuzağı. wintab.h/pktdef.h stub'ları yazılır. QtHelp: qttools'tan + CamelCase forwarding header'lar üretilir.
**Süre:** ~25-30 dk (2 çekirdek); **ASLA /tmp'ye kurulmaz** (Hatalar.md B1).

### YÖNTEM H3 — Wine doğrulama
Kron4ek wow64 portable (32-bit) / Debian chroot wine64. Sandbox'ta wineserver kısıtı olabilir; seccomp 32-bit syscall'i engeller (32-bit PE dinamik testi sandbox DIŞINDA yapılmalı — dürüst sınır).

### YÖNTEM H4 — Yandex Disk public indirme
Public API: `https://disk.yandex.com.tr/public/api/download-url?public_key=<url-encoded>` → kısa ömürlü downloader URL → hemen indir. OAuth gerekmez (public linklerde); captcha çıkarsa aşma girişimi YASAK (V312 dersi) — kullanıcı arşivinden (localdekendimdenedim.rar) kurtarma.

---

## I) VERİ KURTARMA / DAĞITIM YÖNTEMLERİ

### YÖNTEM I1 — Git adli kurtarma
Silinen commit'ler anında yok olmaz: `git reflog`, SHA-fetch (kopuk 58 commit tek seferde), `rev-list --topo-order` segment analizi, orphan snapshot'ların `tarih/*` emniyet dallarına sabitlenmesi, Windows-uyumsuz yol filtresi (dosdevices `c:`), case-collision kontrolü.
**Kanıt:** V313 — 83 commit / 4559 dosya / livestep.cpp+py geri geldi.

### YÖNTEM I2 — Teslimat protokolü
>20MB = parçala + GitHub'a push + **kendi URL'inden geri indir + MD5 eşleştir**. "İndirilebilir" iddiası bu kanıtla yazılır (Hatalar.md B2).

### YÖNTEM I3 — chat.z.ai sohbet madenciliği (BUGÜN ÇÖZÜLDÜ)
`GET /api/v1/chats/{id}` → `resp['chat']['history']['messages']` (ağaç: id, role, timestamp, parentId — İÇERİK YOK). İçerik: `POST /api/v1/chats/{id}/messages/batch` gövde `{"ids":[...]}>` header `X-WebUI-CSRF: 1` → `resp['data'][id].content / content_blocks[{type: text|reasoning|tool_code|tool_result}]`.
**V344'ün "içerik sunucuda saklanmıyor" teşhisi YANLIŞTI** — bu endpoint ile 151 mesajın tamamı çekildi (bu belge böyle yazıldı).

---

## J) AÇIK EKSİKLER (dürüst envanter — kumbarada OLMAYANLAR)

1. **ULTRA derin-füzyon otomatik defüzyon:** semantik çözüm kanıtlı, talimat-düzeyi lift kodlanmadı (D4).
2. **İşleyici tablosu otomatik türetme** (B.6): sürüm-başına yeniden türetme yöntemi tarif edildi, evrensel çözücü değil.
3. **32-bit PE dinamik doğrulama:** sandbox seccomp engeli — Windows tarafında.
4. **ORJ ile bayt-düzeyi parite:** resmî 3.9.4 ikilisi Yandex captcha'sından inmediği için üretim-paritesi ölçülemedi (yalnız yapısal: bölüm profilleri, K1 bayrağı, boyut bandı %93-107).
5. **Junk'ın %40'ı sınıflanmamış** (C1) — MovePlayer'ı engellemedi ama büyük gövdede yavaşlatır.

---

## K) HIZLI BAŞVURU — "YENİ DLL VERİLDİĞİNDE" SIRASI

1. `teshis` → koruma sınıfı (A1) + bölüm tablosu dökümü (A2)
2. PACKER_INFO + LZMA statik dekompres (B1-B3) → .text doluluk %
3. İmport known-plaintext + zincir-filtre (B4) → IAT
4. OEP 32/32 (B6)
5. Mutasyonluysa: imza eşleme (C1); sanallaştırılmışsa: giriş keşfi (D1) + oracle (C2/D3)
6. AV-tuzağı şüphesinde: B5 + avtuzak taraması
7. Anlaşılmayan desen → kendi motorunda ÜRET (F5 kapalı döngü) → farkı izole et (F1-F4)
8. Teslimat: I2 protokolü; her adım WORKLOG + 3 kopya

---
*Bu belge Hatalar.md ile birlikte okunur. Kumbarezin ham kaynakları: YONTEM.md, TersineCevirici.md v3.0, 3_9_4_ALL.md v2.0, SOHBET_DERSLERI.md, WORKLOG/WORKLOG2 (§1-59), V338-V346 tur raporları.*
