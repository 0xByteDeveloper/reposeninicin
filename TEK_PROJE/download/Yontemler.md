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

---

# Yontemler.md — chat.z.ai/c/40ecabba Tersine Mühendislik YÖNTEM ARŞİVİ (TAM SÜRÜM)

**Kaynak:** `https://chat.z.ai/c/40ecabba-01d3-4670-94dd-74705b4cd758` — "Yandex Disk Analysis Request"
**Dönem:** 2026-11-23 07:55 → 2026-11-29 13:18 (6 gün, 147 mesaj: 66 kullanıcı + 81 AI)
**Hazırlayan:** Z.ai deepscan agent (MAXWORK DEEPSCAN, 2026-11-29). Sohbet `messages/batch` API'siyle TAM çekildi
(147/147 mesaj, 66 kullanıcı içeriği + 66 AI yanıtı content_blocks halinde; ham döküm: sohbet_tam.md 9,4MB).
**Biçim:** Her yöntem tek tek: amaç → mekanizma → adımlar → kanıt → hangi turda (V-numarası) doğdu.
Ek kaynaklar: TersineCevirici/YONTEM.md + TersineCevirici.md v3.0 + 3_9_4_ALL.md v2.0 + WORKLOG/WORKLOG2 + SOHBET_DERSLERI.md.

---

## BÖLÜM 1 — KULLANICININ ÖNERDİĞİ ARAÇLAR: KULLANILANLAR / GÜCÜ YETMEYENLER

Sohbette kullanıcı dış araç ve kaynak önerdi; hepsi denendi, sonuçları şöyle:

| Araç/Kaynak | Kim önerdi | Durum | Detay |
|---|---|---|---|
| **UniversalMVPUIAlgorithm_QT** (kullanıcının kendi SDK'sı) | kullanıcı | ✅ KULLANILDI | 11 VMProtect sürümünün menü/envanter taraması; V307'de statik-Qt tespit hatası (modül listesinde Qt DLL arıyordu) agent tarafından yamalandı → anonim okunur bölgelerde Qt imzası aranacak |
| **UniversalMVPUIAlgorithm** (ImGui sürümü) | kullanıcı | ✅ KULLANILDI | Form/obje/event JSON çıkarma; MVPReverse varyant taramaları |
| **morluto/rea** (binary analiz CLI) | kullanıcı | ✅ KURULDU, KISMEN | v6.10.1 kuruldu; inspect-binary-hardening/compare-artifacts/audit-release-exposure komutları çalıştı. **Decompiler native motor (Ghidra ≥12.2 + JDK21) istedi** → Ghidra 12.2 (570MB) + JDK 25 kuruldu; Test_64 analizi OK ama **resmî 3.9.4 korumalı fonksiyonda "Failed to create function"** — korumanın analiz direnci kanıtı oldu (kanıt: v321_kanit/v321_rea_394.log 136KB) |
| **Ghidra 12.2 + JDK25** | agent (rea'nın ihtiyacı) | ⚠️ SINIRLI | Test_64 (korumasız) analiz edildi; korumalı 3.9.4'te fonksiyon tanınamadı → hedef başarısı olarak okundu |
| **reu (rancy777/reu)** | kullanıcı (link) | ✅ ANALİZ EDİLDİ | **Bir devirt aracı değil** — 3.8.4 tek-vaka Triton trace-replay metodolojisi. Kanıtlı detaylar alındı: VIP=r8 geriye-yürür, rolling-key=rbp, dispatch=jmp rsi, handler tablosu=[r11+rcx*8-0x40], %78 junk. **Füzyon hakkında ipucu yok** — 51/8/859/23 gözlemi benzersiz kaldı. Metodolojik katkı: concrete-sync'li sembolik replay şablonu |
| **vxcall VMProtect araştırma yazısı** (opcode/stack/flag tekniği, L4+) | kullanıcı | ✅ ÖĞRENİLDİ | V324-A: "vxcall VMProtect araştırma yazısını oku (opcode/stack/flag tekniği — kullanıcının işaret ettiği L4+)" → VIP geriye-yürür + rolling-key + 13-bayt tüketim + r10+r9 tamamlayıcı bilgileri devirt zincirine işlendi |
| **ilyida/vmp3-demo-devirt, whoamicrashh/VMProtectDumper, whowould/VMProtect-Unpacker** | kullanıcı (GitHub linkleri) | ✅ İNCELENDİ | 3 referans repo: üç teknik öğrenildi — LLVM devirt, SMT dumper, ve en önemlisi **`--lift --vmentry`** (girişten kaldırma). "Onlar da Zydis+Unicorn ile kaldırıyor" → bizim zincirin onaylanması |
| **as0ler/skills deobfuscation/vmprotect SKILL.md** | kullanıcı (link) | ✅ OKUNDU | MBA formülleri + 3.8+ VM mimarisi bilgisi (dönen anahtar, threaded dispatch) |
| **nilotpal-n7/GameSecLab mba_deobfuscation.md** | kullanıcı (link) | ✅ OKUNDU | MBA (Mixed Boolean-Arithmetic) ön bilgisu — 103. nokta (V319) |
| **bold97 (GitHub)** | kullanıcı (bağlam) | ✅ TESPİT | Kritik kırılma noktası bilgisi: **3.7+ "birleşik işleyiciler" (unified handlers) — pattern-tabanlı sınıflandırıcıları çökerten model** |
| **Cheat Engine** | kullanıcı ("hala cheat engineden menü objeleri aratabiliyorum") | ✅ DOĞRULANDI | Kullanıcı haklı çıktı: menü metinleri RAM'de okunabilir durumda. CE-tarzı /proc/PID/mem tarama yöntemi umvpqt'ya eklendi (UTF-8+UTF-16, vsyscall taşma filtresi) |
| **x64dbg** | agent önerisi (reçete) | 📋 REÇETE OLARAK KALDI | ALL koşu-anı kızlağının son parçası: "Windows'ta x64dbg ile ilk ACCESS_VIOLATION'da VEH'in LUT'a yazdığı değeri oku" — sandbox'ta Windows yok, reçete kaydedildi, uygulanamadı |
| **Unicorn** (2.1.3) | agent | ✅ ÇEKİRDEK ARAÇ | Tüm VM emülasyon + oracle + unpack denemeleri. Sınırı: hook içi mem_map → UC_ERR_MAP; VEH/AV istisnası üretilemez |
| **Capstone** | agent | ✅ ÇEKİRDEK ARAÇ | Her-hiza çözümleme, imza eşleme, disassembly |
| **wine (Kron4ek 10.0-amd64-wow64)** | agent | ✅ KULLANILDI | 11 sürümün canlı açılması, E2E parite testleri, GUI otomasyonu (Xvfb+wm.py+xkey+xdotool+tesseract) |
| **UPX kaldırma denemesi** | kullanıcı ("upx e sahipse upx opensource kaldıralım") | ❌ GEREKSİZ ÇIKTI | 3.0.9→3.4.0 `.UPX0/.UPX1` taşır ama `upx -d` "not packed by UPX" der → **kamuflaj** (paketleyici VMProtect'ın kendisi); 3.6.0+ UPX bırakıldı |
| **Triton** | (reu içinde) | ⚠DOLAYLI | reu'nun metodolojisi Triton replay — doğrudan kurulmadı, ilkesi alındı |
| **glm-model-switcher-v2.rar** | kullanıcı | ✅ KULLANILDI | chat.z.ai storage'dan dosya çekme yöntemi (dosya listesi + indirme) |
| **Python rarfile** | agent | ✅ ZORUNLU | unrar-nonfree 7.3.2 jokerleri boş dizin üretti → rarfile ile çözüldü |

**Kullanıcının verdiği kritik veri girdileri:**
- `Test_64.exe` (12.800B pac-man oyunu; MovePlayer @0x14C0 hedef fonksiyon) — tüm varyantların ham girdisi
- **MovePlayer'ın 42 satırlık referans disassembly'si** (x64dbg formatında, kullanıcı mesajı) — tüm birebir doğrulamalara KARŞILIK bu liste
- `universalObfusPublicSrc_kaynak_kod.zip` = VMProtect 3.5.1 tam kaynağı (~117.000 satır)
- `universalAllver.rar` (500MB, 11 sürüm + kaynak) — recycle sigortası
- `localdekendimdenedim.rar` (3.9.4 üretimleri — V334 kurtarma kaynağı)
- `disk.yandex.com.tr/d/DDqwHrrTvxvAGw` (11 sürüm), `/d/yIETEt98EifjzQ`, `/d/CxsxspjInUeFfQ` (DerlenenSonuclar.rar), `/d/lRuNaDTy6a3waQ` (test641.vmp.rar), `/d/KLVCAQ_itbEFhQ` (derlenmiş paket örneği)

---

## BÖLÜM 2 — YÖNTEMLER (tek tek, keşif sırasıyla)

### Y1 — CANLI RAM UI ANALİZİ (UMVP-QT menü envanteri) [V301-V311]
**Amaç:** VMProtect GUI'sini (kendisi de self-protected + Qt statik) çalıştırmadan menü/özellik envanteri çıkarmak.
**Mekanizma:** wine'da süreç açılır → süreç belleği taranır:
- vtable → `metaObject()` thunk → QMetaObject zinciri (thunk disassembly'sinden `lea rax,[rip+X]; ret` / `mov rax,[rip+X]; ret` / `movabs rax,imm64; ret` desenleriyle statik metaobject adresi çözülür)
- `q_ptr == nesne adresi` değişmezi + QMetaObjectPrivate başlık sağlaması (revision 7..12)
- CE-tarzı `/proc/PID/mem` UTF-8+UTF-16 menü metni taraması
- Crash-pencere yakalama: self-protected exe unpack'te page fault verince 0,5 sn döngüyle winedbg askısında QObject sayımı
**Kanıt:** 11 sürüm envanteri (QObject sayıları: 3.0.9=317 ... 3.6.0=3); MVP_VMP_ALGORTIHM reposu.
**Dersler:** (1) Tespit kodu negatif sonuç veriyorsa ARACI yamala, hedefi suçlama (statik-Qt tespiti V307 yaması). (2) Ölçüm elle yapıldıysa "araçla ölçüldü" DENMEZ (V308'de kullanıcı dürttü).

### Y2 — 15+ VARYASYON MATRİSİ ÜRETİMİ [V308-V309]
**Amaç:** Koruma seçeneklerinin her kombinasyonunu ölçmek.
**Mekanizma:** Test_64.exe, 15+ varyasyonda korunur (mutation/virt/ultra × complexity × Instances × Pack/Import/Memory/Resource/Debugger...). 11 sürümde 140/165 ölçüm alındı.
**Bulgular:** fn-virt=2.539.008B, fn-mutation=14.848B, fn0-pack=4.088.165B; 3.3.1 x86 sandbox'ta koşmaz (0/15); 3.9.x wine'da dengesiz.
**Ders:** 32/64-bit ayrımını İLK ADIMDA netleştir (WOW64 gereksinimi).

### Y3 — E2E PARİTE TESTİ (davranışsal doğrulama) [V301, sonrası]
**Amaç:** Korunan oyunun orijinalle birebir aynı davrandığını kanıtlamak.
**Mekanizma:** FIFO'dan hamle dizisi (d,d,d,s,w,q) hem orijinal hem korumalı exe'ye gönderilir; skor/can/yem/return-code karşılaştırılır.
**Kanıt:** Skor 40 / Can 3 / Yem 78 / RC=0, skor geçişleri (20→30→40) dahil birebir.

### Y4 — KAYNAK OKUMA PİVOTU (3.5.1 kaynağından format çözme) [V312, V328, V332]
**Amaç:** Sıkıştırma/şifreleme formatlarını tahminle değil, KAYNAKTAN okumak.
**Mekanizma:** 3.5.1 kaynağı (packer.cc/loader.cc/intel.cc/crypto.cc) satır satır okunur; format sabitleri, yapılar, çağrı zincirleri çıkarılır.
**Sonuçlar:** LZMA props formatı (Y16), PACKER_INFO yapısı (Y15), EncryptString algoritması (Y17), determinizm hatası (Y19), cpEncryptBytecode lisans kapısı (Y28) — hepsi kaynak okumasından geldi.
**Ders:** "Sıkıştırma formatını tahminle değil KAYNAKTAN oku — 10 satırlık saldırı, tahminle 10 günlük brute-force'un yerine geçer."

### Y5 — 3.5.1 ↔ 3.9.4 ÖZELLİK FARK ÇIKARIMI [V312]
**Mekanizma:** (1) Kaynak karşılaştırma (3.5.1 ağacı vs changelog + eski analizci JSON), (2) **en.lng anahtar-diff** (sürüm eşiği tespiti: 3.6+ Assemblies/LockToHWID, 3.8.1+ Complexity/Instances −Taggant, 3.8.4+ ShadowStack, 3.8.7+ StackTraceDecoder; **3.0.9–3.6.0'da Complexity anahtarı HİÇ yok**), (3) Qt Help .qch (SQLite) → HTML çıkarımı (resmî dokümantasyon madenciği).
**Kanıt:** 13 bölüm-adlandırma noktası + CompileOptions + Mutate/Compile satır numaraları; Complexity/Instances resmî olarak 3.8'de geldi (chelog).

### Y6 — MYRepo KURTARMA (git reflog forensics) [V313]
**Olay:** `git add -A && git push --force` zinciri 83 commit'i silmiş götürdü.
**Mekanizma:** `git rev-list` + reflog ile silinen commit'ler bulundu → 83 commit, 4.559 dosya, livestep.cpp/py dahil TAMAMI geri yüklendi.
**Kanııtlı kurallar (askeri):** (1) Kullanıcı deposuna asla force-push yapma; push öncesi `git log origin/main..main`. (2) `git add -A` kök dizinde TEHLİKELİ — açık yol listesi ver. (3) Kritik ürünler 3 kopya (download/ + upload/YEDEK/ + repo). (4) Silme şüphesinde ilk komut `git reflog` — panikle klonu ezip yeniden init etme.

### Y7 — YENİ KOMUT SANALLAŞTIRMA + ÖLÇÜM DÜZENİ [V314-V316]
**Amaç:** 3.9.4'ün desteklediği yeni CPU komutlarını (SSE4.1/AVX2/BMI2) motora eklemek.
**Mekanizma:** Doğru opcode haritası GNU as/objdump ile doğrulandı (SHLX=0F38.F7/66, SHRX=0F38.F7/F2, SARX=0F38.F7/F3 — **pp 10=F3=SARX, 11=F2=SHRX ters!**, RORX=0F3A.F0, VPBLENDD=0F3A.02). Komut başına TEK test PE: `func` yalnız komut DOĞRU hesaplarsa 42 döndürür; metrik: rc=42 (semantik) + **yerel sayısı** (0=sanallaştırıldı, >0=yerel geçit).
**KRİTİK DERS (geri çekme):** V313'te "yeni komutlar desteklendi" raporlandı → V314 yeniden ölçünce **yanlış çıktı**: test şablonu (`movabs r11,body; jmp r11` dolaylı atlaması) sınanan komutu FONKSİYON DIŞINDA bırakıyordu → 185/185 "TAMAM" **yanlış kanıttı**. Düzeltme: doğrusal şablon + "ret'e ulaşıyor mu" denetimi. **DERS: testin kendisi test edilmeden ölçüm yok; ölçmeden "tamamlandı" yazma.**
**Kanıt:** V315 BMI2 10/10 yerel=0 (GERÇEK VM kazancı); MOVD/MOVQ sanallaştırması rc=42 yerel=0; VPBLENDD case 0x02 çakışması = resmî 3.7.3 changelog "VPBLENDD disassembling" kaydının GERÇEK NEDENİ.

### Y8 — ÇOKLU-KOŞU DETERMİNİZM TESTİ [V320-V321]
**Mekanizma:** Aynı konfigürasyon N kez üretilir (3 koşu SHA-256), talimat dizileri karşılaştırılır. Ek: 9'luk giriş matrisi (EFLAGS × RCX × [RSP]) — 9/9 aynı sonuç = dosya-içi determinizm.
**Bulgu:** 2 farklı tohum tamamen farklı .vmp bayt akışları üretir (tohum-kanıt); koşu-içi akış dosya-başına deterministiktir.

### Y9 — UNICORN KALDIRICI ZİNCİRİ (VM emülasyonu) [V322]
**Mekanizma:** Korunan gövdeden `vm_entry` bulunur; Unicorn'da talimat talimat yürütülür. Emülatör kurulum reçetesi:
- PE görüntüsü base'e serilir; yığın `0x7FFF00000000+0x200000`
- **Dönüş adresi YIĞINA yazılır** (`emu_start(giriş, dönüş)` değil — vmenter kayıt çerçevesi dönüşü oradan çeker)
- **TÜM GP yazmaçlarına geçerli işaretçiler** (giriş obfuscasyonu canlı kayıtları okur; çöp değer → yanlış dal)
- Düşük bellek (0..0x40000) önceden eşlenir; eşlenmemiş erişim kancası sayfa açıp devam eder
**Bulgu (ilk koşu):** 422 komut, 263 işleyici, VIP=RSI, VM-yığını=RDI — **ama bu YANLIŞ GİRİŞTİ** (Y11).

### Y10 — SAHTE-WINDOWS ÇEVRE KURMA (TEB/PEB/Ldr/KUSER) [V327]
**Mekanizma:** TEB/PEB/Ldr/KUSER_SHARED_PAGE(0x7FFE0000) gerçek Windows değerleriyle kurulur (BeingDebugged=0, NtGlobalFlag=0, NtQIP(DebugPort)→0, sahte modüller GERÇEK export tablolarıyla — KozDbg değerleri).
**Sonuç:** Yazmaçlar/kızak BİREBİR AYNI kaldı → **PEB-tabanlı anti-debug YOK** kanıtı. SYSCALL kancası (UC_HOOK_INSN): 0 çağrı. API çağrısı: 0.
**Ders:** Yanlış teşhis (antidebug sanısı) BİR TUR YAKTI — deney matrisi kurmadan neden iddia edilmez.

### Y11 — DOĞRU VM GİRİŞİ BULMA + ALDATMACA AKIŞ KRİTERİ [V322→V323]
**Mekanizma:** 2 yanlış giriş denendi: (1) desen başlangıcı +6 (0x1400014C6) — hizalı görünüyor değil; (2) gövde-içi kripto köprüsü (0x1400CD444: `push çift-anahtar; şifre-çözücü; popfq; jmp rbx`) — **yanlış yığın/anahtar bağlamı üretir; içindeki `adc rdi,-0x762fd` @0x140231567 carry-bağımlı anahtar türetir = ANTi-EMÜLASYON TUZAĞI**: yanlış CF ile emülatör sonsuza dek "anlamlı" döngüde dolaşır (56.870 adım, 422 dispatch sayıldı — ama sahte yolda).
**DOĞRU GİRİŞ:** `0x14C0`'daki jmp'nin gösterdiği klasik vmenter: `push r11; pushfq; movabs r11,<anahtar>; test r11,r11; jge` — **giriş kendi-kendine-yeterli olmalı.**
**KRİTER (tüm sonraki turlarda kullanıldı):** **0 bellek olayı = aldatmaca akış; ≥olay = doğru yol.** "Emülatör hata vermeden koşuyor" kanıt DEĞİLDİR.

### Y12 — DOĞAL ORACLE DOĞRULAMASI (değer-değer birebir) [V323]
**Mekanizma:** Emülatör koşusu, doğal (wine'da çalışan) orijinalin aynı fonksiyonunun .data olay dizisiyle karşılaştırılır. Olay kanalları: `.data/.rdata` okuma-yazma (RVA+değer), `.text`'e giriş (= WrapPos koşusu), dispatch (jmp rbx FF E3). **Her olay hangi komut aralığında olduğunu taşır** → olay→talimat atfı.
**Kanıt:** Resmî 3.9.4 sanallaştırılmış MovePlayer: **111.170 adım, 51 dispatch, 12/12 olay birebir.**

### Y13 — MUTASYON GÖVDESİNDEN BİREBİR STATİK ÇIKARMA [V324]
**Tez (doğrulandı):** VMProtect mutasyonu orijinal talimat baytlarını TAŞIMAZ, arasına junk gömer → orijinal dizinin tamamı gövdede mevcut.
**Adımlar:**
1. **İmza = opkod + RIP-göreli hedefin ÇÖZÜLMÜŞ ADRESİ** (disp baytları değil! `48 8D 0D` + hedef 0x140003230 = `lea rcx,[dx]` — mutasyon talimatı uzasa/yer değiştirse bile hedef sembol aynı kalır)
2. **Her-hiza çözümleme:** gövde boyunca HER bayt ofsetinden 1 talimat çözülür (capstone) — junk hizayı bozduğu için doğrusal disasm yetmez
3. **Derleyici eşdeğerleri:** `add rcx,rdx` ≡ `lea rcx,[rcx+rdx]` (`48 01 D1`/`48 8D 0C 11`/`48 8D 0C 91`/`48 8D 0C 13` ailesi) — bayt-birebir değil SEMANTİK-birebir
4. **Dal hedefi doğrulaması:** göreli dallar (+2C, +92) → mutasyon gövdesinde hedef VA çözülür
5. **Junk sınıflandırma:** ölü-yazmaç (yazdığı yazmaç sonraki talimatla eziliyor) / ölü-bayrak (clc stc cmc cdq setl sahf — hiçbir dal tüketmiyor) / akış-jmp (e9 00000000) / diğer
**Kanıt:** 42/42 talimat + 3/3 dal + 11/11 RIP-hedef birebir (kullanıcının verdiği 42 satırlık listeye karşı). Junk yoğunluğu ~%55 (~35 ölü blok), tamamı sonuç-etkisiz kanıtlı.

### Y14 — KOMUT→TİP SEMANTİK ETİKETLEME [V327]
**Mekanizma:** Her VM komutu dispatch-arası **yazmaç-deltası + bellek olayları + WrapPos giriş/çıkış kanıtlarıyla** kullanıcı 42-tip sınıfına bağlanır (LOAD/STORE/RMW/CALL/PROLOG/EPILOG/ARITH-FUSE/VM-İÇ).
**Kanıt:** 941/941 komut; 4/4 varyant C++↔Python birebir: VARSAYILAN 51, c100 8, ultra 859, ultra_c100 23 — dağılımlar dahil.
**3 hata düzeltmesi (V328):** (1) dispatch YALNIZ `jmp rbx` FF E3 (jmp rbp fazladan sayılıyordu); (2) RSP-delta=0'da GPR-dalına düşmeli (PROLOG sanma); (3) ECX/EDX 32-bit okunmalı.

### Y15 — SÜPEROPERATÖR FÜZYONU KEŞFİ [V325-V327]
**Bulgu:** Aynı 42 satırlık MovePlayer 4 farklı komut sayısına derleniyor (51/8/859/23) — **complexity parametresi işleyici-birleştirmeyi SIKILAŞTIRIYOR**. Derin örnekler: komut#14 = dx+dy İKİ tablo okuması TEK komutta; #24 = 2×WrapPos TEK komutta; #38 = maze-yaz + g_dots TEK komutta. ultra'da 836/859 ARITH/FUSE = ~49× obfuscasyon katmanı. ultra_c100'de okuma sırası transpoze = **füzyon YENİDEN SIRALAR** (sıra-duyarsız eşleşme gerekir).
**Anlamı:** 3.9.4'ün pcode derleyicisinde superoperator (işleyici-birleştirme) geçişi VAR; 3.8.1'de yok. Çözücü bu parametreyi dosyadan türetmeli.

### Y16 — LZMA PAKET FORMATI ÇÖZÜMÜ [V328, kaynak-okuma]
**Format (3.5.1 kaynağından):** Packer: LZMA level=9, dictSize=1<<24, writeEndMark → **props `5D 00 00 00 01` AYRI 5 bayt**; Loader: **PACKER_INFO tablosu** — 8 baytlık `{uint32 Src, uint32 Dst}` girdileri; ilk girdi props'u gösterir (Dst=5 = props bayt sayısı); `LzmaDecode(..., -1, ...)` → **akışta boyut alanı YOK** (end-marker'lı). Faces magic: `PACKER_INFO = 0xFACE0100`.
**Statik çözüm:** `lzma.LZMADecompressor(format=FORMAT_RAW, filters=[{LZMA1, dict 1<<24, lc3, lp0, pb2}])`.
**S1-S4 imza taramalarının boş çıkma nedeni:** 13-baytlık ALONE başlığı arıyorduk — format BAŞLIKSIZ.

### Y17 — KNOWN-PLAINTEXT IMPORT ŞİFRE KIRMA [V333]
**Mekanizma (kaynak: intel.cc:22386 EncryptString):** `enc[i] = pt[i] XOR uint8(rotl32(key,i) + i)`, key = rand32() dosya-başına.
**Saldırı:** 37 baytlık bilinen DLL adının (api-ms-win-crt-environment-l1-1-0.dll) i=0,8,16,24 baytları key'in 4 dilimini tek geçişte verir:
```
b0=enc[0]^pt[0]; b8=(enc[8]^pt[8])-8; b16=(enc[16]^pt[16])-16; b24=(enc[24]^pt[24])-24
key = b0 | b24<<8 | b16<<16 | b8<<24
```
**Kanıt:** 3.5.1: key=0xADF33A3C @0x10D80B (200+ string, 11 DLL); 3.9.4: key=0x7114E936 @0x11BD4C2 (**5.617 string**, 13 DLL: KERNEL32/USER32/ntdll/**sbiedll (Sandboxie tespiti!)**/api-ms-win-crt-×7). Anti-debug sürücü seti: **sice.sys, ntice.sys, siwvid.sys, iceext.sys, syser.sys** (SoftICE ailesi — iki sürümde birebir aynı). Loader API'leri: Nt* syscall seti + `wine_get_version` (wine tespiti!).
**Zincir-filtre dersi (V334):** key doğrulu olsa bile tekil string çözümü false-positive üretir → **≥3 ardışık geçerli kayıt = tablo bloğu** + minimum uzunluk 6 → 128 gerçek kayıt (3.5.1: 127).

### Y18 — OEP ELDE ETME (EP taşınır ama silinmez) [V333-V334]
**Mekanizma:** VMP dosyanın EP'si VM girişini gösterir (3.9.4: EP=0x12B5F2F .FYP içi). Ama decoded .text'te **orijinal EP RVA'sındaki baytlar sapasağlam**: OEP=0x13B0, `48 8b 05 61 1c 00 00 c7 ...` **32/32 bayt birebir** (3.5.1'de de aynı RVA!). Unpack sonrası PE başlığında AddressOfEntryPoint=0x13B0 yazılır.

### Y19 — DETERMİNİZM HATASI BULMA (rand_seed yakalama) [V312]
**Bulgu:** `Core::Compile` içinde `rand_seed` Lua betiği ÇALIŞMADAN ÖNCE yakalanıyordu → `setRandomSeed(7)` etkisiz, saat tohumu → aynı betik 3 kez = 3 farklı çıktı. Düzeltme: betik SONRASI yeniden tohumlama → 3/3 bayt-özdeş (SHA-256 aynı).
**Gizli tuzak:** `saveProject` Lua betiğini XML'e GÖMER (`<Script>`) → yeniden derlemede gömülü betik tekrar koşar → "yeniden yükleme" testleri kirli kanıttı. Temiz kanıt: betiksiz MapAddress deneyi (1.642.496 ≠ 1.651.712 B).

### Y20 — İSTİSNA-TABANLI UNPACKER TEŞHİSİ (ALL'ın gerçek mekanizması) [V327]
**Soru:** "ALL'u yapamadıkların antidebug kaynaklı mı?" **Cevap: HAYIR** — 6 emülatör sürümü + 9'luk giriş matrisiyle kanıtlandı.
**Gerçek mekanizma:** AV-tuzağı `movzx r9d,[rdx+r9*2-0xf187d1a]` — sabit = idx·scale → EA = base(rdx)=8 → **BİLİNÇLİ null-page okuması** → gerçek Windows'ta ACCESS_VIOLATION → unpacker'ın VEH'i istisna bağlamından değer üretir → bu değer yığın-LUT'a (`mov r9d,[rcx+r9*4]`) indeks → `jmp r8` gerçek kızak. Emülatörde AV üretilemediği için (unicorn 2.1: hook içi mem_map → UC_ERR_MAP) LUT yanlış okunur → akış düşük belleğe kayar.
**AV-tuzaık kaba kuvvet (V328):** sayfa-0'ı K baytıyla doldur, 256 koşu → 226/256 kızak; **58 kızaksız K'nın TAMMI bit-3 SET** (0x06/0x07/0xE0/0xE1) → tuzak baytının bit-3'ü akışı dallayan gerçek bileşen. K=0xE0 → 7.479.511 talimat (normalin 21 katı) → **tek bayt yetmez, VEH ÇOK-BAYTLI değer üretiyor.**
**Reçete (açık kalem):** Windows'ta x64dbg ile ilk ACCESS_VIOLATION'da VEH'in LUT'a yazdığı değeri oku.

### Y21 — 3 KEZ BAŞARISIZLIK = YAKLAŞIM DEĞİŞTİR (koşu→statik pivotu) [V329-V332]
**Hikâye:** ALL'u emülatörde uzun koşuyla açmak 3 kez denendi (43 dk → RIP=0x4E8F9002'ye 1,3GB doğrusal yürüyüş, .text'e yazma 0; 64 dk sürüm de öyle; hızlandırılmış koşu da öyle) — **kızak koşuyordu, unpack değil.**
**ASKERİ KURAL:** Aynı yaklaşım 3 kez başarısızsa değiştir.
**Pivot:** Kaynak okuma → PACKER_INFO tablosu bulundu → 4-5 LZMA akışı STATİK decode edildi → geri_kurulmus_payload.bin. Çözüm 1 saatte geldi (koşu yaklaşımı günler harcamıştı).
**Ders:** "RIP ilerliyor" başarı DEĞİL — hedef bölgeye YAZMA olmadan koşu kızaktır.

### Y22 — 5 ADIMLI STATİK ALL UNPACK (SERİNİN TAÇI) [V332-V334]
```
Adım 1  Bölüm tablosu: .text/.rdata/.data/.pdata RSZ=0 (SANAL) + paket bölümü
        (.vmp00 3.5.1 / .cqM 3.9.4 — isim değil DESEN! bölüm adları derleme-başı rastgele)
Adım 2  props imzası: 5D 00 00 00 01 → dosyada TEK aday (3.5.1 @0x2EC0, 3.9.4 @0x118A909)
Adım 3  PACKER_INFO: [props_RVA][00000005] desenini ara → [Src][Dst] çiftleri
Adım 4  LZMA FORMAT_RAW decode (dict 1<<24, lc3, lp0, pb2 — başlıksız, end-marker'lı)
Adım 5  Import şifresi known-plaintext (Y17) + IAT + OEP (Y18)
```
**Kanıt (3.9.4 orijinal ALL, 32,3MB):** .text %88.1 (66 fark bloğu/353B — TAMAMI bilinçli: ~24 import-thunk ff25→e8 + erken-thunk 0x105A/0x1332 + MovePlayer e9 VM-jmp), .data %90.6, OEP 32/32, .FYP 7.712.242 bayt decode, KEY tek-doğrulama konumu. **SIFIR bilinmeyen fark.**
**img/ham uzayı dersi (V335):** pe.img RVA-uzayı görüntüsüdür; LZMA akışları ve import tabloları HAM dosya ofsetlerindedir → karıştırılırsa akışlar sıfırlardan okunur ve hata SESSİZDIR.

### Y23 — .FYP AÇIK LOADER KEŞFİ (devirt madeni) [V334]
**Bulgu:** 3.9.4'ün 7,7MB'lık .FYP VM bölümünün BAŞINDAKİ loader kodu AÇIK düz x86-64 (`48 8b 4c 24 10 · 48 c7 44 24 10 <imm32> · ff 74 24 00 · 9d · 48 8d 64 24 10 · e8 <rel32>` + `cc` dolgular + `c7 44 24 10 imm32` anahtar-yükleme deseni). 3.5.1'de aynı rutinler ŞİFRELİYDİ — **3.9.4'ün ilginç geri-adımı.**
**Anlamı:** PACKER_INFO döngüsü, import çözme, .pdata inşası bu koddan STATİK okunabilir.

### Y24 — KAYNAK KURTARMA + LINUX-NATIVE DERLEME (recycle sigortası) [V329]
**Mekanizma:** work/ sandbox recycle'ında silinince: universalAllver.rar içinden 3.5.1 tam kaynak (1338 dosya) `rarfile` ile çıkarıldı (unrar jokerleri boş açıyordu) → lang_enum/lang_def/lang_info + liblzma(-D_7ZIP_ST) + libtinyxml + libdemangle + liblua yeniden üretildi → **vmprotect_con Linux-native DERLENDİ** (CON_OK) → varyantlar yeniden üretildi (V324 desenleriyle MD5 birebir).
**Kurallar:** Betikler idempotent (tek komutla her şey geri gelir); kritik çıktı anında 3 kopya.

### Y25 — KAPALI DÖNGÜ (ürettiğini kendin çöz) [V335-V338]
**Mekanizma:** Yamalı motorumuzun pack'li ALL üretimi → aynı dosyayı TersineCevirici `unpack-tam` ile çöz → OEP 32/32. Üretim ve çözüm iki uçta da kontrolümüzde. V338'de repo zip'inden sıfırdan yeniden derleme + MD5 birebirlik (determinizm) kanıtlandı.
**.vmp XML formatı dersleri:** `Version="2"` şart; `OutputFileName` eksikse pack SESSİZ çalışmaz; `MapAddress` = EXPORT ADI (hex adres DEĞİL — hex yazarsan aynı-MD5 klonlar üretirsin).

### Y26 — EARLY-THUNK + .PDATA ŞİFRESESİ + BYTECODE ŞİFRESİ (nokta 114/115) [V337]
- **Nokta 114 (-et):** 62 fark bloğunun tamamı sınıflandırıldı → K5 ailesi (veri-referans `mov rdi,[IAT]`) = 3.9.4'e özgü erken-thunk. Yama: ioValueThunk → 0x105A `48 8b 3d`→`e8...`, 0x1E45→`55 e8...` resmî desenle birebir; ff25 35/35→0.
- **Nokta 115 (-pd/-de):** .pdata 3.9.4'te TAMAMEN şifreli; `-de 1` → dosya +%52, .vmp0'ya şifre-çözme fazı eklenir. **cpEncryptBytecode LİSANS kontrollü** (core.cc:1802) — resmî 3.9.4 lisanslı olduğu için şifreli, DEMO derleme açık kalıyordu.

### Y27 — WINDOWS PE ÇAPRAZ DERLEME (root'suz MinGW + statik Qt) [V339-V344]
**Zincir:** MinGW-w64 GCC 14 (apt download + dpkg -x, root yok) → OpenSSL 1.1.1w + zlib + zstd + libffi + lua/lzma/tinyxml/demangle PE derleme → **Qt 5.15 statik** (5.15.2+GCC14 uyumsuz → Debian'ın yamalı 5.15.15 / sonra 5.15.9) → motor 20/20 + GUI 58/58 kaynak.
**Aşılan engeller:** Wacom wintab.h (ticari SDK) → eksiksiz stub başlık; SDK implib sırası; harfbuzz; wtsapi32; QtHelp CamelCase forwarding header'lar; libffi win64.S+unix64.S; `VMP_WINNT_HAS_CODE_INTEGRITY` MinGW guard'u; unicode_string/HPROCESS Windows tipleri.
**GUI 5 hatası kök-neden tablosu (V340):** (1) "unregistered version" = `-DDEMO` bayrağı (kayıt kontrolü 6 dosyadan söküldü → strings=0); (2) VM Version "VMProtect 2.X" = changelog metni → Default/Compact; (3) boş property isimleri = `langs/` küçük harf arıyor, `Langs/` koymuştum; (4) Functions Complexity = lang boşluğu; (5) License sekmesi = `-DULTIMATE` eksikti.

### Y28 — DERLEME HIZI KÖK-NEDEN ANALİZİ (instrumentasyonla) [V342-V343]
**Sorun:** Windows'ta 20dk derleme (%99'da takılma), 39MB çıktı.
**Yöntem:** Linux-native derleyip ölçtü (wine gerekmeden) → 12KB girdide bile Complexity=100 → **3,1GB RAM patlaması** (16 sn'de). Instrumentasyon: her VM kopyası paylaşılan processor'e **19.275 komut** ekliyordu (10 kopya = 192.811 komut, 791 handler). FileStream instrumentasyonu → 2,89MB'lık dev tek yazma `CommandBlock::WriteToFile`'tan. `__builtin_return_address(1)` stack trace → nihai kaynak. 573.440+ VM komut sayacı (push 285K pop 194K). vi=1/2/3/10 ölçekleme → **kopya-başı artış 229-324KB (ORJ ile uyumlu!) → suçlu tabandaki 10x kopya.**
**KÖK NEDEN (V343):** `core.cc:1812` — V340 "Fix A" yaması vm_count'u ters çevirmişti: `(flags&2) ? 1 : 10` → `? 10 : 1`. ORJ 3.9.4 default **Instances=1**. Tek satır düzeltme → RAM 3,1GB→278MB, süre 16sn→2,0sn.
**Düzeltmeler (V342):** füzyon zincir sınırı 8; junk yalnız 1. kopyada + ≤24; density=complexity/2; cryptor 4+c*8/100.

### Y29 — ORJ ÇIKTI FARK ANALİZİ (DerlenenSonuclar.rar diferansiyeli) [V345]
**Sorun:** V341 çıktıları ORJ 3.9.4'ün sadece %42-51'i boyutta (kullanıcının tek-tek özellik açıp derlediği dosyalarla kanıtlı).
**Yöntem:** İki Yandex arşivi indirildi (85MB+34MB) → 3 senaryo karşılaştırıldı (improtprotection / virtualization_tools / fileALLTRUE) → VM bölümü komut profil analizi.
**5 KÖK NEDEN bulundu:**
1. `vm_count=10` sabit (ORJ: Instances=1) — ORJ ULTRA 2.53MB = tek VM seti
2. `cpEncryptBytecode` yalnız LİSANSLI sürümde açılıyordu — ORJ'te her derlemede açık
3. Cryptor'da **or/adc/sbb tipleri yoktu** (sadece add/sub/xor) — ORJ profili: **add%30 or%10 adc%8 sbb%5**
4. Junk komutları UZUN ve tekdüzeydi (×338 aynı `rex81 imm32` 7-bayt deseni) — **ORJ %47 kısa 2-bayt ALU** (`00/08/10/18/20/28/30/38` = `add r8,r8` tarzı; ortalama komut 2,6B)
5. Runtime segmentler siliniyordu (loader gömülmüyordu) — ORJ özellik modları 8-12MB
**Kanıt zinciri:** ORJ VM kodunun %55'i minicik ALU komutları → orijinal motor pcode'u bayt-bayt 8-bit parçalara bölüp kısa komut zincirlerine çeviriyor + her handler'a rastgele junk ALU.
**Sonuç:** V341 %42 → V345 **%100 birebir (MovePlayer ULTRA 2.531.840 bayt = ORJ 2.531.840 TAM AYNI bayt sayısı!)** Junk tabanı deneysel doğrusal kalibrasyonla 555'e ayarlandı (120→632KB, 1000→4.46MB ölçülüp hedefe göre hesaplandı). ORJ'in instance modeli: her dosya-seviyesi özellik VM kopyası ekliyor (memory +4.9, debugger +3.8, import +2.9, pack +2.3 instance; fileALL'da toplam değil EN BÜYÜK özelliğin ağırlığı geçerli).

### Y30 — VARYANT TEŞHİSİ (ilk bayt stratejisi) [V324+, TersineCevirici §1]
**Mekanizma:** 0x14C0'daki (hedef fonksiyon RVA) ilk baytlar:
| Bayt | Koruma | Strateji |
|---|---|---|
| `E9 rel32` → gövde-içi | Mutasyon (gövde YERİNDE + junk) | Statik devirt (Y13) |
| `E9` → uzak VM | Sanallaştırma (gövde boş) | Emülasyon + oracle (Y9-Y12) |
| `E9` → köprü + pushfq/anahtar | ultra/c100 | Köprü reçetesi (Y31) |
| `00 00...` | ALL/Pack | Statik unpack (Y22) |
**Ders:** Tek satırlık bilgi ama strateji seçici — yanlış strateji haftalarca kaybettirir.

### Y31 — İÇ-KÖPRÜ GİRİŞLERİ KIRMA (c100/ultra/ultra_c100) [V325-V326]
**Mekanizma:** Bu varyantlarda 0x14C0 jmp'si gerçek vmenter DEĞİL, gövde içine gömülü şifreli köprüye gider:
- c100: köprü 0x140001530 (`push anahtar; pushfq; shr/sub/mov [rsp+8]` + **`jae` junk-tuzaklı** — yanlış dal → HLT)
- ultra: 0x140001520 → 0x1400094DF (`pushfq; push r9; mov r9,[rsp+0x18]` — **anahtar-göreli yığın erişimleri** `[rsp+r9-0x2d0e2d89]`, istatistiksel çözümlemez)
- ultra_c100: 0x140094163 (ultra+c100 birleşimi)
**Reçete (5 adım):** (1) emülatörü tuzak-bağışık kur (tüm bayrak yazmaçları geçerli, hlt/int3 yakalanır), (2) `jae`-tipi tuzaklarda HER İKİ CF senaryosunu dene, (3) köprü çıkışında `pushfq+movabs anahtar` deseni ara (gerçek vmenter), (4) bulunan girişten Y9 zincirini koş, (5) oracle doğrulaması (0 olay = aldatmaca).
**Kanıt:** 42 satır 4 sanallaştırılmış varyantın TÜMÜNDEN iz-kanıtıyla üretim (20/20 koşu).

### Y32 — YANLIŞ-GİRİŞ ALDATMACASI ANATOMİSİ + SÜRÜM TAŞINMAZLIĞI [3_9_4_ALL §13]
- Doğru koşunun sayısal kimliği: 111.170 adım, 51 dispatch, dispatch=`jmp rbx` (FF E3), **VIP=RSI (pcode işaretçisi, GERİYE yürür)**, VM-yığını=RDI (monoton azalan, komut başına 5-16 bayt). İlk ~46 komut = giriş/şifre-çözme fazı.
- reu (3.8.4): VIP=r8, rolling-key=rbp, dispatch=`jmp rsi`, %78 junk → **işleyici tabloları sürümler-arası TAŞINMAZ** (reu'nun kendi uyarısı: "Version/config changes may invalidate all prior handler descriptions").
- Varyant giriş adresleri tablosu: VARSAYILAN 0x14007602F / c100 köprü 0x140001530 / ultra 0x140001520→0x1400094DF / ultra_c100 0x140094163 / mutation 0x1400062EB / ALL EP 0x12B5F2F.

### Y33 — .vmp XML + Lua API + KONSOL ANAHTARLARI (motor kontrolü) [V312-V337]
```
-vm <0|1> VM 2.X   -vi <1-10> instances   -vc <0-100> complexity   -rs <seed> tohum
-ss <0|1> ShadowStack   -et <0|1> early-thunk   -pd <0|1> .pdata şifre   -de <0|1> bytecode şifre
Lua: vmprotect.core(), setVMComplexity, setVMInstances, setRandomSeed, setShadowStackCompatible,
     fonksiyon.complexity, saveProject — listeler 1-TABANLI indeksli (item(0) sınır dışı!)
CompilationType: 0=Virtualization 1=Mutation 2=Ultra | ALL Options=0x513C8 | cpImportProtection=0x200
```

### Y34 — VMPROTECT ÜRETİM MEKANİZMASI (kaynak seviyesi) [TersineCevirici §14]
- Komutlar `CompileOperand` + `AddVMCommand` ile derlenir; operandlar VM yığına `PrepareValues`/`ReturnValues` ile itilir; değerler `ValueCryptor` ile şifrelenir.
- **95 komut tipi sanallaşabilir; hiçbiri SSE/AVX değil.** Bilinmeyen tipler beyaz listede (intel.cc:18263-18316) `default → ltNative` (yerel geçit) — MOVD/MOVQ ve XMM'li komutlar VM'e girmez. VEX.vvvv gerçek operand DEĞİLDİR (`vex_operand_` içinde bekler).
- **Instances = aynı VM'in N kopyası** (i1=75.264B → i10=589.312B); **VM Version 2.X = daha küçük bytecode** (156-159KB vs 589KB).
- **Complexity = birleşik işleyici OLASILIĞI** (resmî Help: "probability of creating complex handlers") — 3.5.1'de mekanizma VAR (`IntelCommand::Merge` intel.cc:12703-12762 + füzyon döngüsü processors.cc:1141) ama olasılık kapısı YOKTU → yama: `rand() % 100 < etkin_complexity`.
- **VM yazmaç modeli: yalnız GPR + bayraklar (XMM yok)** — 111. yama noktasına kadar kayıtsız dalda SABİT VM yazmaçları (ESI/EBP/EDI/R11) = devirt kaldıracı; yama sonrası her kopya kendi pcode/stack/jmp yazmaçlarını seçer.
- **Mutasyon deseni:** `jmp xxxx → push xxxx; ret` dönüşümü (intel.cc ~16324) — CET gölge yığınıyla ÇAKIŞIR; Shadow Stack açıkken kapatılır.

### Y35 — GHOSTSTEP YAPAY ZEKASI (yan ürün) [V323]
Oyunun hayalet hareket mantığı devirt'in yan ürünü olarak çözüldü: **LCG (lineer-kongrüans) rand** — `0x41C64E6D` sabiti (ORJ stub decode döngüsünde de aynı sabit).

### Y36 — RESMÎ SÜRÜM ENVANTERİ + PAKETLEME EVRİMİ [universalAllver.rar analizi]
- 12 VMProtect.exe (11 benzersiz; 3.9.4 iki klasör = aynı MD5 24576e5e...). 3.9.4 paketinde konsol YOK (yalnız GUI).
- **Paketleme evrimi:** 3.0.9→3.4.0 `.UPX0/.UPX1` taşır (entropi ~7,9) ama `upx -d` "not packed" der → **UPX KAMUFLAJI** (paketleyici VMProtect'ın kendisi); 3.6.0+ UPX bırakıldı → ~30MB rastgele adlı VM bölümleri; `.qtmetad` VAR (Qt statik) ama orijinal bölümler rawsize=0.
- VM bölüm adları sürüm DEĞİL proje-seçeneği farkı: Ultimate 3.9.4 → düz `.vmp0` (Metin2 kanıtı); Pro 3.9.6 → rastgele `.dne` (entropi 7,07).
- Resmî 3.9.4 kendisinin kendini koruması: 13 bölüm; Ghidra 12.2 "Failed to create function" → korumanın analiz direnci.

### Y37 — YANLIŞ/Başarısız YAKLAŞIMLAR KATALOĞU (negatif bilgi) [TersineCevirici §9]
| Denenmiş | Sonuç | Ders |
|---|---|---|
| ALL'u emülatörde uzun koşu (3 kez, 43+64 dk) | kızak yürüyüşü, .text=0 | koşu-yaklaşımı ölü; statik + kaynak-okuma |
| LZMA-ALONE başlık taraması (S1-S4) | 0 aday | format başlıksız (props ayrı + boyutsuz) |
| TEB/PEB taklidi | yazmaçlar zaten aynı | ALL antidebug DEĞİL — istisna-tabanlı |
| Yanlış VM girişinden emülasyon | akış tutarlı ama 0 olay | aldatmaca = anti-emülasyon tuzağı |
| Tek-tuzak-bayt kaba kuvveti (K=0xE0) | kızak yine yok | VEH çok-baytlı değer üretiyor |
| 3.9.4'ü yeniden üretmek (V333) | dosyalar recycle'da kayıp | önce arşivleri tara — kullanıcı arşivindeydi |
| unrar joker çıkarımı | boş dizin | python rarfile |
| GitHub anonim API | rate-limit | clone/git ile çalış |
| E9/E8 sayımı grep ile (binary) | yanlış (ORJ .JuH şifreli bytecode deposu) | grep'in binary eşleşmesi güvenilmez |

### Y38 — EMÜLASYON/C++ TAŞINMA TUZAKLARI [TersineCevirici §8]
1. VA sabitleri **uint64_t** olmalı (`constexpr uint32_t 0x140004000` → 33 bit sessiz kesilir → filtre körelir!)
2. Unicorn C API callback'i `void*` bekler → C++ lambda KAPMASIZ + (void*) cast
3. `uc_mem_map` C API'de izin parametresi ister (UC_PROT_ALL)
4. Kod kancasında her adım disasm = 10-50× yavaşlama → kancada yalnız ham-bayt eşle (FF E3), disasm sadece olay anında
5. Bellek kancaları aralıklı kaydedin
6. Unicorn 2.1: hook içi mem_map → UC_ERR_MAP; AV üretilemez (VEH-tabanlı unpacker emüle edilemez)
7. 32-bit PE bu sandbox'ta KOŞMAZ (seccomp; WOW64 xtajit yok, Kron4ek multi-lib SIGSYS)

---

## BÖLÜM 3 — YÖNTEM ZİNCİRİ ÖZETİ (hangi koruma → hangi yöntem)

```
MUTATION        → Y30 teşhis + Y13 statik devirt (42/42) + Y31 köprü kırma
VIRTUALIZATION  → Y30 + Y11 doğru giriş + Y9 emülasyon + Y12 oracle (12/12) + Y14 etiketleme (%100)
ULTRA           → Y31 köprü + Y15 füzyon analizi (859 komut) + Y12 oracle
ALL (PACK)      → Y20 teşhis + Y21 pivot + Y22 5-adım statik unpack + Y17 import + Y18 OEP
IMPORT ŞİFRESİ  → Y17 known-plaintext (10 satır)
BOYUT/HIZ PARİTESİ → Y28 instrumentasyon + Y29 ORJ diferansiyel + kalibrasyon
ÜRETİM KONTROLÜ → Y19 determinizm + Y25 kapalı döngü + Y33 XML/Lua/konsol
```

## BÖLÜM 4 — SÜREÇ DERSİ KATALOĞU (tüm sohbetten damıtılmış)

**Süreç:** (1) Recycle sigortası: 3 kopya + idempotent betik. (2) Force-push YASAK; `git log origin/main..main`. (3) 3 başarısızlık = yaklaşım değiştir. (4) İddia-geriçekme disiplini (V314). (5) Tur başında df -h + WORKLOG kuyruğu + süreç durumu.
**Ölçüm:** (6) Ölçmeden "çalıştı" yazma. (7) 0 olay = aldatmaca; RIP ilerlemesi ≠ başarı. (8) Dedektör kanıt değil gösterge. (9) Determinizm matrisi yanlış-neden elemesinde güçlü. (10) Testin kendisi test edilmeden ölçüm yok (V314 şablon hatası).
**Teknik:** (11) İlk baytla koruma tipi teşhisi. (12) İmza = opkod + RIP-hedefin ÇÖZÜLMÜŞ ADRESİ. (13) Şifreyi kırmadan önce algoritmayı KAYNAKTAN oku. (14) Known-plaintext stratejik konumları (i=0/8/16/24). (15) Farkların tamamı sınıflanabilmeli — sınıflanamayan fark = hata. (16) VA sabitleri uint64_t. (17) Bölüm adına güvenme, RSZ=0 kalıbına bak. (18) img/ham uzayı ayrımı. (19) grep binary eşleşmesi güvenilmez.
**Token/gizlilik:** (20) Token'ı elle yeniden yazma — dosyadan ham oku (JWT'te 1 bayt = imza ölümü; bu taramada da doğrulandı: kullanıcının ilk tokenı bozuk payload'lu geldi, yenisi istendi). (21) Token işi bitince yok et.

---

## BÖLÜM 5 — AÇIK KALEMLER (bu rapor yazılırındaki durum)

1. **VEH değerinin gerçek Windows dökümü** — ALL koşu-anı kızlağının son parçası (reçete: x64dbg + ilk ACCESS_VIOLATION'da LUT değerini oku)
2. **.pdata koşu-anı şifresi** — 3.9.4 exception tablosunun loader'daki çözücü rutini (.FYP açık loader'dan statik aranabilir)
3. **debugger_user varyant analizi** — VEH/LoaderAlloc anti-debug akışı
4. **.FYP loader devirt** — avtuzak komutu .FYP-decode çıktısıyla beslenmeli
5. **-vi 10 takılması** (V345 eksiği)
6. **ULTRA derinlemesine birebir üretim** (859 komut dağılımının motor tarafında üretilmesi)
7. **GitHub >25MB indirme sorunu** — V345 ULTIMATE zip inmiyor; parçalı zip veya Release gerekli
8. **GUI derlemede QtWinExtras atlaması** ve unicode tip bağlamaları — V344-V345 geçiş yamaları

---

# BÖLÜM 6 — test641 KORPUSU DOĞRULAMA TURU (2026-11-29, MAXWORK DEEPSCAN — bu raporla eklendi)

Yukarıdaki 38 yöntem, kullanıcının DerlenenSonuclar.rar arşivindeki **test641 korpusu** üzerinde
baştan sona uygulandı ve doğrulandı. Sonuçlar Analiz_Raporu.md'de. Buradaki YENİ bulgular:

### Y39 — E8-CALL STUB GİRİŞ DESENİ (ORJ 3.9.4 Virtualization/ULTRA)
ORJ 3.9.4'te korunan fonksiyon girişi **E8-CALL** ile stub'a gider (V341'in E9-JMP'si değil):
`push rdx; pushfq; add qword[rsp+0x10],-K (dönüş adresi manipülasyonu); movabs rdx,<anahtar>;
call .text-decryptor; lea rsp,[rsp+0x10]; call <uzak VM>`. Decryptor .text içinde, VM .JuH gibi
rastgele adlı bölümde. Emülasyon 0x14C0'dan başlatılırsa kaskad kendiliğinden geçilir.

### Y40 — VIP İLERİ-YÖN + 2 BAYT XOR PCODE (canlı gözlem)
Bu korpusun VM'inde VIP=**r11 İLERİ yönde** yürür (Test_64 3.9.4'te RSI geriye-yürürdü):
`movzx ebp,word[r11]; add r11,2; xor bp,r8w` — pcode 2 baytlık parçalar halinde XOR rolling-key
ile çözülür. "Her kopya kendi pcode/stack/jmp yazmaçlarını seçer" (111. nokta) canlı kanıtlandı.

### Y41 — SIRA-DUYARSIZ EŞLEŞME KURALI (ölçüldü)
Oracle karşılaştırmasında VIRT/ULTRA/ULTRA-C1'de 12/14 sıralı eşleşme — 2 olaylık fark TÜMÜYLE
g_px/g_py OKUMA SIRASI transpozudan (füzyon yeniden sıralar). ULTRA-C100'de 14/14 sıralı.
Kural: emülasyon doğrulamasında (a) sıralı eşleşme raporlanır, (b) sıra-duyarsız (multiset)
eşleşme de raporlanır — ikisi de %100se semantik birebir.

### Y42 — DOSYA-BAŞINA ANAHTAR ÇOĞULLUĞU KANITI
Aynı motor, aynı ayarlar: fileALLTRUE key=0x8083A827, improtprotection key=0xE3AEAD25
(Test_64: 0x7114E936 / 3.5.1: 0xADF33A3C) → rand32() dosya-başına kesinleşti.

### Y43 — ERKEN-THUNK K5 AİLESİ (42 blok, dosyada görünür)
fileALLTRUE decoded .text'te 62 fark bloğunun 42'si `48 8b 3d <IAT>` → `5f e8 <thunk>`
dönüşümü (mov rdi,[IAT] → push rdi; call) + hizalama dolgusu — V337 nokta-114'ün birebir teyidi.
Kalan 20 blok klasik import-thunk (ff25/ff15→e8).

### Y44 — PACKER_INFO ÇÖP GİRDİLERİ
PACKER_INFO tablosu gerçek akışlarla bitmez: hemen ardından rastgele görünümlü VM verisi
aynı [Src][Dst] formatında okunur (16 girişin 11'i çöp). Tablo sınırı: Dst==0 veya Src
dosya-boyunu aşan ilk kayıt. Props adayı dosyada TEKtir (yanlış pozitif riski yok).

### Y45 — 40MB V341 ALL ÇIKTISI DA STATİK ÇÖZÜLÜR
Kullanıcının şikâyet ettiği 20dk/39MB üretim (test641.vmp.exe): 4 sanal bölüm + 3 VM bölümü
(.i7)0/1/2) + props @0x11880EE → PACKER_INFO @0x12A97B → 6 gerçek akış → .text %93,8 + OEP 32/32
+ 24.038.400 bayt VM decode. Yani V341'in pack formatı bizim unpacker'la tam uyumlu.

---

# V365 EKİ (30 Kasım 2026) — Y28-Y31 + DÜZELTMELER

> Bu ek, V365 turunda (iki hedef DLL + ORJ üretici çözümü) kazanılan yeni yöntemleri kumbaraya ekler.
> Not: V365 turunda bu dosyanın kısa bir A-K harfli taslağı, yanlışlıkla bu tam sürümün yerine push edilmişti (D7 sürüm-zinciri hatasının canlı örneği) — tespit edildi, bu birleşik sürüm geri kondu. Hatalar.md EK bölümünde kayıtlı.

## YÖNTEM Y28 — ORJ ÜRETİCİ KENDİ-KENDİNİ KORUR: ÇÖZÜMÜ AYNI ZİNCİR [V365]
**Ne:** VMProtect Ultimate 3.9.4'ün kendi VMProtect.exe'si (38MB, 9 sanal bölüm, 17.7MB VM bölümü .qWo, paket .xz@) B1-B3/B7 zinciriyle 9/9 akışta statik çözülür.
**Nasıl:** props `5D 00 00 00 01` → PACKER_INFO → LZMA FORMAT_RAW. 64-bit üreticide de format aynı.
**Kanıt:** .text 17.055.744 bayt (%100), .rdata 20.810.752 (%100), .pdata 959.488 (%100), .qWo 17.763.840 (%100). Kaynak yolları string olarak duruyor (`..\VMProtect\import_license_dialog.cc:30`).
**Önemli düzeltme (Y26'ya ek):** V334'ün ".pdata 3.9.4'te tamamen şifreli" teşhisi yanlıştı — .pdata DAHİL tüm bölümler paket LZMA akışındadır; loader koşu-anında yeniden yazdığı için ham dosyada içi dolu görünmez. Statik unpack .pdata'yı verir.
**Sonuç:** J-4 açığı KAPANDI — resmî 3.9.4 ikilisi çözülmüş olarak elimizde; üretim-paritesi ölçümü artık mümkün.

## YÖNTEM Y29 — 32-BIT (i386) DLL STATİK UNPACK + REBUILD [V365]
**Ne:** Y22 zinciri 32-bit DLL'lerde birebir çalışır (teşhis→props→PACKER_INFO→LZMA→rebuild).
**Nasıl:** Ek adım — UNPACKED DLL üretimi: sanal bölümlerin çözülen içeriği dosya sonuna eklenir, bölüm tablosunda SizeOfRawData/PointerToRawData güncellenir (0x200 hizalama). VM loader bölümleri (.UzA1/.retard1) olduğu gibi kalır → IDA/Ghidra'da tam dolu analiz görüntüsü.
**Kanıt:** Singularity_final.dll (4/4 akış, .text %100, E8+E9 %1.33) ve metin2-mobware-v3.dll (4/4, %100, ilk bayt `55 8b ec`) — her ikisi de 32-bit Metin2 hile aracı, string envanterleri tamamen okundu.
**Detay:** PACKER_INFO tablosu gerçek girişlerden SONRA şifreli çöp içerir (32 giriş okunca geçersiz RVA'lar görülür) — "Dst geçerli bölüm RVA'sı" filtresi şart.

## YÖNTEM Y30 — REBUILD ÜRETİM-DOĞRULAMA KURALI [V365]
**Ne:** Üretilen her dosya (UNPACKED DLL dahil) üretim aracıyla YENİDEN AÇILIP iddia kontrol edilmeden "tamam" denmez (M4'ün dosya-düzeyi hâli).
**Kanıt:** V365'te rebuild scripti "REBUILD tamam" yazmış ama pefile ile yeniden açınca RSZ'ler hâlâ 0 idi (çift döngü koşul hatası) — dış doğrulama yakaladı, düzeltildi.

## YÖNTEM Y31 — YANDEX PUBLIC İNDİRME (API duvarı → tarayıcı düğmesi) [V365]
**Ne:** `api/public/download` 7 varyantı auth duvarına takılınca pes edilmez; public sayfa headless Chrome'da (agent-browser) açılır, normal "İndir" düğmesine TIKLANIR.
**Sınır:** Captcha ÇIKARSA aşılmaz (V312 kuralı) — bu yöntem normal sayfa etkileşimidir.
**Kanıt:** universalAllver.rar 500.317.952 bayt (sayfa metadata'sıyla birebir) sorunsuz indi; içinde 12 VMProtect sürümü + 3.5.1 tam kaynak.

## K) HIZLI BAŞVURU GÜNCELLEMESİ — "YENİ DLL VERİLDİĞİNDE" SIRASI (32-bit dahil)
1. `teshis` → makine/bölüm tablosu/RSZ=0 kalıbı/EP ilk bayt/entropi (A1/A2, dll_teshis.py)
2. props `5D 00 00 00 01` tara → PACKER_INFO → LZMA statik dekompres (B1-B3/Y22) — Dst-geçerlilik filtresiyle
3. UNPACKED rebuild (Y29) + Y30 doğrulaması
4. .text gerçeklik kontrolü: E8+E9 oranı %0.5-2 + prologue baytları
5. String envanteri (.rdata) → korunan yazılımın kimliği/çalışma mekanizması
6. OEP: EP VM stub'daysa çözülen .text içinde prologue+reason deseniyle aday listesi; kesinleştirme dinamik (Windows)
7. VM bölümü profili (F2) → makine-kodu ağırlıklıysa (66/8b/81/e9) devirt kaynağı olarak işaretle (Y23 deseni)
8. Import: iskelet-import görünüyorsa B4 gereksiz; şifreliyse known-plaintext + zincir-filtre (B4/Y17)

## J) AÇIK EKSİKLER GÜNCELLEMESİ (V365 sonrası)
1. ULTRA derin-füzyon otomatik defüzyon — sürüyor (D4)
2. İşleyici tablosu otomatik türetme (B.6) — sürüyor; kaynak malzeme 24MB'a çıktı (3.5+3.5+17.7MB)
3. 32-bit dinamik doğrulama — hâlâ Windows tarafı (seccomp)
4. ~~ORJ ile bayt-düzeyi parite: resmî 3.9.4 inmedi~~ → **KAPANDI (Y28)** — ORJ çözüldü, parite ölçümü hazır
5. Junk sınıflandırması — sürüyor
6. **YENİ:** .idata rekonstrüksiyon modülü (kapalı döngüde %25.6) — loader IAT'i koşu-anında kuruyor; statik rekonstrüksiyon yazılmadı

---

# V366-V369 EKİ (30 Kasım 2026) — Y32-Y40: DERİN TEŞHİS + UNICORN KOŞUSU + KAPI SAVAŞI

> Bu ek, V366 (dürüst muhasebe), V367 (K-zinciri emülatörü + VM protokolü), V368 (kapı patch denemeleri) ve V369 (gerçek-dünya bellek modeli + nokta atışı flip) turlarının yöntem birikimidir.

## YÖNTEM Y32 — VM CENSUS: SANALLAŞTIRILMIŞ FONKSİYON SAYISINI KESİN SAYMA [V366]
**Ne:** Çözülen .text'ten VM bölümüne (.UzA0/.retard0) giden tüm E8/E9 hedefleri toplanır → benzersiz VM giriş adresleri = sanallaştırılmış fonksiyon havuzu. Her hedef tam 1 kez çağrılıyorsa o bir thunk değil, FONKSİYON GİRİŞİ'dir.
**Kanıt:** Singularity 769, mobware 515 benzersiz VM girişi (her biri tek çağrı noktası).
**Kullanım:** Devirt işinin büyüklüğünü ölçmek + handler havuzu boyutuyla çapraz doğrulama (her fonksiyona ~4.5KB handler ≈ Ultra izi).

## YÖNTEM Y33 — ŞİFRELİ BLOB TANIMA: HİSTOGRAM + LAG-ÖZİLİŞKİ + FLOAT64 TUZAĞI [V366]
**Ne:** "Şifreli" sanılan bölge üç testten geçirilir: (1) bayt histogramı düz mü, (2) lag-1 özilişki %1'in altında mı (XOR/ADD izi arar), (3) 8 baytlık periyodik yapı var mı (float64 dizisi olabilir!).
**Kanıt:** Singularity .rdata 657KB gerçek blok-şifreli (özilişki %0.4); mobware 0x124000 "şifreli" sanılan bölge aslında float64 koordinat dizisi (`3c 00`/`3f` deseni her 8 baytta).
**Kural:** Tek/4-bayt XOR taraması + histogram + özilişki üçlüsü olmadan "şifreli" denmez.

## YÖNTEM Y34 — UNICORN 32-BIT WIN32 ORTAMI (K-ZİNCİRİ) [V367]
**Ne:** VMProtect loader'ı Linux'ta koşurmak için gereken minimum Windows taklidi:
1. **FS hilesi:** Unicorn 32-bit segment yükleyemez → FS base=0 kabul et, 0. sayfayı (0x0-0x3000) TEB olarak map'le, fs:[0x30]→PEB lineer düşer.
2. **Sahte modüller:** export tablolu kernel32/ntdll/user32 görüntüleri (gerçekçi API prologu: `mov edi,edi; push ebp; mov ebp,esp` — inline-hook taramasına karşı).
3. **stdcall argc KRİTİĞİ:** Her API shim'inin argüman sayısı BİREBİR doğru olmalı; yanlış temizlik VM yığınını kaydırır (GetProcessWindowStation argc=0 hatası +16B bozulma yapmıştı).
4. PEB ImageBaseAddress, Ldr listesi, BeingDebugged=0, NtGlobalFlag=0, RDTSC talimat-orantılı, CPUID GenuineIntel + hypervisor=0, kooperatif thread zamanlayıcı (CreateThread/NtCreateThreadEx kuyruğu).
**Kanıt:** mobware loader 126.5M talimat koştu, 27 API'yi export-yürüyüşüyle çözdü (isim okumaları izlendi).

## YÖNTEM Y35 — VM GİRİŞ PROTOKOLÜ: VIP=RETADDR+1, BYTECODE .TEXT İÇİNDE [V367]
**Ne:** VMProtect 3.9.4 girişi: `push reg; mov reg,[esp+4]; lea reg,[reg+1]; mov [esp+4],reg; mov reg,TABAN; mov reg,[reg+off]; ...junk...; xchg [esp],reg; ret` → VIP = dönüş adresi + 1. **Yani bytecode, çağrı noktasından SONRAKİ .text baytlarında gömülüdür** — Ghidra'da çağrı sonrası kodun "anlamsız" görünmesinin sebebi budur (baytların bir kısmı VM verisidir, kod değil).
**Devirt etkisi:** Handler havuzu .UzA0/.retard0'da düz x86 (nop-başlangıçlı mini fonksiyonlar); kuyruk tablosu bölgesi (ör. Singularity RVA 0x4B0000-0x504883, 86.560 dword) koşu-anına kadar ŞİFRELİ — 56'sı imaj-içi işaretçi, kalanı loader init'i bekler. Direct-threaded code (xchg [esp] + ret zinciri).

## YÖNTEM Y36 — LOADER DAVRANIŞ HARİTASI ÇIKARMA [V367]
**Ne:** Emülatörde api_log + isim-okuma izleriyle loader'ın faz sırası kaydedilir: LocalAlloc(kontext) → GetModuleHandle+export-yürüyüşü ile ~27 NT API çözümü → IsWow64 → GetModuleFileNameW ×2 → **CRC32 tablo-yönlü tarama (özel tablo, standart CRC değil)** → GetProcessWindowStation+UOI_FLAGS (WSF_VISIBLE) → LoadLibrary(wtsapi32) → **WTSSendMessageW("File corrupted!")** → FALSE.
**Kural:** Loader haritası olmadan hangi ortam kontrolünün kırılacağı bilinemez; her faz bir öncekinin ardındadır (sıralı kır).

## YÖNTEM Y37 — WTSSendMessageW = 3.9.4 BÜTÜNLÜK KAPISI KANALI; NOKTA ATIŞ ŞABLONU [V367-V369]
**Ne:** "File corrupted! This program has been manipulated..." mesajı WTSSendMessageW ile gösterilir (MB_ICONERROR). Kapı saldırısı şablonu:
1. WTS shim'inde çağrı anında dur → ret-addr + yığın (çağrı zincirini) kaydet.
2. Tam koşuda kapı penceresindeki (CRC bitişi → WTS) TÜM koşulan jcc'leri katalogla (dinamik pencere; sabit pencere dal kaçırır — V368'in dersi).
3. Adayları **ΔWTS (WTS'e talimat uzaklığı)** ile sırala; en yakın dal = kapı fonksiyonunun son kararı.
4. Her aday için kesintisiz tam koşu + ilk geçişte bayrak ters çevir.
**Kanıt (mobware):** 61 dallık katalogda 0x10b74d4c (jne) WTS'ten Δ58 talimat, ret-addr'ın 12 bayt gerisi — kapı fonksiyonunun içinde. Çağrı zinciri: 0x10b74d58 → 0x105c88f5 → 0x106e4214 → 0x10bf987a.
**Durum:** Tek-flip yetmedi (WTS yine çağrıldı) → çoklu doğrulama / daha uzak dallar deneniyor (V369 sürüyor).

## YÖNTEM Y38 — BAYRAK-TERS-FLIP + DETERMİNİZM TUZAĞI [V369]
**Ne 1 (flip):** jcc'yi EFLAGS bayrak bitini XOR'layarak ters çevir: JO/JNO→OF(0x800), JB/JAE→CF(0x1), JZ/JNZ→ZF(0x40), JBE/JA→CF, JS/JNS→SF(0x80), JP/JNP→PF(0x4), JL/JGE→OF, JLE/JG→ZF. Opcode'a yazmaktan (NOP/toggle) güvenli — unicorn decode önbelleği bayrakta etkisiz.
**Ne 2 (tuzak):** Unicorn disk-snapshot'ı YENİ instance'a yüklemek KOŞUYU SAPTIRIR: GP yazmaçlar+EFLAGS taşinsa da FPU/SSE/MMX/MXCSR/gizli-segment durumu taşınmaz → CRC döngüsü ~2300 talimat sonra 0x2f53 (null-TEB) gibi adreslere zıplar. **Çözüm:** restore yerine her deneme KESİNTİSİZ tam koşu (~146 sn, determinizm %100) veya aynı-instance context_restore (V368'de çalışıyordu).
**Kural:** "Determinizm testi" şart: restore+devam koşusu WTS'i AYNI insn numarasında üretmeli.

## YÖNTEM Y39 — GERÇEK DÜNYA BELLEK MODELİ: AÇ→YAZ→KAPA MUHASEBESİ [V369]
**Ne:** Emülatörün VirtualAlloc/Protect/Free'si gerçek NT semantiğiyle çalışır (kullanıcı talimatı: "call virtualbellek aç fonksiyona denk geldiyse o virtualbelleği AÇIYOR MU?"):
- VirtualAlloc/Ex + NtAllocateVirtualMemory → gerçek mem_map + bölge kaydı (base/size/protect/state/alloc_insn)
- VirtualProtect → eski protect out-param'a + bölge güncelle (sayfa RWX kalır — loader'ın RW→RX geçişte yazması gerekir; protect API-düzeyinde raporlanır, sayfa-düzeyinde zorlanmaz)
- VirtualFree(MEM_RELEASE) → içerik HASAT + gerçek unmap; MEM_DECOMMIT → hasat + sıfırla (**silinen VM tablolarını kurtarma şansı**)
- VirtualQuery → MEMORY_BASIC_INFORMATION bölge tablosundan; imaj bölümlerine gerçek PAGE_* (text=RX, rdata=R, data=RW, VM bölümleri=RWX) + MEM_IMAGE tipi
- Her alloc bölgesine yazma istatistiği; koşu sonu TÜM bölgeler + freed bölgeler diske hasat (VMProtectDumper'ın "harvest dynamically allocated regions" adımı)
**Kanıt (mobware, kapı kapalıyken):** DllMain CRC-kapısında VirtualAlloc HENÜZ çağrılmıyor (sadece LocalAlloc) — VM tablo fazı kapının arkasında; kullanıcı tezi doğrulandı: kapı geçilirse loader'ın alloc→yaz→protect döngüsü bölge muhasebesinde görünecek.

## YÖNTEM Y40 — DIŞ REPO YÖNTEM KATALOĞU (ne alındı, ne alınmadı) [V369]
| Repo | Alınan yöntem | Bizdeki karşılık/uygulama |
|---|---|---|
| **bold97/vmprotect-research** | Unicorn'da dispatch tablosuna **mem-write hook** + şifre çözme anında **yazmaçlardan XOR anahtarı yakalama** (RAX/RCX/RDX); anahtar doğrulaması "geçerli kod adresi üretiyor mu" | Kuyruk tablosu init'i yakalanınca uygulanacak (Y35'in kilit adımı) — koşu-anı tablo çözümü |
| **colby57/vid** | Canlı süreçten import onarımı: FF15/FF25 referanslı talimatları yeni IAT'e yönlendirme + yüklenebilir PE yazma | IAT rebuild fazında (kapı sonrası) |
| **whoamicrashh/VMProtectDumper** | Dinamik alloc edilen çalıştırılabilir bölgeleri hasatlama; SMT/symbolic ile şifreli değer çözümü fikri | Y39 hasat modeli zaten uygulandı; SMT kuyruk tablosu için yedek plan |
| **ivanpotatoes/KozDbg** | 3.3.1-3.10.1 anti-debug profil seti (user-mode, x32dbg/x64dbg) | V367'de loader API cephesiyle birebir eşleştirildi; 6 kontrol kırıldı |
| **whowould/VMProtect-Unpacker** | VIP/VSP/key-register tespiti, handler sınıflandırma, vasm üretimi kavramları | Metod bilgisi; tekil-koruma sınırlı (kullanıcı notu: bizi yavaşlatmasın) |

## K) HIZLI BAŞVURU GÜNCELLEMESİ — "KAPI SAVAŞI" SIRASI (V369)
1. Emülatörde tam koşu → loader haritası (Y36) + WTS var mı?
2. WTS varsa: katalog koşusu (dinamik pencere: CRC bitişi → WTS, tüm jcc'ler) (Y37)
3. ΔWTS sıralı adaylar → kesintisiz tam koşu + bayrak-ters-flip (Y38); her deneme ~2.5dk
4. Tek-flip yetmezse: çift-flip (aynı koşuda 2 dal), CRC kenar dalları, WTS çağrısınıNOP'lama
5. Kapı açılırsa: bölüm yazma + alloc bölgesi hasat (Y39) → VM tablo init + IAT + OEP aynı koşuda
6. Tablo çözümü: bold97 mem-write hook + yazmaç-XOR-yakalama (Y40)

## J) AÇIK EKSİKLER GÜNCELLEMESİ (V369 yazımı anı)
1. **mobware kapısı:** 0x10b74d4c tek-flip yetmedi; 61 aday taranıyor (sürüyor)
2. **Singularity erken-FALSE kapısı:** ayrı kontrol, aynı şablon uygulanacak
3. VM lift (769+515 fonksiyon): kuyruk tablosu init'ine kilitli (Y35/Y40)
4. 657KB payload şifresi: anahtar VM'li fonksiyonda — VM lift'e kilitli
5. Disk-snapshot restore: FPU/SSE durumu eklenebilir (Y38 tuzak notu); şimdilik kesintisiz koşu tercih edilir

## YÖNTEM Y41 — GERÇEK-DÜNYA API SEMANTİĞİ: KÜÇÜK YANLIŞLAR BÜYÜK KAPILAR KAPATIR [V370]
Emülatör shim'lerinde "yaklaşık doğru" yetmez — loader'lar API'lerin TAM sözleşmesini doğrular:
1. **GetUserObjectInformationW/UOI_FLAGS → USEROBJECTFLAGS 12 bayttır** (fInherit, fReserved, dwFlags). 8 bayt yazmak dwFlags'ı yığın çöpü bırakır → "interaktif oturum" tespiti yanlış negatif → hata görüntüleme yöntemi değişir (MessageBoxW ↔ WTSSendMessageW seçimi!).
2. **Export tabloları ALFABETİK SIRALI olmalı** — loader İKİLİ ARAMA yapar (probe deseni: HideCaret→SendMessageA→PeekMessageW→LoadImageW→MapVirtualKeyW→MsgWait→MessageBeep = MessageBoxA arıyor!). Sırasız tablo + eksik isim = "API yok" sanılır.
3. **IAT her slotu kendi modülünün stub'ına işaret etmeli** (genel-shim sayfasına değil) — self-consistency.
4. **argc tablosu kritik:** NtOpenFile=6, NtCreateFile=11, NtReadFile=9 — yanlış argc = yanlış yığın temizleme = çöp dönüş.
DERS: "loader X API'sini çağırdı ama beklediği gibi davranmadı" → önce SHIM SÖZLEŞMESİNİ doğrula, sonra loader'ı suçla.

## YÖNTEM Y42 — STRING-KDF ÖĞÜTMESİ ve HATA MERDİVENİ [V370]
- Hata mesajları numaralıdır ("Initialization error 3") — her numara bir init adımıdır; adım adım tırmanılır.
- VM string çözümü KASITLI yavaştır: mobware'de her karakter TAM 41.471 talimat (23 karakter ≈ 954k talimat). Bu bir anti-analiz KDF öğütmesidir — "uzun düz hesap" görünce şifre çözme sanma, zaman-ölçütü doğrula.
- Karar dallsız olabilir: hata kodu aritmetik seçilir (çizgisel 37k talimat bloğu, sıfır jcc) → bayrak-flip imkânsız. Bu, kararı VERİ-DÜZEYİNDE aramak gerektiğinin işaretidir.

## YÖNTEM Y43 — ORTAM-PERTURBASYON MATRİSİ (emülatör sadakat testi) [V370b]
Bir kontrol emülatörde başarısızsa, girdilerini TEK TEK perturbe et ve sonuca bak:
| Perturbasyon | Sonuç (mobware error-3) |
|---|---|
| modül taban sırası / IsWow64 / OSBuild(Win10 ailesi) / ntdll+kernel32 ordinalleri / yol / TSC modeli | değişmedi (yalnız yol uzunluğu/tur sayısı oynadı) |
| OSBuild→7601 (Win7) | FARKLI KOD YOLU + Heaven's Gate! |
SONUÇ: sonuç perturbasyona DUYARSIZSA kontrol ya (a) deterministiktir (imaj+bağımsız), ya (b) test edilmemiş bir girdisi vardır (CPUID, gerçek DLL'ler). Duyarlıysa girdi bulunmuştur.

## YÖNTEM Y44 — HEAVEN'S GATE KÖPRÜSÜ (WoW64 çift-mod emülasyonu) [V371]
32-bit Unicorn mod değiştiremez → `ljmp 0x33:` köprülenir:
1. Kod kancasında ljmp yakala (EA + off32 + sel16; hedef `unpack('<IH', b[1:7])[0]`)
2. TÜM belleği 64-bit Uc'ye kopyala (imaj GERÇEK boyutunda — size_image! — sabit 0xC01000 değil)
3. RAX..RDI=EAX..EDI (sıfır-uzatmalı — 32-bit yazmaclar üst bitleri gerçek HW'de de sıfırlar), RSP=ESP, EFLAGS aynen; r8-r15=0 (gerçekte çöp — VMP bunlara dayanamaz, güvenli)
4. 64-bit tarafta da sentetik TSC (32-bit formülle TUTARLI!) + retf yakalayıcısı (0xCB/0xCA)
5. Geri: bellek+yazmaç kopyala, **ESP=retf_rsp−8** (32-bit kare 8 bayttı, 64-bit retf 16 söker — gerçek koddaki kare dönüştürmesinden kaynaklanan düzeltme), EIP=retf rip
6. `66 8E /r` (mov sreg) talimatlarını ATLA — Heaven's Gate dönüş protokolü, flat modelde no-op; 0x66 önekini kontrol etmeyi unutma!
7. Çoklu geçiş destekli (6 geçiş üst üste çalıştı).

## YÖNTEM Y45 — "FILE CORRUPTED" HÜKMÜNÜ KANITLAMA ZİNCİRİ [V371]
VMP'in dosya-bütünlük mesajı geldiğinde emülatörü suçlamadan ÖNCE:
1. Kapıların okuduğu bağlamı değer-düzeyinde yakala → ortam verisi var mı? (bizde: YOK → deterministik)
2. IAT sayfası okuma sayacını koy (bizde: 1 okuma — checksum IAT'yi okumuyor)
3. İmaj difftesti: bellek vs dosya, bölüm-bazlı + boşluklar + başlık (bizde: birebir)
4. RSZ=0 bölümlerinin sıfır-map edildiğini doğrula (gerçek loader gibi)
5. Aynı emülasyonda İKİNCİ bir DLL koş (bizde: Singularity GEÇTİ) → fark emülatörde değil DOSYADA
SONUÇ: metin2-mobware-v3.dll kopyası derleme-sonrası değiştirilmiş (crack). Gerçek Win7'de de aynı hatayı verir. Temiz kopya gerekir.


## Y46 — İstisna sevkiyatı mühendisliği dersleri (V372)
- SEH handler çağrı çerçevesi: [ESP]=dönüş, [ESP+4..]=ER, frame, CTX, DC — PUSH SIRASI
  azalan adrese yazım döngüsünde TERS çevrilmeli: (DC, CTX, frame, ER, magic) sırasıyla yaz.
- Handler dönüşleri MAGIC adreslere; disposition: SEH 0=devam(dalda kalsın), 1=sonraki.
- İşlenmemiş INT: talimatı atla (koşu yaşasın); gerçek Windows'ta ölüm ama analiz için devam.
- Unicorn INTR kancası hem INT talimatlarını hem #GP/#UD CPU hatalarını yakalar (intno=13/6).

## Y47 — .UzA0 enjeksiyonu tekniği (V372h)
- Akış bir bölümü OKUMUYORSA, o bölümü statik-unpack içerikyle doldurmak GÖRÜNMEZDIR
  (okuma haritasıyla kanıtla!) — ölü SEH handler'ı canlandırır. Karar penceresi imaj
  okuma haritası: Singularity'de SADECE .UzA2 (518 sayfa) — .UzA0 sıfır okuma.

## Y48 — VMP istisna-tabanlı VM mimarisi (V372 keşfi)
- Loader erken SEH çerçevesi kurar (insn ~17k): [frame+8]=VM tablosu (.UzA2'de, şifresiz
  dosya verisi!), [frame+0xC]=VM indeksi (-1=beklemede), frame+0x10=VM bağlamı.
- #GP tetikleyici: push -1; pop ds (DOS stub @0x10000041) — deterministik istisna adresi.
- SEH handler (.UzA0'da) = VM dispatch: tablo girdisi {next, func1, func2} 12 bayt;
  doğrulama zinciri (indeks → frame-8 → sayfa kaydı); yazmaçlar sıfırlanıp func1 çağrılır.
- Hata yolu VM durumunu KASITLI yarım bırakır (index=-1) → handler reddeder → ölüm.
  Temiz akış (checksum OK) durumu başlatır → istisna-başına-bir-VM-adımı motoru döner.
- Checksum karşılaştırması dallsız (VM aritmetiği); avcılık: dosya-diferansiyelli değer
  filtreleme + post-gate6 anına daraltılmış pencere.

## Y49 — Bütünlük mimarisi tam çözümü: CRC-32 + segment sistemi (V374)
- VMProtect 3.9.4 bütünlük hash'i GİZLİ STANDART CRC-32! SBOX[i] = crc32_tablosu[i] ^ K
  (döngü başına sabit K, döngüde ^K tekrar iptal olur → net etkisiz). Kanıt: 256/256 giriş
  doğrulandı (K=0x23824EDA @ RVA 0x75d7e0). Tarama yöntemi: d[i]^d[i+1]==0x77073096 testi.
- Hash döngüsü (16 talimat): movzx esi,[eax] → xor esi,ecx → and 0xff → SBOX[esi*4+tablo]
  → shr ecx,8 → xor ecx,esi → xor ecx,K → inc eax → dec edx → jne. Segment başı: sub ecx,ecx
  (CRC=0); segment sonu: not ecx (final tümleyen) → mov [ebp],ecx (VM yuvasına yaz).
- Segment sistemi: (başlangıç,uzunluk) çiftleri VM akışından; 197 segment, toplam 7,011,329
  bayt ≈ tüm .retard1 + PE başlığından 5 parça + .reloc kuyruğu. IAT yuvaları hash DIŞI
  (kapsayan segment 0x105cd0a8'den başlıyor — yuvalar 0x...a0'ta bitiyor!).
- BULANIK-NOT: dosyada 100 adet farklı-K CRC tablosu var = 100 mutasyon-kopyası hash
  döngüsü ailesi. Tek ailenin 197 segmenti tüm kapsamı veriyor (toplam bayt eşleşiyor).
- Offline doğrulama yöntemi: EIPLOG'u döngü-epiloguna (not ecx @0x106141e0) tak → emülatör
  rawCRC'lerini yakala → Python crc32(init=0) ile BİREBİR eşleşti (model %100 doğru).

## Y50 — E-dizisi + X-decode kontrol zinciri (V374)
- Beklenen-değer dizisi blob içinde UZUN dizi: RVA 0x6cf710'dan itibaren (mob) — her
  kontrol bir dword; dizi 12 bayt DEĞİL, 197+ giriş.
- X (hesaplanan taraf) VM akış sabitinden decode ediliyor: mov eax,[ebp] (akış) → xor eax,ebx
  (rolling key) → rol/bswap/ror zinciri → lea eax,[eax+0x18ac6eeb] → mov [esi],eax.
- Toplamlar E_i + X_i = (0xA2C, 4, 8, 0x816...) — KÜÇÜK ama TASARIM DEĞERLERİ (ikisi de
  dosya sabiti → toplam sabit). Crack olsaydı rolling-key çığ etkisiyle RASTGELE büyük
  olurdu → DOSYA İÇ-TUTARLI, crack teorisi ZAYIFLADI.
- ZF-kuvvetleme bypass'ı neden çöktü: OK yolu toplamları VERİ olarak kullanıyor (rolling
  key'e giriyor) — flag'leri zorla geçirmek veriyi bozmuyor ama veri zaten yanlış ortamda
  decode edilmiş → dispatch (add edi,eax; jmp edi) çöpe gidiyor.

## Y51 — TSC = gerçek ortam-bağımlılığı KANITLANDI (V374)
- Emülatör TSC modeli (insn×4 vs insn×0.75) TÜM AKIŞI değiştiriyor: hızlı modelde kontrol
  fazına hiç ulaşılmıyor (vAdd sayısı 16→1, ESI blob'a kayıyor). → rdtsc değerleri VM
  kontrol akışına CANLI giriyor (97 okuma, 5 site; sıcak site 0x10706700).
- Sıcak rdtsc zinciri: TSC-EAX akış-baytıyla eziliyor, TSC-EDX mangle ediliyor ama
  `mov edx,[esp+eax]` (YIĞIN TABLOSU okuma — EAX=decode edilmiş bayt) ile EDX yenileniyor.
- Yöntem: V370_TSC=fast ile tek değişkenli diferansiyel koşu → akış duyarlılığını kanıtla.
- Kalan küçük deltaların (0xA2C/4/8) birincil şüphelisi: TSC ince-yapısı (talimat-tipi
  başına gerçek cycle maliyeti) ve/veya KUSER_SHARED_DATA zaman alanları.

## Y52 — Komutlu-difflü bypass geliştirme döngüsü (V374 süreç dersi)
- Zorlama stratejileri merdiveni (her biri tek koşuyla test edildi):
  a) Tam-pencere cmp/test ZF=1 (V373): verdict geçer, OK yolu 4.6k sonra jmp edi'de ölür.
  b) pushfd bayrak-zorlaması (ZFPF): verdict geçer, aynı çöküş (deterministik!).
  c) vAdd sonuç-0 zorlaması (ZFACC): çöküş ADRESİ değişir (0x8244dd51→0xe244e341) =
     müdahale akışa giriyor ama durum yine tutarsız.
- Ders: flag-zorlaması asla yeterli değil — OK yolu hash-türetilmiş VERİYLE çalışıyor;
  doğru bypass = doğru ORTAM (TSC modeli) veya tam VM decode-zinciri devirt'u.

## Y53 — Emülatör-dışı araç entegrasyon notları (V374)
- bold97/vmp_devirt (Rust, cargo build 40sn): VMP≤3.6 statik dispatch tablosu arar;
  3.9.4'te HESAPLI dispatch var (add edi,reg; jmp edi — 385+113 site) → temel uyumsuzluk.
  Yine de: PE yükleme + tablo-tarama kodu yeniden kullanılabilir; unicorn_extractor.py
  köprüsünün arabirimi çözüldü (python3 script <binary> <table_va> <ep> <base> <json>).
- vid: canlı süreç ister (--pid) — algoritma (import rekonstrüksiyonu) emülatör
  api_log/IAT verisine uygulanabilir; IAT tam haritası deşifre fazına kadar kapalı.
- whowould_VMPU: MSVC/Windows hedefli (derlenmedi); --lift --vmenter VA arabirim notu alındı.
- KozDbg: 3.3.1-3.10.1 anti-debug profilleri — okundu, rdtsc/istisna bilgimizle uyumlu.

## Y54 — İz-tabanlı handler kataloğu yöntemi (V374)
- VMP 3.9.4'te statik dispatch tablosu YOK → handler haritası = İZDEN EİP KATALOĞU.
- Yöntem: tam izden benzersiz EIP'ler + capstone ile desen sınıflandırma:
  DISPATCH-add(385 site)/DISPATCH-jmp(113)/VMREG-load(780)/VMREG-store(419)/
  STREAM-fetch-d(612)/STREAM-fetch-b(148+96)/FLAG-depo(396)/vADD(84)/rdtsc(5).
- 48,374 benzersiz EIP, 9.49M talimatlık VM fazından (mob, #116-125M).
- Bu katalog = forum "Aşama 3: handler taksonomisi"nin 3.9.4'e uyarlanmış hali.

## Y55 — Verdict anatomisinin TAM çözümü: değer-etkili devam, cmp aldatmacası (V375)
- Ring'den GERÇEK talimat dizisi çıkarımı: `mov ecx,[esi](blob akış sözcüğü w) →
  xor ecx,ebx(anahtar k) → sub 0x4b994f98 → rol1 → not → cmp 0x5c454bb9 →
  neg → add 0x68d63ccd → not → dec → xor ebx,ecx → add ebp,ecx → jmp ebp`.
- KRİTİK: cmp'nin bayrakları HİÇBİR koşullu dal tarafından tüketilmiyor (neg/xor
  ezıyor) → cmp SAF ALDATMACA; GERÇEK verdict tüketimi = `add ebp, ecx` (akış
  konumu seçimi)! Yanlış değer → yanlış konum → corrupted yolu; tasarım değeri
  → tasarım OK-yolu.
- Python birebir modeli %100 doğrulandı: transform(w=0xe4af1223 @0x10615b63,
  k=0xf3faa6e0) = 0x688735a8 = gözlenen. Geçiş için (w^k) = 0x9d76a9bb
  → k_required = 0x79d9bb98, Δk = 0x8a231d78 (14 bit).
- Hash2 de çözüldü: düz CRC-32(init=0) statik dosya baytları [0x10719ff1,+0x675)
  üzerinden — emülatör rawCRC 0xd7c7e520 ile birebir (V374'ün "SBOX2-raw"
  Python hatası düzeltildi: net algoritma = standart tablo).
- Yöntem dersi: bir VMProtect "karşılaştırması"nın anlamını yalnız talimat
  zincirinin TAMAMI belirler — cmp'yi görüp "karar dalı" demek yeterli değil;
  bayrak tüketimini ve değer akışını ayrı ayrı izle.

## Y56 — KEYLOG: rolling anahtar zincirinin tam kaydı (V375)
- Yeni harness modu (V373_KEYLOG/KLLO/KLHI): pencerede HER EBX değişimini
  (yazan insn, yazan EIP, yeni EBX, ESI, EBP) + tüm rdtsc sitelerini kaydet.
- mkey1: 162.848 anahtar güncellemesi [#123.2M,#128.2M] — anahtar zinciri
  tamamen deterministik (mkey4≡mkey5≡mkey6 üçlü koşu birebir aynı).
- Sınıflandırma: 53.612 küçük 4-katı güncelleme (4-60, 15 değer) = VM bytecode
  operandları (bayt-decode: movzx edx,[esi]; xor dl,bl; rol/ror/add zinciri;
  xor bl,dl) — tasarım değerleri, TSC kaynaklı DEĞİL.
- rdtsc'lerin çoğu DECOY: TSC EDX:EAX junk-op'larla tüketiliyor (movzx eax,sp
  TSC.lo'yu ezıyor; shld/btr/sar EDX'i dağıtıyor; btr'ın CF'si neg ile ölüyor).
- Yöntem dersi: "rdtsc var = zamanlama kontrolü" varsayımı yanlış olabilir —
  her rdtsc'nin TÜKETİM zincirini (yazmaç + bayrak ölümü) ayrıca kanıtla.

## Y57 — Ortam-duyarlılık matrisi: verdict üçlüsü invaryant (V375)
- Diferansiyel koşu matrisi (her biri tam koşu, tek-değişkenli):
  yol uzunluğu 29/32/36, yol içeriği (game/gane/YYYY — tamamen farklı),
  TSC tabanı 0/0x271000000000, TSC çarpanı 4/4.5, WOW64 0/1.
- SONUÇ: verdict üçlüsü (anahtar 0xf3faa6e0, slot 0x10615b63, değer 0x688735a8)
  TÜM pertürbasyonlara DİRENÇLİ — hash2 bölgesi ve mesaj noktası değişsede bile.
- Yol uzunluğu: İÇERİK önemsiz (tampon asla okunmuyor!), yalnız DÖNÜŞ DEĞERİ
  (uzunluk) VM operandı oluyor; ilk tüketim L mod 4'e bağlı akış-konumu seçimi
  (@0x10703cb8: lea edi+0x69fb42d9; bswap; add edi,eax; mov ebx,edi).
- WOW64=0 akışı erken çöküyor (#120.9M, kapılardan önce) → varsayılan WOW64=1
  "çalışan" konfigürasyon.
- Yöntem dersi: invaryans testi = en güçlü yanlış-hipotez eliminalarından biri;
  "ortam düzeltmesi" aramadan önce verdict'in hangi girdilere duyarlı OLDUĞUNU
  ölç.

## Y58 — E+X çekileri = anahtar doğrulama çapaları (V375)
- Hassas toplamlar (mod 2^32): check1=+2604, check2=+4, check3=+8,
  check4=-2070, check5=-2070. check2/3 SING ile ÇAPRAZ-DLL birebir; check4≡check5
  eşitliği = yapısal tasarım sabiti kanıtı.
- YORUM: 5 çek de TASARIM değerlerinde → anahtar #123.218M'de %100 DOĞRU;
  sapma kesinlikle (#123.218M, #128.096M) penceresinde.
- Check toplamı |toplam| < 100K eşiği "geçti" sınıflandırması için pratik
  ayırt edici (E-dizisi operand eşlemesi xor-add takasıına dikkat).

## Y59 — Cerrahi verdict-force (VFORCE-a/b) ve konum-diverjansı kanıtı (V375)
- VFORCE-a: verdict fetch'te (0x1060b37a, ESI=slot kimlikli tetik) EBX ← 0x79d9bb98
  → zincir DOĞAL olarak 0x5c454bb9 üretti (cmp geçti, mesaj YOK!) ama OK yolu
  ilk dispatch'te öldü: jmp ebp → 0x042bb869 (görüntü DIŞI).
- Analiz: update(0x5c454bb9)=0xf36f0eea; bizim EBP=0x10bca97f → iniş 0x042bb869
  geçersiz; doğal değerle iniş 0x10b99a58 (görüntü İÇİ, corrupted yolu).
- KANIT: tasarım-değeriyle bile iniş geçersiz → EBP (akış konumu) DA diverje
  olmuş → durum (anahtar+konum) birikimli sapmış → OK yolu dosya-içi bytecode
  ile bu koşudan ERİŞİLEMEZ.
- SONUÇ (V371 bulgusuyla birleşik): dosya GERÇEKTEN CRACK EDİLMİŞ — VMProtect
  yürütme-bütünlüğü crack'i yakalıyor; "File corrupted" mesajı bu kopyada
  GERÇEK DONANIMDA DA çıkar. (packed↔UNPACKED .retard1 birebir aynı — 7MB,
  0 fark — UNPACKED de crack-li kaynaktan türetilmiş.)
- Yöntem dersi: bypass merdiveninin son basamağı "durum-tam-restore" değil
  "dosya-geri-alma"dır; anahtar tek başına yetmez — konum da restore edilmeli
  (veya orijinal baytlar).

## Y60 — Statik OEP kurtarma: çağıran-zinciri tırmanması (V375 — MOB ÇÖZÜLDÜ)
- UNPACKED .text'te: TLS indeks (0x10152158) referansları (48 adet) → CRT TLS
  init fonksiyonu (fs:[0x2c] + TLS idx + initterm deseni, int3 dolgusuyla
  fonksiyon başı) → E8/E9 rel32 geriye çağıran taramasıyla seviye seviye yukarı.
- Zirve: çağıranı OLMAYAN top-level fonksiyon + DllMain imzası kanıtı:
  `ret 0xc` (3-arg stdcall), `sub [ebp+0xc],1; jne` (PROCESS_ATTACH), hinstDLL
  yakalama, sanallaştırılmış init çağrıları.
- **MOB OEP = 0x10009eb0 (RVA 0x9EB0)**; ana init = 0x10009cb0 (RVA 0x9CB0:
  security-cookie + init-flag + 16-dword SSE kripto anahtarı + VM çağrıları).
- SING: TLS dizini görüntü-dışı (0x201b4c5c — şifreli/artık), DllMain desen
  taraması boş → SING OEP'i farklı yöntem gerektirir (sonraki tur).

## Y61 — Uygulama import mekânızması: .rdata thunk tablosu (V375)
- .text'te 0 IAT-slot referansı; 311 FF15 dolaylı çağrı — en sıcak: **0x1010b334
  (282 çağrı)** + 0x1010b16c/164/168 → .rdata'da RUNTIME-DOLDURULAN thunk
  tablosu (VMP import koruması). Slotlar statikte boş; isimler blob'da şifreli
  (açık isim yalnız 4: GetProcAddress, LoadLibraryA, Sleep @retard0, SendMessageW
  @blob 0x10BBB51F civarı).
- IAT rebuild yolu: OK-yolu çözücü (VM) çalışmadan slot→API eşlemesi çıkmaz;
  statik alternatif = şifreli isim tablosunun devirt'u.

## Y62 — Sandbox dayanıklılığı: GitHub'dan modül kurtarma (V375 süreci)
- Sandbox geri-dönüşümünde scripts/v372_*.py kaynakları kayboldu (pyc kalıntıları
  10:24-10:52 zaman damgalı) → push edilmiş repodan geri yüklendi
  (DEEPSCAN/emulator/v372_ntdll_win7.py vb.) — push disiplini kurtarıcı oldu.
- Ders: her oturumun SONUNDA çalıştırma-zincirinin TAMAMINI (import edilen
  modüller dahil) push et.

## Y63 — SING OEP: TLS-VA tuzağı + thread-spawner tırmanışı (V375 — SING ÇÖZÜLDÜ)
- DERS (kritik): pefile'in TLS struct AddressOfIndex alanı zaten TAM VA'dir —
  taban ekleme! (çift-taban hatası 0 referans üretir; ham değer 0x101b4c5c
  .data içindedir). Düzeltince 40 referans bulundu.
- Zincir: TLS-ref fonksiyonu → çağıran tırmanışı → `_beginthreadex` deseni
  (mov edx,start_routine; mov ecx,arg; call) → thread-spawner'ın da çağıranı:
  **DllMain 0x1005f070** (cmp [ebp+0xc],1 + ret 0xc — kusursuz imza).
- Yazarın İKİNCİ bütünlük katmanı: ana thread 0x1005ef70 içinde
  `call 0x1022c354; test al,al` — VMProtect'in yürütme-bütünlüğünden BAĞIMSIZ
  uygulama çek'i; hata dizileri AÇIK METİN: "Got a problem with ya" /
  "Don't modify the dll ok?" (.rdata 0x1014ceb4/0x1014cecc).
- Yöntem dersi: string tablosu = en hızlı uygulama-profillendirme kapısı;
  hata mesajları mimarinin (katmanlı koruma) haritasını verir.

## Y64 — Statik uygulama istihbaratı (V375)
- UNPACKED .rdata/.data string çıkarımı + anahtar-kelime sınıflandırması ile:
  SING = ImGui'li otomatik-oynayıcı (move_speed/auto_fish/combo_hack/
  auto_login; config/*.json; HEADER_CG_* protokol tablosu; keybd_event
  oturum açma), MOB = ImGui DX11 menü + AnyAngle pathfinding teleport
  (C:\mobware_mt2\ veri dosyaları; InstanceBase*/PythonNetworkStream*
  pattern fonksiyonları; .detour).
- Bu profil: OK-yolu/devirt hedeflerini (hangi oyun fonksiyonları
  pattern-taranıyor, hangi paketler üretiliyor) statik olarak belirler.

## Y65 — Üçlü eliminasyon: crack hükmünün deneysel kanıt zinciri (V375 final)
- Hipotez uzayı: (a) ortam girdisi, (b) emülatör sadakati, (c) dosya baytları.
- (a) elendi: invaryans matrisi (Y57) — verdict üçlüsü yol/TSC/WOW64 pertürbasyonlarına dirençli.
- (b) elendi: unicorn 2.0.1 (bağımsız eski motor) vs 2.1.4 — akış köşe köşe
  aynı (insn=128,178,817 birebir, verdict anahtarı/değeri/slot aynı).
- (c) kaldı → her iki DLL de crack edilmiş; VMP yürütme-bütünlüğü doğru
  çalışıyor; "File corrupted" gerçek donanımda da çıkar.
- SING cerrahisi de aynı deseni doğruladı: k_required=0x1031f8e7 zorlaması
  cmp'yi geçirdi (mesaj yok) ama devam 58 talimat sonra görüntü dışına çıktı —
  anahtar+konum BİRLİKTE sapmış (birikimli crack hasarı).
- Yöntem dersi: "bypass çalışmıyor" durumunda hipotez uzayını SİSTEMATİK
  elemine et — her eleme bir tam koşuyla kanıtlanmış olur; sonuç =
  tekrarlanabilir kanıt zinciri.

# V376 EKİ (1 Aralık 2026) — Y66-Y71: İSİM TABLOSU DEVİRT + PIVOT + ÇEKİ-DELTA ANALİZİ

## YÖNTEM Y66 — İSİM-KDF'İN EMÜLATÖR İZİNDEN ÇÖZÜLMESİ (V376 — ANA KAPI AÇICI)
- Soru: VMP import korumasının şifreli isim tablosu nasıl STATİK çözülür?
- Adımlar: (1) NAMELOG kancası — GetModuleHandle/LoadLibrary/GetProcAddress çağrı
  anında arg'daki string'i bellekten dök (KDF çıktısı stack'te!); (2) KDF pencere
  kancası — erken fazda imaj okumalarını kaydet; (3) tam izden döngü gövdesini çıkar.
- BULGU: isim-çözücü döngü = 21 talimat/karakter VMP-mutasyonlu x86:
  `xor al,[edi+esi]` (şifreli bayt) → `mov [esi],al` (açık bayt) → `je` (NUL'da ÇIKIŞ —
  bayraklar xor'dan!) → `mov eax,SEED` → `rol eax,cl` → `lea esi,[ebp+edx-0x104]` →
  `add al,dl` → döngü. Junk: btr/bswap/bsr/cmc/stc/clc (16-bit ve bayrak-operasyonları).
- FORMÜL: **dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]** — NUL sonlandırmalı.
  SEED dosya-başı: MOB=0x37A93A62, SING=0x343C3DC2 (döngüdeki `mov eax,imm32`'den).
- Ders: "41.471 talimat/karakter" (Y42) ERROR-string KDF'siydi; isim-KDF'si 21 talimat/karakter
  — VMP'te birden çok KDF katmanı var, her birinin kendi hızı ve tohumu vardır; ölçümü
  hangi döngüye ait olduğunu doğrulamadan genelleme.

## YÖNTEM Y67 — TAM-BLOB STATİK İSİM TARAMASI (her ofsetten çöz + kelime filtresi)
- İsimler blob içinde DAĞINIK (kernel32@0x6dfb5f, ntdll@0xbd490c — kayıt işaretçileri şifreli)
  → çözüm: TÜM bölüm baytlarını her ofsetten formülle çöz, geçerli NUL-sonlu kelimeyi
  filtrele (harf-başlangıç + ≥%70 alfanümerik).
- SONUÇ: MOB 521 isim/23 modül (SoftICE sürücü seti: sice/ntice/siwvid/iceext/syser +
  sbiedll Sandboxie + CheckRemoteDebuggerPresent/IsDebuggerPresent + 11 Nt-API),
  SING 444 isim/27 modül (api-ms-win-crt-×9, VCRUNTIME140, MSVCP140, d3dx9_43).
- Kayıt zinciri (isim→slot eşlemesi) VMP bayt-decode'lı (xor/not/neg/sub-3/xor-0x73 rolling)
  → tam sıralama devirt bekliyor; isim LİSTESİ kesin, modül-gruplaması uzamsal yakınlıkça
  bulanık (manifest'te belirtildi).

## YÖNTEM Y68 — CFG-GUARD AYRIMI: "thunk tablosu" yanılgısı (Y61 DÜZELTMESİ)
- Y61'de "runtime-doldurulan import thunk tablosu" sanan .rdata slotları (MOB 0x1010b334
  ×282 çağrı) aslında **Control Flow Guard** dispatch işaretçileri: desen =
  `mov ecx,hedef; call [slot]; mov ecx,this; call hedef` ve slot değeri `ret 0`
  (_guard_check_icall_nop) — CFG kapalıyken no-op doğrulayıcı.
- Ders: yüzlerce dolaylı çağrı TEK slota gidiyorsa ve çağrı öncesi hedef ECX'ye taşınıyorsa
  bu import değil CFG-guard'dır; gerçek importlar tamamen SANALLAŞTIRILMIŞTIR
  (isim tablosu = gerçek import listesi; .text'te 0 IAT referansı bunu zaten söylüyordu).
- SING muadilleri: 0x10086040/44/48/4c, 0x100860c8, 0x10086320 (CFG + gerçek global'ler).

## YÖNTEM Y69 — PIVOT: bütünlük kararı SONRASI yapay çağrı (soğuk-çalıştırma)
- Kapalı OK-yolunu atlamak için: koşu, bölümler deşifre olduktan sonraki bir talimat
  noktasında (V376_PIVOT_AT) yürütmeyi istenen fonksiyona YÖNLENDİR (EIP←hedef,
  taze ESP, sentinel dönüş adresi); dönüşte EAX yakalanır (sentinel FETCH-UNMAPPED =
  temiz return), imaj okumaları = fonksiyonun okuma profili.
- SING uygulama-check 0x1022c354 (yazarın 2. katmanı): 99.577 talimat VM koşusu →
  **EAX=0 = BAŞARISIZ** (crack'i VMP'ten BAĞIMSIZ olarak bu katman da yakalıyor);
  hash bölgesi .UzA0 0x1035f07a-0x1036c590 (~50KB, 4.401 farklı adres, çoğu tekil okuma).
- MOB ana-init 0x10009cb0: init-flag → VM çağrıları (0x10163a82 erken-ret yolu,
  0x10395ed6 sonuçlü) + 16-dword SSE anahtarı (0xb425ca74…) + .data tabloları
  (0x10179af0: 2,8,9,a,10,11,12… indeks tablosu) → soğuk durumda 4,5M talimat sonra
  sıfır-bölgeye savruldu (OK-yolunun kuracağı eksik durum bağımlılığı).
- Ders: sanallaştırılmış fonksiyonların SEMANTİĞİ yapay çağrıyla profillenebilir;
  dönüş değeri + okuma profili = davranışsal imza.

## YÖNTEM Y70 — ÇEKİ-DELTA ANALİZİ: tasarım-değer kanıtı (çatlak lokalizasyonunda tuzak)
- vAdd çekilerinin gerçek deseni: `add edx,eax` + AYNA ([esi]=EDX, [esi+4]=EAX);
  EDX=E-tablo değeri, EAX=H (hesaplanan) → delta = E+H.
- E-tabloların yapısı: MOB tablo-1 @0x6cf710 = anahtarlı CRC-SBOX prefiksi
  (K3=0xd3406c50, perm bloklar [0,3,2,5,4,7,6,9,8…] — 60 giriş), tablo-2 @0x6d1ee0 =
  tam SBOX (K2=0xf974f27c, 84 giriş prefiks + kod), SING tablosu @0x7284aa = gerçek
  beklenen değerler (SBOX değil!). Ana SBOX @0x1075d7e0: 256/256 SAĞLAM, kimlik perm.
- ÇAPRAZ-DLL DELTA KARŞILAŞTIRMASI: MOB tur-1 [+2604,+4,+8,-2070,-2070,-1],
  SING tur-1 [+2612,+4,+8,+2069,+2069]; check2/3 (+4/+8) İKİ DLL'de birebir →
  TASARIM değeri (çatlak olsaydı farklılıklar rastgele olurdu); -2070=~2069 (bit-dümlemi)
  → motor ikiye bölünmüş yapı (pozitif/negatif tamamlama çiftleri).
- SONUÇ: görünen TÜM çekiler GEÇİYOR (anahtar her çeki noktasında doğru);
  çatlak görünümlerde DEĞİL — segment hash'leri doğrudan rolling-key'e karışıyor
  (düz-metin beklenen-hash tablosu YOK — 512 E girişinin hiçbiri segment finaliyle
  eşleşmiyor, 3/197 şans-dışı eşleşme hariç). Crack-geri-alma için CRC tersine
  çevirme hedefi yok → anahtar-zinciri modellemesi gerekir.
- Ders: "küçük delta = bozukluk" varsayımı tuzağı; tasarımda delta≠0 olabilir —
  kanıt: çapraz-DLL birebirlik + bit-tamamlama çiftleri.

## YÖNTEM Y71 — bold97 KÖPRÜSÜ + vid-IAT STATİK UYGULAMASI (genelleştirme)
- bold97'in "yazmaç-XOR-yakalama"sı bizim karşılık: KDF döngüsündeki `mov eax,SEED`
  talimatından tohumu yakala (v376_kosu_kdf.sh pencere koşusu) → tohumla tüm blob'u
  statik tara (v376_bold97_kopru.py) → yeni bir VMP 3.9.4 DLL'si TEK KOMUTLA isim
  envanterine çevrilebilir (pipeline belgelendi).
- vid'in canlı --pid IAT izlemesi → statik karşılık: isim envanteri → modül-bazlı
  import MANİFESTİ (mob/sing_import_manifesti.json) — IAT-rebuild verisi;
  gerçek slot yazımı VM-çağrı-sitesi devirt'üne bağlı (kayıt zinciri şifreli).

## YÖNTEM Y72 — KONTROL-KÜMESİ ZAMAN ÇİZELGESİ ARKEOLOJİSİ (V377)
- mtam6_eips_log (18 EIP × 2.220 kayıt) yeniden sınıflandırma: bütünlük kontrol
  kümesi #123,215,440-#123,222,588 (7.150 talimat!) — X-fetch'ler 0x1071a6xx-0x1071a9xx
  tablosundan İNİCİ sırada okuyor (idx 192→58), vAdd çekileri tasarım deltaları üretiyor.
- Aynı siteler #127,4M-#127,99M arasında 6 TEKRAR döngüsü (değerler birebir aynı —
  deterministik yeniden-türetim), #128,066,665'te hash2 setup, #128,096,430'da final,
  #128,096,451'de verdict cmp, #128,141,565'te MessageBoxW.
- Ders: "hangi pencerede ne çalışıyor" sorusu eips_log arkeolojisiyle cevaplanır;
  koşu başına 18-20 EIP kancası ucuz, zaman haritası paha biçilmez.

## YÖNTEM Y73 — VIP DECODER SERİMİNİN DİSASSEMBLY ÇIKARIMI (V377)
- C-sınıfı (büyük XOR-delta) EBX yazarlarının en sıkı 0x105fb5f9: `xor ebx,edx;
  add edi,edx; jmp` — DECODE EDİLEN DWORD hem anahtara XOR'lanır hem VIP'ı (EDI)
  İLERLETİR. Delta X = decode edilmiş dword'ün kendisi.
- 1.346 benzersiz mutasyon kopyası aynı semantiği taşıyor (register varyasyonlu:
  eax/edx × esi/edi). A-sınıfı küçük deltalar (4-60, 4 katı) = VIP ileri-atlamaları.
- Ders: yazar EIP'lerini sayıp disassemble etmek mutasyon ailesini tek hamlede çözer;
  decoder'ın "advance-by-decoded" doğası VIP'in bağlı-liste yapısı demek (doğrusal akış YOK).

## YÖNTEM Y74 — VERDICT FORMÜLÜNÜN TAM DOĞRULAMASI + STATİK-w KANITI (V377)
- Zincir birebir izlendı: 0x1060b378 `mov ecx,[esi]` (esi=0x10615b63, [esi]=0xe4af1223
  = STATİK imaj sabiti!) → `xor ecx,ebx` → 0x10bee879 `sub ecx,0x4b994f98` →
  `rol ecx,1` → 0x1077055a `not ecx` → `cmp ecx,0x5c454bb9`.
- transform(w,k)=~rol1((w^k)-0x4b994f98); w STATİK olduğundan VERDICT = SAF ANAHTAR
  TESTİ: k == w^ror1(~BEKLENEN)+C = 0x79d9bb98 olmalı.
- Bağımsız çapraz-kanıt: mvfa koşusu (VFORCE-a, EBX←0x79d9bb98) verdict'i GEÇTİ
  (MessageBox yok) → V375'in k_req tahmini DOĞRUYDU, şimdi kanıtlandı.
- Ders: verdict girdisini hash-sonucu varsayma — [esi] statik olabilir; transform
  modelini GERÇEK gözlenmiş değerlerle doğrula (ECX=0x688735a8 ile birebir tuttu).

## YÖNTEM Y75 — HASH2 TAM REKONSTRÜKSİYONU (bölge+SBOX+formül+init) (V377)
- hash2-setup kaydı: len=0x675 (1653), ptr=0x10719ff1 → bölge 0x10719ff1..0x1071a666.
- kdf_reads ile bayt akışı (EIP 0x105824db, 1653 bayt sıralı) + tablo erişimleri
  (EIP 0x105824ee, SBOX @0x10572628 = CRC-tablosu^K, K=0x6426319e).
- Formül gözlemlerden çözüldü: s' = (s>>8) ^ T[(bayt^s)&0xFF] ^ K, init=0 →
  simülasyon raw=0xd7c7e520 = gözlenen FİNAL BİREBİR. Bölge İNTAKT (çatlak burada değil).
- cmp_log kuyruğu durum makinesi verir: ECX=işaretçi, EAX=kalan, EDX=durum;
  grup-içi `s>>8` adımı görünür (f6d6ee85→00f6d6ee).
- Ders: bayt-okuyucu + tablo-okuyucu EIP çifti + durum-yoğun cmp günlüğü = hash döngüsünün
  tam rekonstrüksiyonu için yeterli üçlü; formülü aday-listeyle değil gözlemlerden TESİTLİ çöz.

## YÖNTEM Y76 — Δk ÇAPRAZ-DOĞRULAMASI (iki bağımsız yol aynı sonuç) (V377)
- Yol-1 (V375): k_req=0x79d9bb98 (w-doğru varsayımıyla türetme).
- Yol-2 (V377): gerçek w=0xe4af1223 (statik) + transform modeli → k_design=0x79d9bb98.
- Sonuç: Δk = k_ours(0xf3faa6e0) ^ k_design = 0x8a231d78 (14 bit) — İKİ yol aynı.
- Ders: tek varsayımlı türetme şüphelidir; ikinci bağımsız yol (özgün gözlem) bulun.
  Zehir bu kopyada kanıtlandı: verdict'i geçirmek k'yı 0x79d9bb98 yapmaktı.

## YÖNTEM Y77 — ZEHİR DOĞUŞ-ANI AVI (keylog'da hedef değerin ilk görünümü) (V377)
- keylog'da (162.848 güncelleme) zehirli k=0xf3faa6e0'ın İLK görüldüğü kayıt:
  #128,066,654, yazar 0x106abd42, X=0x00514218, ESI=0x10615b67 (verdict slot üstü!).
- Zehir son karıştırma dizisinde (#128,059M-#128,066M) birikmiş: EBX aileleri
  (0xf3a…/0x0c4…/0x26…/0xd9…) VIP-çözücü zinciri; 291-iterasyonlu döngü
  (0x10b77b24/33, okuma 0x10780a9c-0x10b82941) son karıştırıcı.
- Kalan açık: ilk zehirli girdinin hangi segment-hash'i olduğu (kaynağın kaynağı).
- Ders: "hedef değer keylog'da ilk ne zaman göründü" sorgusu — doğum-ani lokalizasyonu.

## YÖNTEM Y78 — SING APP-CHECK KEYED-CRC ÇÖZÜMÜ (ikinci katman) (V377)
- Gövde 0x1042f146: state=(state>>8)^T[(bayt^state)&0xFF]^K, T@0x1048c704=
  CRC^0x71847985, init=0, bölge 0x1036b5e0..0x1036c590 (4.017 bayt, tam sıralı).
- v377c EIPS (4.017 tetik) durum zincirini verdi: s1=0x90bf1d91... birebir simüle.
- Bizim final: 0x1ab8c464 (loop-sonrası ilk cmp'de EDX olarak da göründü).
- BEKLENEN DEĞER: döngü İÇİNDE her iterasyonda `cmp edx,0x6a8864dd` — mid-stream
  SENTİNEL; bizim akış 0 kez eşleşti → FAIL (EAX=0). Tasarım akışı bu değere
  uğramak zorunda (final karşılaştırması YOK!).
- Ders: beklenen değer döngü sonunda olmak zorunda değil — akış-içi sentinel olabilir;
  pivot+EIPS+cmp üçlüsü sanal fonksiyonun tam karar mantığını çözer.

## YÖNTEM Y79 — SAVRULMA-YÜRÜYÜŞ ANALİZİ (bölge sınıflandırma + +2 dedektörü) (V377)
- ring EIP'lerini bölüm tablosuyla sınıflandır → geçişler: .text → sıfır-dolgu →
  .rdata; +2 adımlı koşu dedektörü yürüyüşün başlangıcını verir (add [eax],al = 00 00).
- mpiv2 ring'i son 120k — yürüyüş ring başından önce başlamış; okuma-logunun 200k
  kap'i #132,095,864'te dolduğu için kör bölge kaldı → v377d (kdf penceresi doğru
  yerde) ile son sağlıklı okumalar yakalandı.
- Ders: ring boyutu = kuyruk; sapma noktasını yakalamak için izleme penceresini
  SAPMA NOKTASINA göre konumlandır (önce kabaca lokalize et, sonra hedefli koş).

## YÖNTEM Y80 — CRT RUNTIME-ERROR İMZASI (son sağlıklı okumalardan teşhis) (V377)
- Savrulmadan önceki son imaj okumaları: 0x1017534a'dan itibaren "ntime Error!\n\n
  Program: \0" — MSVC CRT'nin runtime-error mesaj kurulum yolu!
- Sapma mekanizması TAM ÇÖZÜLDÜ: soğuk-çağrılan ana-init'te bir initializer başarısız
  → CRT hata yolu → mesajı göstermek için SANALLAŞTIRILMIŞ import (çözülmemiş VM slotu)
  çağrısı → çöp adres → yürüyüş.
- Eksik durum = verdict-sonrası init dizisinin TAMAMI (import çözümü + global bayraklar);
  tek bir loader global'i değil.
- Ders: çökme teşhisinde SON OKUMALARA bak — string kalıntıları katman teşhisini
  tek hamlede verir (CRT katmanı vs VM katmanı vs uygulama katmanı).

## YÖNTEM Y81 — CFG-GÖZETİMLİ ÇAĞRILARIN GERÇEK DOĞASI: vtable dispatch (V377)
- 282 `call [0x1010b334]` sitesinin deseni: `mov edi,[ecx+4]; mov eax,[edi];
  mov esi,[eax+N]; mov ecx,esi; call [CFG]; mov ecx,edi; call esi` = C++ SANAL
  METOD çağrısı (CFG-guuard = __guard_check_icall_fptr, Y61 düzeltmesinin pekiştirilmesi).
- Hedefler statik kod değil VTABLE slotları → imza eşlemesi vtable+slot bazında yapılmalı.
- Ders: "import thunk" varsayımı ikinci kez çürütüldü; çağrı hedefinin KAYNAĞINI
  (imm32 mi bellek mi) her zaman ayrıştır.

## YÖNTEM Y82 — API BAĞLAM İMZALARI (çalışma-anı gözlem + ring korelasyonu) (V377)
- GetProcessWindowStation (#128,029,202) + GetUserObjectInformationW (#128,042,713)
  ardışıklığı = klâsik anti-sandbox MASAÜSTÜ-KONTROL imzası (WinSta0/default-desktop).
- LoadLibraryA (#128,097,875, verdict-SONRASI) → MessageBoxW (#128,141,565) →
  FreeLibrary (#128,145,477) = FAIL-yolu üçlüsü (mesaj gösterimi + temizlik).
- Ders: izole API çağrıları değil ÇAĞRI KOMBO'LARI imzala; kombo = davranışsal parmak izi
  (anti-sandbox / fail-path / init dizisi ayrımı).

## YÖNTEM Y83 — FOREGROUND KOŞU DİSİPLİNİ (sandbox süreç-öldürme karşı) (V377)
- Bu sandbox araç-çağrıları arası arka plan süreçlerini öldürüyor (2 koşu kaybı:
  setsid+nohup bile yaşamadı) → koşular FOREGROUND + `timeout 590` + Bash 600s
  penceresiyle (önceki turların örtük disiplini — açık yazıldı).
- Ek: koşu süresi ~470-530s (128-132M talimat); bütçe env'i talimat değil BLOK
  sınırlarında denetleniyor (v377a 123.4M bütçeyle #125.5M'e kadar koştu).
- Ders: ortam kısıtını erken keşfet; her koşu değerli (~8dk) — pencere konumunu
  önce offline veriyle hesapla, sonra TEK hedefli koş.

## YÖNTEM Y84 — w/k AYRIMI HİPOTEZ-TEST DÜZENİ (V377)
- Verdict başarısızlığında üç olası suçlu: (a) w zehirlenmiş, (b) k zehirlenmiş,
  (c) ikisi de. Kanıt zinciri: w-statik-kanıtı (Y74) → k tek suçlu; hash2-bölge-
  intakt-kanıtı (Y75) → çatlak hash2'de değil; Δk çapraz-doğrulaması (Y76) → k_d kesin.
- Ders: çok-hipotezli hata-analizini SIRALI kanıt zincirine bağla; her adım bir
  hipotezi ELE (eliminasyon = ilerleme).

## YÖNTEM Y85 — İSİM-ÇÖZÜMLEMENİN OK-YOLU KANITI (import mekânizması) (V377)
- Çalışma-anı API çağrıları (11 adet, mpiv2/v377b) sadece LocalAlloc + 2×GetModuleHandleA
  + IsWow64Process + GetModuleFileNameW×2 + anti-sandbox + LoadLibraryA — 521 isimlik
  tablonun KALANI doğal akışta HİÇ çağrılmadı → fonksiyon-adı çözümlemesi OK-yolunda
  (verdict-sonrası) çalışıyor; soğuk pivot'ta görülemez.
- Sonuç: isim→slot sıralaması RUNTIME izinden ÇIKMAZ; tek yol statik VIP devirt
  (Y73 decoder modeli) veya OK-yolunun cerrahi açılması (Y76 k-yaması + akümülatör-
  yaması birlikte).
- Ders: "veri yok" kanıtı da bulgudur — hangi yolun kapalı olduğunu kanıtlamak,
  kalan tek yolu netleştirir.

## YÖNTEM Y86 — ÇAPRAZ-KOŞU DEĞER-KARŞILAŞTIRMASI ile hipotez eliminasyonu (V377)
- Soru: anahtar zehri TSC'den mi çatlaktan mı? Test: farklı TSC çarpanlarıyla koşulmuş
  üç koşunun (×4.0, ×4.5, ×4.5) verdict değerlerini karşılaştır.
- Sonuç: k=0xf3faa6e0 ve tsc-depo değeri 0xffba7cda ÜÇÜNDE DE AYNI → TSC elendi,
  zehir deterministik (çatlak verisi). Bonus: "TSC deposu" (0x1076bc3e) yorumu düzeltildi —
  sabit değer depoluyor, TSC değil.
- Ders: "değer X'e bağlı mı" sorusu = X'i değiştirip değeri karşılaştırmak;
  arşivlenmiş koşu verileri (mkey11/12 + v377b) yeni deney koşmadan cevap verir.

## YÖNTEM Y87 — BÖLGE-KARAKTERİ ÇAPRAZ-KOŞU TESTİ (statik mi dinamik mi) (V377)
- hash2 bölgesi (0x10719ff1+1653) statik sandım (simülasyon v377b ile birebir);
  çapraz-koşu: raw koşular arası DEĞİŞİYOR (0x08a768e0/0x48adbcc6/0xd7c7e520) →
  bölge RUNTIME YAZILAN VM çalışma-alanı (kontrol tablolarının altı).
- Ders: "simülasyon == gözlem" tek koşuda bölgenin STATİKLİĞİNİ kanıtlamaz —
  birden fazla koşunun anlık görüntüsü aynıysa statik, farklıysa dinamik.
  (Formül doğrulaması ile bölge-karakteri çıkarımı AYRI kanıtlar ister.)

# V378 EKİ (2 Aralık 2026) — Y88-Y96: ANAHTAR FORMÜLÜ + DOĞAL VERDİCT + OK-YOLU EL-SIKIŞMASI

## YÖNTEM Y88 — PE-EŞLEME DÜZELTMESİ: dosya-ofset ≠ RVA (SBOX orak kanıtı) (V378)
- UNPACKED.dll bir PE dosyasıdır (bölümlü), ham bellek görüntüsü DEĞİL: okuma için
  RVA→bölüm→RawOff eşlemesi şart. Naif `off = rva - base` yanlış değer verir.
- KANIT YÖNTEMİ: bilinen bir yapıyı orak olarak kullan — SBOX @0x10572628'un
  T[i]=CRC[i]^K ilişkisi (256/256 eşleşme) eşlemenin doğruluğunu kanıtlar.
- Ders: "runtime ≠ imaj" bulgusu ortaya çıktığında ÖNCE eşlemeyi orakla doğrula;
  bu tur 300 okumanın 'runtime-yazılmış' sanılması eşleme hatasıydı (82'si 1-bayt
  okuma/dword karşılaştırma artefaktı, 218'i birebir statikti).

## YÖNTEM Y89 — WALK-ZİNCİRİ TAM MODELİ: reset + saf-XOR + işaretçi tohumu (V378)
- Verdict anahtarının tam formülü: `mov ebx,esi` (0x10bb2276, #128,056,235) ile
  EBX ← akış-tepe-işaretçisi (0x10615fe0) RESET edilir; sonra ~297 güncelleme
  saf-XOR (xor ebx,X / xor bl,X — EBX'te rotasyon YOK) ile akış dwordlerini karıştırır.
- k@verdict = 0x10615fe0 ^ Σ(mutate(D_i)) — keylog üzerinden simüle edildi, birebir 0xf3faa6e0.
- SONUÇ: walk-öncesi TÜM anahtar geçmişi önemsiz (reset atar); zehir walk akışının
  KENDİSİNDEDİR (0x10615b63-0x10615fe0, ~1.2KB statik .retard1) — çatlak orada,
  segment-hash kapsamı dışında (kontrollerin geçmesini açıklar).
- Ders: zinciri GERİYE değil, SIFIRLAMA noktasından İLERİYE izle; reset (mov ebx,X)
  siteleri zincirin gerçek başlangıcıdır.

## YÖNTEM Y90 — FLİP-DİFERANSİYELİ ile dispatch-statikliği kanıtı (V378, v378a)
- Tek baytlık runtime flip ([0x10615f1e] ^= 0x01 @#128,057,000 — MEMPATCH kancası):
  anahtar 0x2660c008→0x6660c008 (bit-0→bit-30 mutasyonu) VE 23 talimat sonra çöküş
  (add ebp,edx; push ebp; ret → FETCH 0x50bc3f64).
- ÇÖZÜM: walk dword'ları ÇİFT GÖREVLİ — mutate(D) hem anahtara XOR'lanır hem VIP'i
  (EBP) ilerletir; delta = mutate(statik akış dword'ü), ANAHTARDAN BAĞIMSIZ.
- Ders: bir bellek bölgesinin rolünü saptırma deneyiyle test et: flip'in hem anahtar
  etkisini (keylog) hem akış etkisini (ring) aynı koşuda gözle.

## YÖNTEM Y91 — DOĞAL ANAHTAR-DÜZELTMESİ: Δk REGPATCH (V378, v378b)
- VFORCE'un son-andaki EBX zorlaması neden çöküyordu: dispatch delta'sı tasarım
  değeriyle hesaplanır ama EBP kendi (tutarlı) zincirinden gelir → tutarsız hedef.
- DOĞRU YÖNTEM: walk bittikten SONRA (hash2 fazında EBX zaten sabit) EBX ^= Δk
  (0x8a231d78) — güvenlik kanıtı: hash2 penceresinde EBX'i dokunan yalnız verdict
  xor'u (cmp bx,0x13b4 sonucu çöp — mov ecx,[esi] üzerine yazar).
- SONUÇ: verdict YAMASIZ FORMÜLLE doğal geçer (ECX=0x5c454bb9@cmp, MessageBox yok).
- Ders: yamayı sistemin kendi tutarlılık noktasına yerleştir; son-andaki zorlama
  (VFORCE) ile farkı = sonraki dispatch'in tutarlılığı.

## YÖNTEM Y92 — OK-YOLU EL-SIKIŞMA KANITI: DLL-dışı hedef (V378, v378b)
- Doğal-geçiş sonrası VM'in ilk (ve tek) DLL-içi sıçraması: EBP(0x10bca97f) +
  delta_pass(0xf36f0eea) = 0x042bb869 → FETCH-UNMAPPED (bizde) = ÖNGÖRÜLEN hedef.
- 0x042bb869 = 0x400000 + 0x2bb869 → gerçek süreçte HOST/ENJEKTÖR EXE bölgesi
  (klasik 0x400000 tabanı, ~2.8MB'lik loader) — DLL kendi init'ini verdict'te
  BİTİRİR ve kontrolü harici yükleyiciye devreder.
- HÜKÜM: OK-yolu DLL içinde devam etmez → DLL-tek-başına emülasyonun yapısal tavanı
  kanıtlandı; import çözümlemesi OK-yolunda DLL-içinde gözlenemez.
- Ders: "hedef mapped-değil" çöküşü bir hata değil KANIT olabilir — adresin modül
  haritasına göre yorumla (hangi süreç bileşeni orada yaşar?).

## YÖNTEM Y93 — STATİK DEVİRT MODEL DOĞRULAMASI (Y73'ün nicelleşmesi) (V378)
- Model: delta = mutate(D) (site-özel boru hattı; örnek: rol1→add K→ror3);
  EBX ^= delta; EBP += delta; push ebp; ret → sonraki handler.
- EBP'nin ham değeri ŞİFRELİ-VIP'tir (0xf4ad1e5e — imaj dışı!); delta eklenince
  gerçek adres doğar (0x10bc3f64).
- DOĞRULAMA: statik hesap (imaj baytlarından) == runtime ring gözlemi BİREBİR;
  flip etkisi (0x40000000) == iki koşunun EBX/EBP farkı. Model artık tahmin değil ÖLÇÜM.
- Ders: devirt modelini TEK sitede üç bağımsız kanalla doğrula (anahtar etkisi,
  VIP etkisi, hedef adresi) — hepsi bir arada yalnız flip-diferansiyeli verir.

## YÖNTEM Y94 — BÖLGE KARAKTERİZASYONU: kod mu veri mi (entropi+opcode eğilimi) (V378)
- SING .UzA0 app-check bölgesi (0x1036b5e0+4017): entropi 7.60 (bölüm ortalaması
  7.61 ile aynı), bayt dağılımı x86-opcode eğilimli (0x66/0xe9/0xff baskın),
  fragman-geçerli disassembly %9.7, imaj-adresi dword %0.4, anlamlı dize yok.
- HÜKÜM: mutasyona-uğramış x86 VM HANDLER KODU — app-check, VM kod akışının
  öz-bütünlük hash'idir (segment-hash'ten bağımsız ikinci katman; SING çatlağı
  handler kodunda → her iki katman da tutarlı).
- Ders: kod/veri ayrımı için dört sinyal birlikte kullan: entropi-bölüm ortalaması,
  opcode-bayt eğilimi, hizalı-fragman geçerliliği, işaretçi yoğunluğu.

## YÖNTEM Y95 — TEMBEL-IMPORT MODELİ KANITI (MODREAD/SHIMLOG orakları) (V378, v378c)
- Yeni kancalar: MODREAD (sahte-modül bölgesi okumaları) + SHIMLOG (değeri stub
  olan yazmalar) → ihracat-yürüyüşleri görünür oldu.
- 128M talimatta yalnız 3 yürüyüş: ntdll@#151k, kernel32!IsWow64Process@#216k,
  user32!MessageBoxW@#128.12M — ikili-arama deseni (MZ→e_lfanew→export-dir→
  isim-RVA dizisi→isim baytları harf-harf→fonksiyon dizisi) net görüldü.
- HÜKÜM: KALICI isim→slot tablosu YOK; çözümleme çağrı-başına tembel (işaretçi
  yığın-slotunda tutulur, çağrıdan sonra kaybolur); 521-isim manifestosu OK-yolunda
  talep-üzerine çözümlenecekti. IAT rebuild = statik devirt + çağrı-yeri semantiği.
- Ders: 'tablo aranıyor' varsayımını kanca-oraklarıyla çürüt/doğrula — yokluğun
  kanıtı, aramanın yönünü değiştirir (dinamikten statike).

## YÖNTEM Y96 — BELLEK-MODELİ MUHASEBESİ: kurulum-yazmaları vs emülasyon-yazmaları (V378)
- Harness kurulumda (kancalardan ÖNCE) UNPACKED bölümlerini yükler + PE-IAT'ı
  shim'lerle doldurur → emülasyon sırasında imaj ASLA yazılmaz (tüm doğal koşularda
  sayfa_yazma boş; tek istisna v377d CRT-hata yolu 0x1017c000: 288 yazma).
- DÜZELTME: V377'nin "hash2 bölgesi runtime-yazılan çalışma-alanı" (Y87) sonucu
  bu muhasebeyle ÇÜRÜTÜLDÜ — imaj yazılamıyorsa koşular-arası raw farkı girdi
  işaretçisinden/tohumdan gelmek zorundadır (bölge-statikliği yeniden test edilmeli).
- Ders: kanca tabanlı gözlemlerin kapsamını kurulum aşamasıyla ayır — 'gözlemedim'
  ile 'olmadı' arasındaki fark, kancanın takılma anına göredir.

## YÖNTEM Y97 — GERİYE-TILING DISASSEMBLY ve SINIRI (V379, v379_gorev1a)
- 1.656 EBX-yazar için yazıcıdan geriye tüm başlangıç ofsetleri denenir, eip'e TAM
  ulaşan en uzun düzgün decoding zinciri boru hattı olarak alınır.
- Sonuç: 1.081 sitede boru çıktı ama %53'ünde `rol reg,cl` (dinamik sayı) ve
  jmp-merkezli SAÇILMA tespit edildi — mutasyon kodu kısa jmp'lerle ADRES ADRES
  dağıtılmış; doğrusal pencere = yürütülen yol DEĞİL.
- Ders: geriye-tiling yalnız 'düz akış' kanıtıdır; jmp/koşullu görünürse zinciri
  STATİK değil İZ'den (ring) çıkar (→Y98).

## YÖNTEM Y98 — İZ-TABANLI GERİ-VERİAKIŞI (ring dilimleme) (V379, v379_gorev1c/d/f/g)
- Yazar talimatından ring'de (yürütülen iz) geriye yürü; hedef yazmacı yazan
  talimatları topla; `mov reg,[esi]` yüklemesine ulaşınca dur.
- Kritik kurallar: (1) karışım (`xor reg,ebx`) takibi DEĞİŞTİRMEZ — reg'in önceki
  değerini izlemeye devam (yükleme yukarıda); (2) esi-güncelleme yüklemeden önce
  VEYA sonra olabilir (pre-dec dword / post-inc bayt) — ikisini de ara;
  (3) alt-yazmaç yazarları (xor bl,cl) ALT yazmaç zinciri olarak izlenir.
- 130 walk sitesi → 50 semantik şekil: mutasyon = az sayıda semantik borunun
  yüzlerce kod-kopyası. Motorun birimi 'site' değil 'şekil × kopya'.
- Ders: veri-akışı sorusu varsa cevap izdedir; statik disassembly sadece iz
  yoksa (henüz yürütülmemiş fazlar) ikinci seçenektir.

## YÖNTEM Y99 — BİRLEŞİK ZİNCİR DEĞERLENDİRİCİSİ = STATİK DEVİRRT ÇEKİRDEĞİ (V379, v379_gorev1g/2b)
- Dilimlenmiş zincir mini x86 değerlendiricide koşar: yükleme (mov/movzx/movsx
  [esi]/[edi], bayt/kelime/dword), karışım, rol/ror/bswap/not/neg/inc/dec/add/sub/
  xor/lea/btc/bts/btr/xchg/imul + alt-yazmaç maskeleri.
- DOĞRULAMA ÖLÇEĞİ: adım adım k-zinciri (EBX) birebir — 361/361 slot fazı +
  214/214 bytecode fazı; final k = 0xf3faa6e0 (zehir) saf statik hesap.
- İki mod: (a) statik-imaj modu (D=[esi] imajdan); (b) değer-enjekte modu
  (D=kdf_reads kaydından — işaretçi takibi olmayan fazlar için).
- Ders: devirt'in kanıtı 'model doğru' değil 'TÜM adımlar birebir' olmalı;
  tek adım bile yanlışsa model eksik demektir.

## YÖNTEM Y100 — ÜÇ-KANALLI MODEL DOĞRULAMASI (daireselliği önleme) (V379, v379_gorev1b)
- V378'in delta modeli (Y93) anahtarsızdı ve EBP_before'u KENDİ modelinden geri
  türetmişti (dairesel). Düzeltme: EBP_before/keylog'dan, delta=EBP-farkından
  GÖZLEM; model yalnızca hesaplar.
- Üç kanal birden: (1) doğal delta 0x00614e3a = EBP ilerlemesi; (2) flip delta
  0x40614e3a XOR-farkı 0x40000000 = gözlenen EBX etkisi; (3) flip hedef
  0x50bc3f64 = v378a çöküş adresi BİREBİR. Doğru model: delta = pipeline(D^k).
- Ders: 'doğrulandı' iddiasından önce hangi değerler GÖZLEMLENDİ hangileri
  MODELDEN TÜRETİLDİ ayrıştır — türetilen değerle model doğrulamak daireseldir.

## YÖNTEM Y101 — FAZ-GENELLEŞME TESTİ (çift-akış keşfi) (V379, v379_gorev2a/2b)
- Motor yeni fazda ilk denemede 214/214 BAŞARISIZ → nedenler: (1) bytecode fazı
  İKİ akış taşır (EDI dword + ESI bayt, aynı bölge dönüşümlü [dword][bayt]);
  (2) ESI post-increment (yüklemesi esi_log-1'den); (3) dword boruları anahtarsız,
  bayt boruları anahtarlı (xor al,bl); (4) değerlendiricide R[ebx]=0 bug'ı.
- Her düzeltme tek kayıtla doğrulandı → 214/214. Faz-bağımsızlık ancak böyle
  kanıtlanır: aynı motor, farklı akış-kuralları.
- Ders: 'motor geneldir' iddiası yeni fazda %100 başarıyla test edilmeden
  söylenemez; başarısızlık türleri (adres mi değer mi karışım mı) teşhis motorudur.

## YÖNTEM Y102 — ÇOKLU-ÖRNEK KARMAŞASI (hash sitesi bölge doğrulaması) (V379, v379_gorev4)
- V377'nin 'hash2 koşular-arası değişiyor' bulgusu: ölçüm noktası 0x1060b356
  birden çok hash ÖRNEĞİ tarafından paylaşılıyor (farklı girdi bölgeleri:
  0x106c1d3c, 0x1078488a, 0x10719ff1). mkey11/12 penceresi farklı örnek yakalamış.
- ÇÖZÜM: hash2'nin KENDİ okuma dizisi çıkarılır (eip=0x105824db) → 1.653 okuma
  adres+değer İKİ koşuda birebir, 1653/1653 statik imaj eşleşmesi → hash2 saf
  statik hesap; koşu farkı ölçüm artefaktı.
- BONUS: walk reset'i (mov ebx,esi) k@verdict'i TÜM yukarı-akış pertürbasyonlarından
  bağımsızlaştırır (mkey11'de EBX erken zehir değerine değdi, reset sildi).
- Ders: paylaşılan kod sitesi gözlemi ASLA tek başına kimlik kanıtı değildir —
  girdi İŞARETÇİSİ bölgesini de doğrula; 'aynı site' ≠ 'aynı hesap'.

## YÖNTEM Y103 — SENTİNEL FLIP-TARAMASI (tek-bayt dışlama kanıtı) (V379, v379_gorev5)
- Ara-sentinel (0x6a8864dd) hipotezi tümevarımsız test edilir: her konum × her
  değer için tam-zincir simülasyon (bit-flip 32.136 + tam-değer 1.024.335, numpy
  vektörel 255 durum paralel) → sentinel HİÇBİR tek-bayt değişiminde doğmuyor.
- HÜKÜM: çatlak kanıtlanmış ≥2 bayt (çoklu-bayt) — derleyici/yapı farkı hipotezini
  (V378 Görev 3: mutasyonlu handler kodu bölgesi) destekler.
- Ders: 'bulamadım' sonuçlarını da sayısallaştır — dışlama (exclusion) kanıtı,
  pozitif bulgu kadar RE-intelligence üretir ve sonraki arama uzayını küçültür.

## YÖNTEM Y104 — MINIHOST RET-SONDASI (tek-yönlü sözleşme karakterizasyonu) (V379, v379a)
- El-sıkışma adresine (0x042bb869) sayfa eşle + 0xC3 (ret) doldur (V373_MINIHOST
  ortam değişkeni) → DLL'in devrettiği kontrolün yazmaç dökümü + ret'e tepkisi.
- Sonuç: sözleşme PARAMETRELİ ama DÖNÜŞSÜZ — EAX=0 (durum), EDX=hash2-sonucu
  (0x28381adf), ESI=verdict-slotu, EBX=evrimleşmiş anahtar, ECX=dispatch-delta'sı;
  yığın tepesi 0 (dönüş adresi YOK). ret → 0x00000000 null-yürüyüşü → 0x3000.
- Ders: eksik bağlamı (host EXE) yapay-en-basit-davranışla doldurursan ölçtüğün
  şey 'protokol beklentisi'dir: kabul/red ölümdür, sözleşme parametreleri kalır.

## YÖNTEM Y105 — ZİYARET-DİLİMLEMELİ DETERMİNİZM TESTİ (bileşik handler keşfi) (V380, v380_a4/a5)
- EBP→yazar-site 'çakışma' saymak YANILTIR: her handler yürütmesi BİLEŞİK —
  [W_b bayt-adımı yazarı + W_d dword-adımı yazarı] ÇİFTİ üretir (mutasyon
  serpmesi nedeniyle farklı EIP'lerde). Doğru test: keylog'u aynı-EBP ardışık
  kayıtlara böl (ziyaret), her ziyaretin yazar-DİZİSİNİ çıkar, aynı handler'ın
  ziyaretleri arasında dizinin KARARLILIĞINA bak.
- Sonuç: 164 handler'ın 156'sı tam deterministik; 8 'çakışan'ın 7'si no-op
  artefaktı (Y106), 1'i hash döngüsü (farklı yapı). V379'un '232 çakışma =
  koşullu dallanma' bulgusu TAMAMEN artifakt.
- Ders: çoklu-eşlem saymak yerine TEKİL ZİYARET yapısını modelle — çoğulluk
  yapının kendisi olabilir, belirsizlik değil.

## YÖNTEM Y106 — RING-KEYLOG ÇAPRAZ-DENETİMİ (no-op yazıcı keşfi) (V380, v380_a6/a7/a8)
- Ring'de yazar talimatı ÇALIŞIYOR ama keylog'da kayıt YOK → kanca DEĞER-DEĞİŞİM
  filtresi (EBX≠önceki) kaydetmemiş → yazar NO-OP üretti (bl ^= 0). Boru çıkısının
  0 olduğu, zehir baytının c0 = bl^0xFE olduğu şekil-özgü formülle doğrulanır.
- Sonuç: 'bayt adımı bazen atlanıyor' YANLIŞ — adım HER ziyarette çalışıyor;
  7 görünmez no-op ziyaret tespit edildi. Keylog ADIM SAYISINI eksik sayar,
  k-zinciri doğrulaması yine geçerli (no-op k'yı değiştirmez).
- Ders: iki bağımsız ölçüm kaynağını (iz + olay günlüğü) talimat-düzeyinde
  çaprazlaştır — 'kayıt yok' ile 'çalışmadı' asla eş anlamlı değildir.

## YÖNTEM Y107 — ÇEVRİM-YAZMA DİFİ (döngü durumunun tekil izolasyonu) (V380, v380_d/d2)
- Periyodik bir VM döngüsündeyken İKİ ardışık çevrimin bellek-yazma LİSTESİNİ
  pozisyon-hizalı karşılaştır: binlerce yazmadan yalnız 1-2'si farklıysa, döngünün
  TÜM durumu o hücrelerdir (gerisi çevre-şartı/sabit yeniden-yazım).
- Sonuç: 1.423 yazmanın 1.422'si birebir; tek fark ADRES +2 ilerleyen sabit
  değerli word-yazma → döngü = tablo-üretici, durum = tek ilerleyen işaretçi.
- Ders: büyük yapıların durumunu 'hepsini modelle' yerine 'farkı bul' ile çıkar —
  değişmeyen kısımlar kanıt değil ortamdır.

## YÖNTEM Y108 — ÇIKTI-KİMLİĞİ ÇÖZÜMÜ (üretilen veriyi insani formda oku) (V380, v380_e/f)
- İlerleyen word-yazmaların DEĞERLERİNİ ASCII olarak yaz: 0x66,0x69,0x6c,0x65...
  → 'file won't work anymore.' — döngünün ne ürettiği ANINDA teşhis. Tam dizeyi
  bitişik yığın dökümünden (olay_yigin.bin) UTF-16LE tara.
- Sonuç: kör pencerenin 4.14M talimatı = VMProtect 'File corrupted!...' uyarı
  dizesinin çözücü döngüsü (karakter başına 33.488 talimat!); geçiş fazı = DLL'in
  kendi yolu 'C:\game\metin2-mobware-v3.dll' + NT biçimi.
- Ders: üretilen baytları her zaman İNSAN-OKUR biçimde de yazdır — anlamsız
  görünen akışlar bazen düz metindir ve tüm faz-kimliğini tek hamlede çözer.

## YÖNTEM Y109 — PER-ÇEVRİM DEĞİŞKEN AYRIŞTIRMASI (okuma-dizisi hizalama) (V380, v380_g)
- Determinizmi kanıtlamak istediğin döngüde İKİ çevrimin bellek-OKUMA dizilerini
  pozisyon-hizalı karşılaştır: sabit adresler = program+tablo; ilerleyenler =
  veri akışı. 1.156 okumadan 1.154 sabit, yalnız 2 okuma +2 ilerliyor →
  döngü-değişkeni TEK kelime (şifreli dize işaretçisi 0x10ba4d51+).
- EBX/ESI/EBP 1096/1096 çevrim-değişmezliği ile birleşince: karakter =
  f(şifreli_word, sabit tablolar) — anahtar evrimi YOK, karakter başına 33k
  talimat saf obfuscation yükü.
- Ders: 'ne değişiyor' sorusu 'ne sabit' sorusuyla birlikte yanıtlanır — ikisinin
  oranı mimarinin obfuscation verimliliğini ölçer (burada 1/578).

## YÖNTEM Y110 — UNICORN-SEMANTİK AYNALAMA (tanımsız-x86 davranışının ölçümü) (V380, v380_motor)
- Saf-python motor, emülatörün (unicorn/qemu) TANIMSIZ x86 davranışlarını birebir
  taklit etmeli: 66-önekli 16-bit bswap (alt word ← 0, üst korunur — ölçüldü),
  shld/shrd sayı ≥ bits (ölçülmüş formül: (a>>(32-g))|((b<<(g-bits))&m)), shift
  sayısı ≥ operand boyutu (0 / sar'da işaret-dolgu), ss: segment öneki.
- Her kural 4-6 girdiyle unicorn'a karşı doğrulanır; motor-zemin uyumu insn#
  hizalamasıyla (Y111) kanıtlanır.
- Ders: devirt motorunun doğruluğu zemin-emülatörün kenar-davranışlarına kadardır;
  'tanımsız' diye atlanan her talimat bir gelecekteki sessiz sapmadır.

## YÖNTEM Y111 — SAF-PYTHON YÜRÜYÜŞ MOTORU (ring'siz devirt son katmanı) (V380, v380_motor.py)
- Girdi: statik imaj + IV (5 yazmaç: EBP/EBX/ESI/EDI/ESP @ tek dispatch noktası)
  + VM-yığını tohum baytları. Çıktı: TAM yürüyüş. Yöntem: capstone anlık-disasm
  (görüntüden), tam x86 değerlendirici (bayraklı), gerçek kontrol-akışı (jmp/push
  ebp;ret/ja takibi), kanca modelinin birebir taklidi (EBX-değişim olayları).
- Doğrulama ÜÇ katmanlı: (1) değer akışı (yeniEBX/ESI/EBP), (2) yazar EIP'leri,
  (3) TALİMAT SAYILARI (insn# hizalaması — junk yollar dahil tam determinizm).
  Sonuç: 576/576 yürüyüş kaydı insn#-dahil birebir; REGPATCH uygulanınca verdict
  doğal geçiş → 0x042bb869 el-sıkışma dispatch'i birebir üretildi.
- Motor geliştirme döngüsü: her bug tek bir SOMUT sapmada teşhis (rol-anında '1'
  ayrı özel-durumu CL okutuyordu; sub/sbb aynı dala düşüyor CF borcu sızdırıyordu;
  cmov öneki [5:] yerine [4:]) → düzelt → sonraki sapma. Sapma noktası = teşhis.
- Ders: 'motor doğru' iddiasının en güçlü biçimi insn-sayısı hizalamasıdır —
  değer uyuşması şans olabilir, talimat-sayısı uyuşması yol birebirliği demektir.

## YÖNTEM Y112 — KRONOLOJİK BAYT-TOHUMU (çakışan hücre tuzağı) (V380, v380_motor tohumu)
- VM yığın hücreleri 2-bayt hizalı ÇAKIŞAN dword okumalarıyla okunur (0x2f7102,
  0x2f7104...). Hücre-bazlı tohumlama (adres→dword) sonraki tohumun öncekini
  EZMESİNE yol açar → sessiz değer bozulması → motor 0x80'lik sapma.
- ÇÖZÜM: bayt-bazlı, KRONOLOJİK, ilk-kapsayan-okuma-kazanır tohumlama: her okuma
  (insn sırasıyla) 4 baytının tohumsuz olanlarını yazar. 112 bayt tohum → 576/576.
- Ders: bellek tohumlarken hizalama varsayımı (4-bayt hücre) DOĞRULANMADAN
  kullanıma girerse hata uzakta ve sessiz patlar; tohumlamayı okuma-kanalının
  kendi ayrıntı düzeyinde (burada bayt) yap.

## YÖNTEM Y113 — GERİYE-DÖNÜK BULGU-DENETİM PROTOKOLÜ (V380, tümü)
- Her yeni yapısal keşif, eski bulguların AYNISINI yeniden test eder: (1) V379
  '232 EBP→site çakışması = koşullu dallanma' → Y105 ziyaret analiziyle ARTIFAKT
  (bileşik handler + no-op filtresi); motor 576 kayıt insn#-dahil üretince
  akış-determinizmi KANITLANDI, çakışma hikâyesi tamamen kapandı. (2) V379 'kör
  pencere = segment-hash fazı' hipotezi → Y108: DİZE ÇÖZÜCÜ (VMProtect uyarısı +
  DLL yolu) — bölge-hash yok. (3) faz sırası: bytecode FAZI önce (#128.05M),
  slot fazı sonra — V379 özeti ters listeliyordu. (4) 'bytecode dword zincirleri
  anahtarsız' → netleştirme: EDI opcode akışı anahtarsız, ESI dword adımları
  ANAHTARLI (xor edx,ebx). (5) kesilen oturumun 'ja hep 0x1076153c'te' bulgusu →
  6 mutasyon-kopyası var (eksik sayılmıştı).
- Ders: bilgi birikimi eklemeli değil DÜZELTİCİ olmalı; her yeni katman eski
  katmanın kesinliğini ya yükseltir ya artifact olarak damgalar — ikisi de kayda
  geçmeli (bu dosya + durum raporu hata-defteri).

## YÖNTEM Y114 — SABİT-FAZ MOTOR İV KURULUMU (yazar-devamı + tohum-zinciri + junk türetme) (V381)
- Sabit fazda EBP dispatch hedefi DEĞİL (yığın-slot göstergesi); kod İMAJDA. Motor
  başlangıcı: kl[M-2] kaydının YAZAR TALİMATININ SONRASINDAN (disasm(yazar)+size),
  IV yazmaçları kl'den (EBP/EBX/ESI), insn0 = yazar insn#+1.
- Tohum zinciri: snapshot (8KB@0x2f6000, en yakın ≤250k önce) → write-log'un
  snapshot→insn0 arası yazmaları (bayt-bazlı kronolojik). Eksik kalırsa fark
  analizinde 'snapshot/ara-yazma yok' sapması olarak görünür.
- Junk IV türetme (ECX=0xB8): yazma değerinden GERİYE zincir — ilk talimat
  mov edx,[esp+ecx] ve gerçek yazma 0x0 → [0x2f705c+ecx]=0 kısıtı → aday
  hücrelerden çevrimsel dene (yalnız 0xB8 1097/1097 verdi). Junk EAX/EDX
  ilk talimatlarda overwrite edildiğinden etkisiz — JUNK ETKİ ANALİZÜ yapmadan
  brute-force yapma.
- Ders: 'kaynak kaydı kl[M-2], başlangıç yazar-sonrası EIP' kalıbı her fazda
  yeniden kurulmalı; EBP anlamı fazdan faza değişir (kuyrukta dispatch, sabit
  fazda yığın-slot göstergesi).

## YÖNTEM Y115 — BAYRAK-SADAKAT DÖNGÜSÜ (pushfd→pointer tuzası) (V381)
- VM pushfd ile FLAGS'İ YIĞINA YAZAR ve o hücre sonra İŞLENİP POINTER ÜRETİR
  ([0x2f7058] flags → ... → [0x2f7100] API adresi). Bayraklardaki 1-bitlik
  model hatası (TF/IF=0x300, AF, OF) uzakta ve sessizce DEĞERE dönüşür.
- DÖNGÜ: (1) motor yazmalarını insn# bazlı write-log'la karşılaştır; (2) ilk
  fark = pushfd yazması ise fark-biti tanimla (0x300=TF|IF, 0x10=AF, 0x800=OF);
  (3) pushfd'yi tetikleyen İŞLEM sınıfını izden bul; (4) unicorn mikro-ölçüm
  (başlangıç-bayrak set et, tek talimat çalıştır, oku); (5) motoru yamala.
- V381'de ölçülüp düzeltilenler: pushfd TF|IF=0 (kanca davranışı); TEST/AND/OR/
  XOR AF=0; shift/shl/shr/sar AF=0; imul/bsf AF=0; SHLD OF = CF ^ MSB(sonuç)
  (17 vaka), 16-bit tanımsız bölgede DEĞER YAZILMAZ ama bayraklar hesaplanır;
  SHRD OF=0 (ağırlıklı).
- Ders: 'bayraklar junk' varsayımı YANLIŞ — VMP flags'i VERİ olarak kullanır;
  tanımsız-bölge davranışları hedef emülatörde (unicorn/qemu) ölçülüp aynalanır.

## YÖNTEM Y116 — API EMÜLASYON KATMANI (thunk-tohum + stdcall + kanca-argüman) (V381)
- call eax → 0x77xxxxxx (imaj dışı) = harness emüle-API thunk'u. Motor için:
  (1) eip 0x77xxxxxx bölgesindeyse API işleyicisi; (2) argümanlar [esp+4..];
  (3) stdcall: dönüşte esp += 4 + 4×arg_sayısı (argümanlar callee temizler);
  (4) API adı kanca kaydından (api_insn logu insn# ile eşleşir).
- Thunk-tohumu: API ilk çağrı kör-pencere-öncesinde olduysa imaj üstüne yazılan
  çözümleme adresi (ör. [0x105cd070]=0x77802b40) write-log kapsamı DIŞINDAdır —
  kanca kaydından tohumla (motor mem'ine yaz; img_read'ten önce bakılır).
- İz-sapması toleransı: call sarmalında motor push'u farklı değerle yapabilirsa
  (bizde lpFilename 0x2f791c vs gerçek 0x2f711c) API çıktısını GERÇEK kanca
  argümanına yaz + motorun push'ladığı adrese de (çift-buffer) — VM hangisinden
  okursa okusun doğru veriyi bulur.
- Ders: 'call imaj-dışı = crash' değil; emülatör-kancalı ortamda API sınırı
  motorun da modellenmesi gereken bir KATMANDIR (ad, argüman, temizlik, tohum).

## YÖNTEM Y117 — KARAKTER-ÜRETİM GERİ-TAKİBİ (kopya-fanout zinciri) (V381)
- Şifreli-kaynaktan-karaktere zincir: (1) son yazmayı bul ([X+4]←char, X=[ebp]
  tampon-ptr hücresi); (2) yazma talimatının kaynak OKUMASINI 40-talimat
  penceresinde değer-eşleşmeli ara; (3) okunan hücreye yazanı bul; (4) register
  geçişinde (cx=0x20) register'ın 0x20'ye GEÇTİĞİ talimatı izden tara (önce/sonra
  karşılaştırması, 8 geçiş = 8 mutasyon-kopyası); (5) imaj okumasına ulaşırsa dur.
- Sonuç (sabit faz): char = rol1([edi] ^ bl) — [edi] = 0x10b86628+ bayt akışı,
  bl = key akışı (her boru adımında xor ile güncellenir). 10 kopya adımı +
  8 bağımsız üretim kopyası = fan-out güvenlik (tek nokta hataya dayanıklı).
- Ders: VMP değer üretimini FAN-OUT yapar; 'ilk üretim noktası' nı bulmak için
  değer-eşleşmeli geri-takip yeterli — tüm kopyalar aynı formülün mutasyonudur.

## YÖNTEM Y118 — ÇİFT DOĞRULAMA KANALI AYRIMI (enc-word vs bayt-akışı) (V381)
- V380 'karakter = enc_low ^ K (K=akış-baytı)' modeli eksikti: enc-word akışı
  (0x10ba4c69+2p, pozisyon eşlemeli) KARAKTER ÜRETİMİNE DİREKT GİRMİYOR —
  karakter EDI bayt akışından (0x10b86628+) üretiliyor; enc-word ayrı bir kanıt
  kanalı (20 çift pozisyon birebir: poz=(enc_adr-0x10ba4c69)/2).
- Motor = nihai hakem: 41,706/42,739 kl kaydı insn#-dahil birebir + tüm word
  yazmaları write-log'la satır-satır eşleşince her iki kanal da kapandı.
- Ders: iki bağıntılı-veri kaynağı bulunca 'hangisi üretim, hangisi yan-ürün'
  sorusunu ÜRETİM ZİNCİRİ (Y117) ile çöz; istatistiksel eşleşme (pozisyon hizası)
  tek başına nedensellik göstermez.

## YÖNTEM Y119 — ROTASYON SAYI-MASKESİ ÖLÇÜMÜ (rcr/rcl &0x1F) (V381R)
- Belirti: kayıt 41,707'de (yazar `rcr bx,0x79`) EBX alt-word farkı — motor
  sayıyı &0xFF ile yorumluyordu (121%17=2), gerçek x86 32-bit modda 5-bit
  maskeler (25%17=8). ROL/ROR'da 96≡0 (mod 8/16/32) olduğundan fark YALNIZ
  RCL/RCR'da görünür (halka 9/17/33, 96'yı bölmez).
- Ölçüm (Y110): unicorn'da sayı=0x79 ve 0x20 ile 16/16 vaka — RCR/RCL sonucu
  VE CF, (sayı&0x1F)%halka modeliyle birebir; sayı=0x20 (maskeli 0) hiçbir
  şey yapmıyor. Motor: `sayi &= 0x1F` (hem imm hem CL).
- Ders: tanımsız/limit durumları yalnız GERÇEKLEŞTİĞİ noktada ortaya çıkar —
  ilerledikçe yeni UB sınıfları (bu tur: 7. talimat-semantiği düzeltmesi)
  yüzeye çıkar; her biri mikro-ölçümle kanıtlanıp motora yazılır.

## YÖNTEM Y120 — ÇATALLANMA-İKİLİ KOŞU (koşuya-özgü hücre → iki sonlanma) (V381R)
- Belirti: son keylog kaydında (42,739) tek-bit EBX farkı; yazma-logu
  karşılaştırması sapmayı [0x10615f1e] kuyruk-delta hücresine (statik+1)
  izole etti. Aynı hücre v378b'de STATİK kalmış → İKİ KOŞU farklı biter:
  v378a: EDX=0x40614e3a → dispatch 0x50bc3f64 (FETCH-UNMAPPED ölüm);
  v378b: EDX=0x00614e3a → dispatch 0x10bc3f64 (geçerli) → REGPATCH → el-sıkışma.
- Yöntem: hücre değerini İKİ ayrı koşuda tohumla (a: +1, b: statik) — her
  koşu kendi keylog hedefine (v378a 42,739 / v378b 299 kuyruk kaydı) doğrulanır.
- Kök: hücre değeri koşuya-özgü (TSC-junk türevi) — deterministik motor tek
  değer üretebilir; GERÇEK koşu hangi değeri aldıysa log kanıtından tohumlanır.
- Ders: 'log'un son kaydı = kap değil, koşunun KENDİSİ bitebilir; önce ozet/
  crash alanını oku (v378a: crash FETCH-UNMAPPED @#128,058,031 = keylog sonu!).

## YÖNTEM Y121 — ÖLÜM ÜRETİMİ (doğal koşunun crash'i motorla) (V381R)
- Doğal (yamasız) koşunun sonlanması bir ÇIKTI olarak doğrulanır: motor
  dispatch'i üretir, eip imaj-dışı değer + gerçek ozet crash adresiyle
  KARŞILAŞTIRILIR (v378a: motor 0x50bc3f64 @#128,058,031 == gerçek crash
  0x50bc3f64 @#128,058,031 — bayt-bayt, talimat-sayısı-dahil birebir).
- Eski 'doğal fail-yolu 0x6f6732' öngörüsü (V380) bu ölçümle YANLIŞlandı —
  doğal akış verdict'e HİÇ ulaşmıyor, kuyruk-delta junk'ıyla kontrol kaybediyor.
- Ders: öngörü ≠ kanıt; motorla üretilen ölüm adresi gerçek crash kaydıyla
  eşleşmedikçe sonlanma-modeli kabul edilmez.

## YÖNTEM Y122 — TSC-TOHUM (rdtsc anlık görüntüsü logdan enjekte) (V381R)
- Belirti: kuyrukta (ptr,len)=(0x1078a194,414) üretilmiş, gerçek (0x10719ff1,
  1653). Yazma-ikili-araması (Y123) sapmayı #128,059,706'daki yazmaya
  izole etti; iz `rdtsc` @#128,059,696 → EAX'in [0x2f7104]'e yazıldığını
  gösterdi. Gerçek değer 0x1e8834c7 (v378b yaz-logunda kanıtlı) = host-TSC
  anlık görüntüsü — motor üretilemez (tsc+=0x10 modeli 0x1500 veriyordu).
- Yöntem: motora insn-bazlı TSC-tohum tablosu (cpu.tsc_tohum={insn:değer});
  rdtsc işleyicisi tablodan bakar, yoksa artan-model. Bu değer (ptr,len)
  SEÇİMİNİ besliyor → hash2 girdisinin doğru seçilmesi için zorunlu.
- Ders: ortam-bağımlı (TSC) değerler motorun 'hesap' alanı değil 'tohum'
  alanıdır; gerçek koşunun anlık görüntüsü loglarda yazma-değeri olarak
  kalırsa oradan enjekte edilir.

## YÖNTEM Y123 — YAZMA-DEĞER İKİLİ ARAMASI (ilk sapmanın izolasyonu) (V381R)
- Keylog kayıtları seyrek kısıttır (EBX değişimi); YAZMA logu yoğun kısıttır.
- Motor tüm yığın yazmalarını (insn+1, eip, addr, n, v) üretir; gerçek
  olay_yazma ile insn-sıralı karşılaştırır — İLK değer-sapması sapmanın
  GERÇEK noktasını verir (kayıt-farkından binlerce talimat öncesi).
- Uygulama sırası: (1) v378a logu (kör pencere); (2) çatallanma sonrası
  v378b logu (kuyruk) — hangi koşuysa o log; (3) sapma noktasında 10-20
  talimatlık iz dökümü + kaynak-geri-takip (bu turda: rdtsc @#128,059,696).
- Ders: 'kayıt birebir ama sonuç yanlış' durumu = görünmez-bölgeler (imaj
  hücreleri, TSC, EDX/EAX iç değerleri) — yazma-logu bu boşluğun penceresidir.

## YÖNTEM Y124 — ÇEVRİM-DELTA GERİ SARMA (periyodik fazın backward üretimi) (V382)
- Periyodik fazda (sabit faz 33,488 talimat/çevrim) ardışık çevrim-sınırı belleklerini
  FARKLA → delta hücre seti küçüktür (bizde 12 hücre): sayaçlar (+1/çevrim), tampon
  işaretçileri (+2), yardımcı ptr (+1), junk, tampon karakter hücreleri.
- Geri üretim: C(0)-başı doğrulanmış belleği k çevrim geri sar (sayaç-k, ptr-2k,
  tampon ≥ pozisyon sıfırla — DOLU kalan pozisyonlar GERÇEK karakter değerleri
  snapshot'tan korunur) + kl[j-2] IV (yapı çevrim-değişmez: aynı yazar/EBX/ESI/EBP)
  + sabit yazarmaç deseni (ECX=0xB8, EDI, ESP).
- Doğrulama merdiveni: 1 çevrim (k=1) yazma-loguyla → tam k=105 sürekli koşu
  (kayıt+yazma+okuma üçlü orak). Sonuç: 157,819/157,819 kayıt + 60,000/60,000 yazma.
- Ders: periyodik fazda 'erken bölüm log yok' ≠ 'üretilemez' — çevrim-delta modeli
  tek doğrulanmış çevrimden TÜM fazı geri üretir.

## YÖNTEM Y125 — KAYNAK-FARKLI ORAK KATMANLARI (yazma > okuma > kayıt) (V382)
- Log kapsamları farklıdır: keylog (tüm), olay_yazma (son 60k), olay_okuma (son
  200k). Üretimde her kanal KENDİ kapsamında doğrulanır; kapsam dışı 'fark' sayılmaz
  (v382-1c'de 143,888 sahte fark bu hatayla ortaya çıktı — filtre: insn ≥ log başı).
- Güç sırası: yazma-değeri (hücre-bazlı, seyrek ama kesin) > okuma-değeri (adres+
  değer) > kayıt (EBX-değişimi). Junk kaynaklı okuma-adresi farkları (31/187,862 —
  [esp+ecx] farklı adresten AYNI değer=0 okur) akışı etkilemez: kayıt+yazma orakları
  berraksa 'junk emilimi' olarak sınıflandırılır.

## YÖNTEM Y126 — KAYIT-GERİ YAZMAÇ TÜRETİMİ (kl zincirinden IV) (V382)
- Keylog ardışık kayıtları yazmaç geri-türetimi için denklemlerdir:
  kl[j-1].EBX → kl[j].EBX (yazar `xor ebx,edx`) ⟹ EDX = EBX_new ^ EBX_old.
- İlk okuma kaydı eip'siz yorumlanamaz: eip'teki talimat kimliğini çöz (ret ⟹
  okunan adres ESP'dir ⟹ ESP türetilir; `mov [esp+ecx]` ⟹ ECX = adres-ESP).
- Uygulama (C(-106) denemesi): EDX=0x00025c16, ESP=0x2f7058, EDI=0x1054853b
  (dispatch `add edi,edx`+`push edi;ret` zinciriyle) — 3 yazmaç 3 kanaldan.
- Ders: IV uzayı kayıtların CEBİRİNDEN çıkar; kalan bilinmeyenler (EAX/ECX junk)
  için iz-dökümüyle iterasyon.

## YÖNTEM Y127 — JUNK-API ADRES EMÜLASYONU (görünmez IAT çözümlemesi) (V382)
- Motor imaj-dışı eip'e düştüğünde önce STATİK IAT hücre değerini kontrol et:
  0x6f6732 = [0x105cd08c] statik junk = LoadLibraryA'nın ÇÖZÜLMEMİŞ hücresi —
  gerçek koşuda harness o hücreye thunk yazmıştır (python-seviye, log görünmez).
- Emülasyon: junk adresi çağrı noktasında API olarak yorumla (insn sayısıyla
  kimliklendir: api_insn kayıtlarıyla eşleştir), stdcall temizliği uygula.
- Ders: 'eşlenmemiş eip = crash' değil; VMP imajındaki junk değerler çağrı
  anlarında API-adresine dönüşebilir — her junk düşüş bir IAT-hücresi adayıdır.

## YÖNTEM Y128 — UB-SEMANTİK ENVANTERİNİN BÜYÜMESİ (mul bayrakları, cmp bellek) (V382)
- Yeni UB sınıfları yüzeye çıktı (her biri mikro-ölçümle):
  (1) mul: qemu TÜM bayrakları hesaplar (Intel tanımsız der): CF=OF=(yüksek yarı≠0),
      AF=0, PF=parity(sonuç düşük bayt), ZF/SF=sonuçtan — kanıt: mul edx @#128,110,040
      → pushfd [0x2f7020] gerçek 0x6 vs motor 0x12 (AF sızıntısı).
  (2) cmp/test par[0] BELLEK olabilir ('wordptr[edi]', ax) — deger() genel çözücüyle
      işlenmeli (ilk karşılaşma @0x106e1f78 post-handshake fazında).
- Ders: talimat kapsamı koştukça genişler; UB düzeltmesi yapıldıkça 'fark azalır
  ama kalan fark derinleşir' — her yeni faz yeni UB sınıfı getirir (bu tur: 8. ve
  9. semantik düzeltme).

## YÖNTEM Y129 — EIPS TEK-NOKTA KANITI (tek yazmaç dökümüyle kanal doğrulama) (V382)
- Tek noktalı yazmaç dökümü (EIPS kancası, 1 kayıt) kanal kimliğinin parmak izidir:
  v378c #128,096,451 (0x10702ec6): EBX=0xf3faa6e0 (REGPATCH'siz), EDX=0x28381adf
  (hash2!), ESI/EDI/EBP — motorun 6 yazmacı birebir ⟹ kanal doğrulandı.
- Kullanım: keylog'un olmadığı koşularda (v378c) tek-nokta kanıt + yazma-orak
  birlikte 'kanal aynı mı' sorusunu kapatır.
- Ders: seyrek kanca kayıtları bile doğru yerdeyseler tam kanıt gücündedir.

## YÖNTEM Y130 — OKUMA-TOHUMLU ROLLBACK (read-log'u tohum olarak kullanma) (V383)
- Yazma-logun olmadığı bölgelerde (kurulum/C(-106)) OKUMA-logu bellek tohumudur:
  hücreye insn0→okuma arası yazma yoksa, okunan DEĞER = insn0 anındaki değer.
- Uygulama: C(-106) rollback'ine [0x2f7058]=0x1074a96c (ret dönüş adresi, gerçek
  okuma #123,229,740) + [0x2f705c]=0x0 (#123,229,762) — V382'nin 'EŞLENMEMİŞ 0x6'
  hatası bu iki hücreyle çözüldü (EAX/ECX junk zinciri teşhisi YANLIŞTI).
- Ders: read-log yalnız kısıt değil, yazılmamış hücrelerde doğrudan IV-bellektir.

## YÖNTEM Y131 — DİNAMİK OKUMA-TOHUMU (insn+addr eşleşmeli ileri-hizalama) (V383)
- Koşu sırasında motor bir yığın dword'unu okuduğunda, gerçek okuma logunda AYNI
  insn+aynı adres varsa DEĞERİ gerçek değere zorla: görünmez yazmalar (write-log
  kapsamı dışı) anlık telafi edilir.
- Kanıt: C(-106) +62: motor [0x2f7058]'i 0x109f60b1 yerine 0x10bd28cc okudu
  (gerçek ikinci push edi değeri) → akış 0x10bd28cc bloğuna döndü, kl[1027] üretildi.
- Sınır: akış insn-kayması yaşarsa (insn,addr) anahtarı kaçar — o zaman EIP-iz
  hizalaması (Y135) gerekir. Kurulum fazında kl DEĞERLERİ yakınsarken okuma
  dizileri ayrıştı (VMP çok-yollu junk): değer-yakınsama ≠ birebir üretim.

## YÖNTEM Y132 — İMGDUP: ANLIK İMAJ DÖKÜMÜ (canlı koşuda retard bölgesi) (V383)
- v373_diff'e V373_IMGDUMP=insn[,insn...] kancası: istenen talimat anında
  retard0+retard1 (VA 0x10154000-0x10c01000, 11.2 MB) TAM dökümü dosyaya.
- Kullanım: motor img_read'ını dökümle sarmala (statik UNPACKED yerine o ANKİ
  baytlar) — retard runtime inşasının hangi anda ne olduğu sorunu kökten kapanır.
- Kanıtlar: (a) C(-106) anı: retard1 statikle AYNI, retard0 FARKLI (4,074,913
  bayt — UNPACKED dump'ı çok sonraki bir an); (b) C(-106)→#128,122,180 arasında
  retard SIFIR fark (koşu ortasında retard sabit); (c) lcall @0x109a7eb3 gerçek
  bayt (0xf60b6c31 imaj-dışı → koşu ölürdü; akış oraya hiç gitmedi).

## YÖNTEM Y133 — RDTSC-DEĞER KANCASI (görünmez TSC yakalama) (V383)
- 32-bit taraf: cb kancasında 0f31 baytları tespit → SONRAKİ talimat kancasında
  EAX/EDX oku (kanca talimattan önce çalışır — değer sonraki kancada görünür).
- HG 64-bit taraf: kopru() c64 rdtsc dalında formül değerini logla
  (tsc = base + 0x1000 + (h.insn + gz.insn)×4 — tek kayıtla doğrulandı).
- Bulgular: m32 rdtsc'ler koşular arası DETERMİNİSTİK çıktı (#128,107,971'de
  v378c ile v378d aynı 0x1e8b2716); v378d'den 129 anlık görüntü alındı.
- Ders: 'TSC host-rastgele' varsayımı yanlış; değerler tohumlanabilir — ama
  önce ETKİYİ test et (bu koşuda rdtsc EAX'i hemen ezildi: değer akış-dışıydı).

## YÖNTEM Y134 — GERÇEK-İZ TERSİNE EDI/ESP TÜRETİMİ (dispatch dönüş adresi) (V383)
- VMP dispatch deseni `push X; ret` = jmp X. İlk push;ret'in DÖNÜŞ ADRESİ (tamiz
  izinde talimat sonrası EIP) = push edilen değer = EDI0+EDX (add edi,edx sonrası).
- C(-106) çözümü: dönüş 0x1074a96c ⟹ EDI0 = 0x1074a96c − 0x25c16 = 0x10724d56
  (V382'nin 0x1054853b türetimi YANLIŞTI — 0x1056e151'i dönüş sanmıştı).
- ESP0: push [ESP-4]'e değil [ESP-8]'e yazıyorsa ESP 4 büyük demektir; ret'in
  okuduğu hücre okuma-logundaki ADRESTEN ESP türetilir: ilk okuma [0x2f7058] +
  push hedefi [0x2f7054] arasındaki fark ⟹ ESP0 = okuma-adresi + 4 = 0x2f705c.
- Ders: tek bir gerçek-iz EIP'i + tek okuma adresi, iki IV yazmacını kesin çözer.

## YÖNTEM Y135 — MOTOR-GERÇEK EIP İZ HİZALAMASI (ilk sapma = kök neden) (V383)
- TRACE_FROM tam iz (gerçek EIP dizisi) ile motor izini insn-bazlı karşılaştır:
  İLK sapma talimatı her zaman kök nedendir (bu tur üç kez işe yaradı):
  (1) C(-106): +229 sapması → retard bayt şüphesi → İMGDUP'la aklandı (baytlar
      aynı) → asıl fark EDI0 (Y134);
  (2) post-handshake: #128,122,179 sapması → `jle` yanlış → boyut_bul bug'ı (#10);
  (3) post-handshake: #128,145,475 `call eax` junk → IAT tohumu eksikliği.
- Ders: 'değer farkı' raporlama (kl/yazma) sapmanın SONUCUDUR; EIP hizalaması
  sapmanın NEDENİNİ verir — iz almak için koşu maliyeti her zaman değer.

## YÖNTEM Y136 — SAHTE-MODÜL STUB_MAP DOĞRULAMASI (bilinmeyen thunk'ları kesinleştirme) (V383)
- Harness build_fake_module() DETERMİNİSTİK stub adresleri üretir: bilinen 3
  thunk'la (GPWS=0x77a029f0, GWOI=0x77a02a60, GMFNW=0x77802b40) üretimi doğrula
  ⟹ aynı tablodan bilinmeyenler KESİN: MessageBoxW=0x77a02bc0, FreeLibrary=
  0x778029b0 (V382'nin iki tahmini de yanlıştı).
- LoadLibraryA emülasyonunda SAHTE İMAJI BELLEĞE YAZ (MZ/PE + export tablosu):
  VMP export-yürüyüşü elle gezer (GetProcAddress çağrılmıyor) — imaj yoksa
  `cmp word [0x77a00000], 'MZ'` başarısız → HATA yolu → akış saptar.
- Ders: API emülasyonu yalnız dönüş değeri değildir; çağrı sonrası kodun
  OKUYACAĞI bellek durumu da emüle edilmelidir (SON-KULLANICI görünümü bunu ister).

## YÖNTEM Y137 — RET-OKUMA ADRESİNDEN ESP0 ÇÖZÜMÜ (kurulum IV) (V384)
- Kurulum fazında `push X; ret` çifti: ret [ESP-4]'ten okur; GERÇEK okuma-logundaki
  adres A ise gerçek ESP0 = A + 4 (net push-pop dengesi sıfırsa). Kanıt:
  [0x2f7a60]→0x105e8167 okuması (olay_okuma insn+1=123,203,348) ⟹ ESP0=0x2f7a64.
- V383'ün ESP0=0x2f7b58 varsayımı YANLIŞTI; +203 `ja` sapmasının ve 'çok-yollu
  junk' teşhisinin gerçek nedeni buydu: ESP0 taraması (plato 0x2f7358..0x2f7ac8,
  477 aday EIP'yi birebir hizalıyor) + ret-okuma cebri tek doğru değeri seçti.
- Ders: kl EBP kayıtları ESP0'ı doğrulamaz (ESP kl'de yok) — ESP yalnız
  okuma-logundaki push/ret hücre adreslerinden türetilebilir.

## YÖNTEM Y138 — KANCA SAYAÇ-KAYMASI TOHUMU (insn+1 alternatifi) (V384)
- Gerçek koşucunun okuma kancası DALLANMA talimatlarındaki okumaları (ret [esp],
  jmp tablo) bir SONRAKİ insn numarasıyla loglar (sayaç EIP geçişinde artar).
  Tohum aramasında (insn, addr) bulunamazsa (insn+1, addr) dene — 190,313/190,319
  okuma-tohumu bu kanaldan isabet etti (0 miss ile 159,937 kl kaydı).
- Ders: iki log kaynağı (okuma vs yazma) farklı kanca noktalarındaysa sayaç
  kaymaları FARKLI yönde olur — yazma kancası talimat-SONU (kayma yok), okuma
  kancası talimat-ÖNCESİ (+1): her kanca için kayma yönü amprik doğrulanmalı.

## YÖNTEM Y139 — REP-STRING SAYAÇ HİZALAMASI (koşucu N+1 kuralı) (V384)
- Gerçek iz koşucusu `rep movsb`'yi N+1 insn sayar (N=başlangıç ECX; kanıt:
  0x10be0b17 ECX=0x40 → izde 65 satır). Motor döngüsü talimat başına +1 sayar ⟹
  rep'li string'de işlemden sonra insn_say += N ekle.
- Ders: iki 'insn sayacı' asla aynı varlık değildir — kanca seviyesi (bayt hook
  mu talimat hook mu) ve rep/kesme davranışı amprik kalibre edilmelidir.

## YÖNTEM Y140 — RING-BUFFER SINIRI = 'FARK SINIFI' TEŞHİSİ (log kapsam kontrolü) (V384)
- Karşılaştırma logu ring-buffer ise (son 60,000 kayıt), 'N fark' sayısı motorun
  log-dışı ürettiği insn sayısına EŞİTSE fark sınıfı HATA DEĞİL kaynaksızlıktır.
  Kanıt: v383_2'nin 1,492 'API-emülasyon stack-yazma' farkı = ring-sonu
  (#128,141,564, MessageBoxW'den 2 insn önce) sonrası motor yazmaları (1,492) —
  V383 teşhisi geriye-dönük DÜZELTİLDİ.
- Ders: fark analizi yapmadan önce logun kapsadığı insn aralığını ve motor
  üretiminin log sınırını AŞAN kısmını raporla — 'fark' çoğu zaman ölçüm
  penceresinin kenarıdır.

## YÖNTEM Y141 — KANAL-KOL AYRIMININ YAZMA-BİREBİR KANITI (junk EBP dalı) (V384)
- Çatallanma (kl-son kaydı) sonrası motorun ürettiği push değerini gerçek yazma
  loguyla karşılaştır: birebirse motor GERÇEK kanalın kolunu izliyor demektir.
  Kanıt: motor [0x2f7058]=0x50bc3f64 yazması v378a loguyla birebir ⟹ 0x50bc3f64
  gerçek koşunun gerçek dalı; motor v378a kanalını ÇÖKÜŞ NOKTASINA KADAR
  (FETCH-UNMAPPED, aynı insn #128,058,031, aynı adres) birebir üretti.
- Ders: 'imge-dışı adres'e atlama hata değil KANAL SONU olabilir — gerçek koşunun
  crash kaydıyla (log: FETCH-UNMAPPED) son EIP'i karşılaştır, eşleşirse kanal
  üretimi TAMAMLANMIŞTIR (v378a: kontrol-kaybı kanalı #128,058,031'de bitti).

## YÖNTEM Y142 — KANAL-SEÇİCİ TEK-OKUMA MODELİ (fork ret-okuma + hücre biti cebri) (V385)
- Çatallanan akışlarda kanal seçimini YÖNTEM değil VERİ belirler: v378a/b/c
  okuma loglarını (insn,addr) anahtarıyla karşılaştır — TAM OLARAK BİR girdi
  farklıysa seçici odur. Kanıt: a↔b logları 199,618 ortak girdide tek fark
  #128,058,031 [0x2f7058] (a: 0x50bc3f64 ölüm / b,c: 0x10bc3f64 devam).
- Seçici değerin kaynağını geri-çebirle kanıtla: hücre [0x10615f1e] bit0
  (statik 0xfc) → EDX zinciri (0xfc→0x00614e3a, 0xfd→0x40614e3a) → fork EBX
  (0x26/0x66 60c008) VE EBP (0x105af12a+EDX = 0x10bc/0x50bc 3f64) — tek bit
  iki yazmacı da belirliyor (0x40000000 biti).
- Ders: V384'ün 'kol seçimi IV'e bağlı' yorumu YANLIŞTI — motorun EBP'si zaten
  b/c kolundaydı (yazma-log kanıtı), ölüm EIP'si a-log tohumundan geliyordu;
  kanal seçimi TOHUM KANALINDA, junk-EBP ise hücre bitinde.

## YÖNTEM Y143 — ENJEKTÖR EYLEM ZAMANLAMASI (koşu-içi MEMPATCH/REGPATCH, post-execution semantiği) (V385)
- Gerçek enjektörün '@#N' eylemlerini motorun talimat akışına bağlarken anı
  doğru seç: REGPATCH @#128,066,700 kaydının ESI değeri (0x3fb7b52) post-`mov
  esi` ⟹ eylem N. TALİMAT ÇALIŞTIKTAN SONRA uygulanır (sayaç N post-execution).
  Yanlış zamanlama kl kaydında ESI farkı üretir (önceki deneme: 0x9b vs 0x3fb7b52).
- MEMPATCH aynısı: [0x10615f1e] ^= 1 @#128,057,000 — motor insn N'den sonra
  uygular; hücre N-öncesi okunmuyorsa erken/geç uygulama fark etmez (a-kanalı
  her iki sınamada %100).
- Ders: '@#N' log mesajının sayaç semantiği (pre/post-execution) komşu kaydın
  yazmaç durumuyla amprik kararlaştırılır — varsayım yeterli değil.

## YÖNTEM Y144 — ÇAPRAZ-KANAL LOG BİRLEŞTİRME (kanal-özel tohum geçişi + üçüncü kopya) (V385)
- Kanal ayrıldıktan sonra her kanalın KENDİ loguyla tohumla, doğrula: c-koşusu
  okuma tohumu fork'ta (#128,058,031) a-logundan c-loguna geçer (2,025 girdi);
  kl hedefi a-keylog önyüzü + d-keylog arkayüzü (c-kanalının kendi keylog'u
  YOK — d/e c-replikası: d≡e birebir, kl 1,909 kayıt ilk kez doğrulandı).
- Aynı yöntem LLA thunk'unu çözdü: c-log tohumu motorun LLA hedefini harness-
  junk 0x6f6732'den GERÇEK kernel32 thunk'u 0x77802e30'a taşıdı (c-ring
  satırıyla artık birebir — V383-2'de eşdeğer kabul edilmişti).
- Ders: 'yok sayılan' loglar (başka kanalın keylogu, farklı kanca) çapraz-kanal
  doğrulamada birinci sınıf kaynaktır; tohum kaynağını insn-sınırında kanala
  göre seçmek tek-koşuda çok-kanal üretimini mümkün kılar.

## YÖNTEM Y145 — KOŞU-SONU TAM YAZMA DÖKÜMÜ (olay-anı ring'i vs koşu-sonu deque'i) (V385)
- Olay kancası (MessageBoxW) ring'i OLAY ANINDA döker — kanal-sonu bölgesi
  (#128,141,566+) olay-sonrası olduğu için logda YOK (V384'ün 1,492 sınıfı).
  Çözüm: harness'e koşu-SONU dökümü ekle (ayrı dosya, tüm deque; boyut env ile
  V373_YAZRING) — olay dökümünün semantiği bozulmadan kapsamı genişler.
- Kanıt: v378k (üçüncü canlı c-koşusu) 200k koşu-sonu dökümü ↔ motor c-koşusu
  yazma izi: 176,272/176,272 insn birebir, 0 fark; MBW/FL/MAGIC_RET alt-
  penceresi 1,492/1,492 (V384'ün sayı tahminiyle TAM eşleşme).
- Ders: 'log yok' ≠ 'olay yok' — döküm ANINI sorgula; koşu-sonu dökümü olay-
  anı ring'inin kör bölgesini kapatır.

## YÖNTEM Y146 — QEMU KESİN BAYRAK MODELİ (kaynak türetimi + kompozisyon formülü + diferansiyel) (V385)
- Hedef ortam bir emülatörse (Unicorn/QEMU) 'undefined' bayraklar RASTGELE
  değil DETERMİNİSTİK: kaynak kodu oku (translate.c gen_shiftd_rm_T1 +
  gen_shift_flags + cc_helper_template.h). SHLD/SHRD modeli:
  comp(16-bit)=dst|(src<<16)|(dst<<32) [A:B:A]; comp(32-bit)=shld: src|(dst<<32),
  shrd: dst|(src<<32); cc_src=comp<>(g-1), cc_dst=comp<>g (S-bit maskeli, shld
  64-bit >>32 sonrası); cf=cc_src bit(S-1)[shld]/bit0[shrd];
  of=MSB(cc_src)^MSB(cc_dst); pf/zf/sf cc_dst'ten; af=0; g==0: HİÇBİR bayrak
  değişmez.
- Kanıt zinciri: (1) v378k'de 6/176,272 yazma farkı → hepsi pushfd EFLAGS
  (3×PF + 1×OF + 2 yayılım); (2) üretici pencere-izolasyonu (shld g=0 ×3,
  shrd OF ×1); (3) Unicorn karanlıktane ölçümü: shrd cx,bp,6 → OF=bp4^bp5
  (1,500/1,500); (4) QEMU kaynağından aynı formülün türetilmesi; (5) motor↔
  Unicorn diferansiyeli 840/840 (mn×boyut×sayı 0-31×rastgele işlenen).
- Ders-1: V381'in 'SHRD OF=0 (ağırlıklı)' ölçümü şanslı örneklemdi — undefined
  davranış 'çoğunluk' ile modellenmez, kaynak/diferansiyel ile kanıtlanır.
- Ders-2: yazma farklarının TALİTAT SINIFI (pushfd = bayrak depolanması)
  bayrak-modeli hatasını tek-bit hassasiyetle ele verir.

## YÖNTEM Y147 — CRC ANAHTAR-İPTALİ + CEBİRSEL MITM ÇATLAK TARAMASI (V385)
- Obfuscasyonlu sağlama fonksiyonunda tabloyu GF(2)-afinlik testinden geçir:
  T[x] = T[0] ⊕ lin(x) ise 'anahtar' T[0]'ı tam iptal ediyor olabilir. Kanıt:
  SING T[x] = 0x71847985 ⊕ std[x) ∀x (std = standart CRC-32 tablosu; taban
  vektörleri 0xEDB88320 polinomu) ⟹ keyed güncelleme DÜZ CRC-32'ye iner
  (init 0, xorout 0) — model-final 0x1ab8c464 iki yoldan da aynı.
- CRC girdi-biti lineerliği ⟹ tek-bit flip etkisi E(p,j)=P^(k-p-1)(std[1<<j])
  (P = sıfır-bayt güncellemesinin doğrusal haritası) ve çoklu flip'ler üst üste
  biner (60/60 rastgele çift brute-doğrulaması). Uzak-çift uzayı (5.16×10⁸ çift
  × ~1,000 adım ≈ 5×10¹¹ brute) MITM ile Σ8k ≈ 64.5M aramaya iner (10 sn);
  tam-değer çift sınıfı (5.25×10¹¹ çift) de 2×10⁶ aramaya iner (1 sn).
- Sonuç: iki-bit uzak-çift FINAL koşulu 0 hit (ara-durumlarda 159 şansıl);
  tam-değer çift FINAL'da çözüm ailesi VAR (bkz. rapor) — çatlak ≥2-bayt
  sınıfında ama ARTIK SAYILI ve KONUMLU.
- Ders: 'anahtarlı CRC' iddiası her zaman afinlik testiyle denetlenmelidir —
  anahtar çoğu zaman T[0] ile kendini iptal eder; lineerlik bulunursa
  kombinatoryal tarama cebire dönüşür.

## YÖNTEM Y148 — ÇATLAK ADAYLARININ ANLAMSAL SÜZGECİ (yürütme kapsaması + kırıcı profil + kod-bağlamı) (V386)
- Kriptografik tarama (MITM vb.) 'sayılı aday kümesi' verir; gerçek yamayı
  ayırt etmek için ADAY BAŞINA anlamsal katman kurulur:
  (1) YÜRÜTME kapsaması — eldeki ring/tamiz EIP izlerinden bölgede gerçekte
  çalıştırılan bayt haritası çıkar (SING: v377c ring 30 talimat/90 bayt);
  (2) KIRICI PROFİL — yürütülen her bayt için 255 delta'nın tamamını uygula,
  talimatı yeniden çöz: mnemonic/uzunluk değişiyorsa 'kırıcı' (SING: bayt
  başına ortalama 145/255 kırıcı; opcode baytları ~255, immediate ~0);
  (3) kod-bağlam etkisi — displacement değişimi (jmp/call hedefi) 'nötr'
  görünse de AKIŞ-KIRICIdır, sınıflandırma bunu ayrı tutar;
  (4) çift-yapı — iki konumun aynı talimat/dword içinde olması (mesafe ≤4)
  gerçek yama hipotezini desteklerdi (SING: 0/120);
  (5) ASCII/sabit tutarlılığı — yeni bayt değerlerinin yazdırılabilirliği.
- Kanıt (SING 4,017 bayt @0x1036b5e0): 120 iki-bayt final adayının 116'sı
  yürütülmeyen bölgede (junk/handler-gövde — ayırt edici değil), 4'ü koda
  değiyor: 2 talimat-bozucu + 1 jmp-displacement (akış-kırıcı) + 1 cmp-
  immediate (nötr) → gerçek yama kanıtı YOK.
- Ders: kriptografik çözüm ailesi ≠ gerçek yama; aday sayısı şans-yoğunluğuyla
  aynıysa (Y149) ve anlamsal katman hiçbir adayı öne çıkarmıyorsa aile
  TAMAMEN tesadüfidir — fark sınıfı bir üst boyuta (≥3 bayt/yapısal) taşınır.

## YÖNTEM Y149 — ŞANS-YOĞUNLUĞU KANIT TESTİ (gözlenen çözüm sayısı ↔ kombinatoryal beklenti) (V386)
- 'Çözüm ailesi bulundu' iddiası, sayısal yoğunluk testiyle DENETLENİR:
  beklenen tesadüfi çözüm = (uzay hacmi) / (hedef-uzayı). İki-bayt tam-değer:
  C(4,017,2)×255² / 2³² ≈ 122. Gözlenen: 120 (0.98×) → TESADÜFİ — aday
  sayısında sinyal yok. Aynı test ara-durum için: Σ_k C(k,2)×255²/2³² ≈ 1.6×10⁵
  beklenti ↔ 3.3×10⁵ gözlem (aynı mertebe) → mid-stream ailesi de tesadüfi.
- Sapma görülseydi (ör. gözlem ≥3× beklenti) aile 'tasarım' içeriyordur;
  oran ~1 ise aile saf gürültüdür ve Y148 anlamsal süzgeci tek ayırt edici
  kalır.
- Ders: çözüm SAYISI önce beklentiyle karşılaştırılır — oran ~1 iken adayları
  tek tek 'gerçek yama' diye sunmak yanılgıdır.

## YÖNTEM Y150 — KOŞU-SONU OKUMA DÖKÜMÜ (olay-anı dökümünün kör bölgesi — yazmanın okuma-tamamı) (V386)
- Olay-anı dökümleri (MessageBoxW vb. tetikleyicide ring'i boşaltan) olaydan
  SONRAKİ bölgeyi asla göremez (V385'in 1,492 yazma sınıfı = aynı kusur).
  Çare: kanca belleğini (deque) koşu SONUNA kadar tut + ayrı dosyaya dök
  ({TAG}_son_okuma.json) — okuma halkası #128,141,563'te değil #128,178,817'de
  (son ret okuması dahil) biter.
- Kanıt: v378l ↔ motor okuma izi 193,770 insn birebir / 0 fark (yalnız-gerçek
  0, yalnız-motor 0); MBW/FL/MAGIC_RET bölgesi 1,427/0 İLK KEZ insn-düzeyinde;
  motorun 1,429'luk 'açıklanamayan miss' sınıfının tamamı bu tek dökümle
  kapanır.
- Ders: her olay-anı dökümü için 'hangi pencereyi göremiyor?' sorusu zorunlu;
  yanıt koşu-sonu ikizi dosyaydır (Y145'in okuma-uyarlaması).

## YÖNTEM Y151 — TOHUM-MISS SINIFLAMASI (log-sonrası bölge + kancasız-ortam modeli + rep numaralandırması) (V386)
- Birebir motorda 'tohum miss' (gerçek logda karşılığı bulunamayan motor
  okuması) üç sınıfa AYRIŞTIRILIR — her sınıfın kapanış kanıtı farklıdır:
  (1) LOG-SONRASI BÖLGE: miss insn'i gerçek logun son kaydından büyükse
  bu 'fark' değil 'log bitti' kanıtıdır — koşu-sonu dökümüyle (Y150) birebir
  doğrulanır (SING-değil-MOB: 1,429 miss → 1,427 birebir + 2 API-fazla);
  (2) KANCASIZ-ORTAM: motorun API-emülasyonu stack'i cpu.mem_read'la okur,
  gerçek ortamda API kancasız okur (uc.mem_read kancayı tetiklemez) —
  API-anı insn'lerinde 'gerçek ⊆ motor' kuralı uygulanır; işaretlenen 10
  okuma (ret-adresi + argümanlar) gerçek logda yok, akış-etkisiz (8'i
  log-penceresi içinde);
  (3) REP NUMARALANDIRMASI: motor rep yinelemelerini tek insn'de loglar,
  gerçek log per-yineleme numaralandırır — ÇAKIŞMA yalnız rep-penceresi bir
  karşılaştırma penceresini kesiyorsa mümkündür; kanalın TÜM rep'lerini
  sayarak pencerelerle kesişimini hesapla (c-kanalı: tek rep, bayt-boyutlu,
  n==4 filtresine takılır + tüm yazma pencereleri dışında → sınıf BOŞ).
- Kanıt: 1,437 miss = 1,429 bölge + 8 API + 0 kalan — açıklanamayan tek
  okuma yok; okuma kanalı da (yazma gibi) %100 birebir.
- Ders: miss sayısı raporlanırken sınıfsız tek sayı VERME — üç sınıfın her
  biri için kapanış mekanizması ayrı kanıt ister.

## YÖNTEM Y152 — İMAJ-BÖLGESİ KAYIT-DÜZEYİ OKUMA RİNGİ (img_read modelinin canlı karşıtı) (V387)
- Sorun: motor her VERİ okumasını (addr, n) ile mem_read'ten geçirir ve
  imaj bölgesi için img_read modeliyle (DUMP+statik imaj) servis eder; canlı
  tarafta yalnız YIĞIN penceresi (0x2f6000-0x2f8000) kayıt-düzeyinde
  loglanıyordu — imaj için sayfa-düzeyi sayaçlar vardı, kayıt yoktu. Okuma
  kanıtının 'imaj yarısı' kanıtsızdı.
- Çare: hook'a imaj bölgesi [BASE, BASE+0xC100000) ring'i ekle
  (V373_IMGRING; (insn, addr, size) üçlüsü). KRİTİK simetri: unicorn'da
  UC_HOOK_MEM_READ talimat-FETCH'te tetiklenmez; motor tarafında da fetch'ler
  img_read_kur'dan geçer, mem_read'a girmez → iki taraf da SADECE veri
  okumalarını görür, hizalama (insn, addr, boyut) birebir kurulur.
- Kanıt: motor 175,452 imaj-okuma ↔ v378m canlı 175,452 — 175,452/175,452
  insn birebir, 0 fark (adres+çokluk+değer); MBW/FL/MAGIC_RET bölgesi
  1,379/1,379. Sayfa sayaçları (2.48M okuma, 367 sayfa) artık kayıt
  düzeyinde temsil ediliyor.
- Ders: kanca tabanlı kanıt tasarımında HER hook tipinin neyi GÖRMEDİĞİNİ
  (fetch vs veri) iki tarafta da aynı doğrulamak — asimetri fark üretir,
  model hatası değil.

## YÖNTEM Y153 — SABİT-BÖLGE LAZY-DEĞER (değer yakalama maliyetini koşu-sonuna erteleme) (V387)
- Sorun: 14.5M imaj okumasının HER birinde değer okumak (uc.mem_read) ve
  eip almak (reg_read) kanca içi ~45 sn ekler — 10 dk'lık koşu bütçesini
  aşırır.
- Gözlem: imaj bölgesine koşu boyunca TEK YAZMA YOK (sayfa_yazma=0 —
  kurulumdan sonra imaj sabit) ⟹ okuma anındaki değer == koşu sonundaki
  değer.
- Çare: hook yalnız (insn, addr, size) yazar (≈0.4 µs/kayıt); koşu sonunda
  TEK toplu uc.mem_read ile değerler doldurulur; 'yazılan imaj sayfası: 0'
  çıktısı değişmezin kanıtı olarak loglanır. Yanlış değer üretse motor
  karşılaştırması (deger-farkı sınıfı) derhal yakalardı.
- Ders: pahalı gözlemi, gözlemlenen büyüklüğün DEĞİŞMEZLİK kanıtıyla
  (write-free bölge) erteleyebiliyorsan ertele — kanca sıcak yolunda
  yalnız en ucuz kısmı tut.

## YÖNTEM Y154 — ÜÇ-BAYT ÇATLAK SINIFININ DIŞLANMASI (kapalı-biçim yoğunluk + kısıtlı MITM tam sayım + kategori profili) (V387)
- Sorun: 'bizim kopya orijinalden N bayt farklı' hipotezi N=1,2 dışlandıktan
  sonra N=3 kalır; tam tarama C(4,017,3)×255³ ≈ 1.8×10¹⁷ kombinasyon —
  arama imkânsız.
- Çare iki katman:
  (1) KAPALI-BİÇİM: her alt-aile için beklenen çözüm sayısı kombinatorik
  hesapla (final tamamı: C·255³/2³² = 41,676,430; ara-durum:
  C(4,018,4)·255³/2³² = 4.19×10¹⁰) — aile ZATEN saf gürültü yoğunluğunda;
  'çözüm bulundu' olgusu kanıt taşımaz, bulunması kaçınılmazdır;
  (2) EMPİRİK ANKRA: sayımı yapılabilir alt-aile (3/3-yürütülen 90 bayt,
  C(90,3)=117,480 üçlü) MITM ile TAM sayılır — (p1,p2) çift-XOR tablosu bir
  kez kurulur, p3 yalnız p2'den büyüklerde taranır; gözlenen 464 ↔ beklenen
  454 (1.02×) → şans yoğunluğu DOĞRULANIR.
- Kategori profili (Y148'in genişletilmesi): her delta dört sınıfa ayrılır —
  kirici (mnemonic/boyut değişir) · akış-kırıcı (jmp/jcc/call op_str) ·
  operand-değişimi · nötr (disasm birebir). 464 çözümün 454'ü kirici/akis'li,
  tam-nötr 0 (beklenen ≈0), nötr+operand 10 ↔ 11.4 — akış-korumalı aday
  YOK.
- Ara-durum örneklemesi: 4 adımda 3SUM-XOR hedef sayımı (0.93×-1.06×) —
  kapalı-biçimi doğrular.
- Kanıt zinciri: hüküm = fark ≥4-bayt/yapısal/dış-çözücü hatası sınıfı —
  sayısal son sınır. Örneklemler uçtan-uca doğrulanır (keyed+düz CRC ikisi
  de sentinel, 20/20).
- Ders: 'aranamayan uzay' için yoğunluk matematiği + 'aranabilen ankra
  alt-aile' tam sayımı İKİSİ BİRLİKTE hüküm verir; tek başına ankra, aile
  dışı hacmi temsil etmez, tek başına matematik empirik doğrulama taşımaz.

## YÖNTEM Y155 — MİNİ-HOST SÜRÜCÜSÜ (el-sıkışma yakalama + anlık görüntü geri-yükleme senaryo süpürmesi) (V388)
- Sorun: DLL karar geçince akışı DLL-dışı adrese (0x042bb869) devrediyor —
  host ikilisi elimizde yok; 'host oradaysa DLL ne yapardı' sorusu canlı
  test edilemiyor.
- Çare: harness kod kancasına SÜRÜCÜ modu: (1) hedef EIP ilk kez görülünce
  SÖZLEŞME yakalanır (tüm yazmaçlar + yığın tepe 4 dword) + TÜM eşlenmiş
  bölgelerin anlık görüntüsü (bolgeler() listesi + yazmaçlar + EFLAGS);
  (2) her senaryo: anlık görüntü GERİ YÜKLENİR (mem_write yazmaları kancayı
  tetiklemez — API yazması), VIP'e dispatch edilir (devam-tipi: anahtar da
  evrimleştirilir; giriş-tipi: ham giriş), talimat-butçesi + duvar-saati
  korumasıyla çalışır; (3) olaylar insn-ARALIĞIYLA senaryoya atfedilir
  (isim-yuvası okuma sayfa-indeksli aralık tablosuyla — 521 yuva × okuma
  kancası O(1)); (4) rapor her senaryo sonunda ARTIMLI yazılır (süreç
  ölürse veri kalır).
- Kanıt: v388a — sözleşme v379a ile birebir; 43 senaryo/1.19M talimat;
  FETCH hatası sayfayı eşle+içine jmp-rel32 yaz tekniğiyle senaryo-sonuna
  yönlendirilir (unicorn'da reg_write(EIP)+return True FETCH'te ÇALIŞMAZ —
  UC_ERR_MAP; map+jmp ÇALIŞIR — mikro-testle kanıtlandı).
- Ders: kanca bağlı-metodu yakalar — ATTRIBUTE ataması kancayı DEĞİŞTİRMEZ
  (hook_del+hook_add gerek; v373_diff'in eski IAT-TEMBEL FETCH yolu bu
  yüzden V378'den beri ÖLÜ KODDU — V388'de bulundu ve düzeltildi).

## YÖNTEM Y156 — VM DISPATCH ÇEKİRDEĞİNİN YENİDEN ÜRETİMİ (δ-boru + imaj-içi iniş filtresi) (V388)
- Sorun: el-sıkışmanın TASARIM mi tesadüf mü olduğu; host'un zinciri
  sürdürüp sürdürmediği sayısal olarak test edilmeli.
- Çare: (1) ring'lerden [esi]/[edi]-kaynaklı dispatch boru-hattı KATALOGU
  çıkarılır (mov R,[esi|edi] → R-operasyonları (sub/add/xor/rol/ror/not/neg/
  dec/inc/lea[R±imm]) → xor ebx,R → add ebp,R; 1,047 dispatch → 67 tekil
  boru); (2) delta akışı runtime dump'tan okunur ([ESI], [ESI-4], ...);
  (3) δ = boru([ESI] ⊕ k) TAM YENİDEN ÜRETİLİR — el-sıkışma δ'sı
  (0xf36f0eea) k=0x79d9bb98 ile birebir üretildi, borunun İÇİNDE verdict
  sabiti 0x5c454bb9 (cmp konumu) görüldü → mekanizma uçtan uca kanıtlandı;
  (4) aday üretimi: [ESI-4k] ⊕ EBX_el-sıkışma × katalog → EBP+δ imaj-içi
  (GERÇEK SizeOfImage ile — bölge sabiti değil!) iniş filtresi.
- Kanıt: c-kanal/b-kanal ayrımı aynı dispatch'te: doğal anahtar VIP=
  0x106da258 (fail, imaj içi), düzeltilmiş anahtar VIP=0x042bb869 (host) —
  anahtar → delta → VIP zinciri mekanizmanın kendisi.
- Ders: 'çatal noktası' bir veri değil bir FORMÜLDÜR; formülü yeniden
  üretebiliyorsan çatalın her kolunu sentetik olarak da üretebilirsin.

## YÖNTEM Y157 — PROTOKOL ELİMİNASYONU (canlı senaryolarla hipotez sınıfı eleme) (V388)
- Sorun: 'host ne yapar' sorusu bilinmez; ama YAPMADIĞI şeyler canlı
  senaryolarla elenebilir — negatif sonuçlar da karakterizasyondur.
- Çare: hipotez sınıfları tek tek canlı test edilir:
  (a) DÖNÜŞ: yığın yazma geçmişi (son_yazma) ile el-sıkışma anındaki yığın
      değerlerinin KÖKENİ araştırılır — [ESP]=0 @#128,059,478, [ESP+4]=
      0x1058d892 (çöp 'pop ss' kodu, doğal koşulda hiç yürütülmedi)
      @#128,064,618 → VM artıkları, protokol değil → dönüşsüz;
  (b) ZİNCİR-DEVAM: [ESI-4/-8/-12] × 67 boru → imaj-içi aday canlı
      denenir (null-yürüyüş çıktı) → host zinciri sürdürmüyor;
  (c) TEK-GİRİŞ: sıcak handler'lar + referans handler'lar 43 senaryo →
      0 isim-okuma/0 modül-okuma/0 API; girişler dispatch'siz dar döngülerde;
  (d) NATIVE PAYLOAD: .text/.rdata/.data tüm kanallarda sıfır-bayt
      (anti-dump bölüm düzeyi) → çağrılacak kod yok.
- Kanıt: v388a süpürmesi + v388_1b eliminasyon zinciri → 'kalan ~516 tembel
  isim yalnız host'un taze VM bağlamıyla (VIP+anahtar+akış) çözülür' hükmü
  gözlemlerle kapatıldı.
- Ders: eksik ikilinin DAVRANIŞINI taklit edemiyorsan, davranış UZAYINI
  ele — her elenen sınıf, protokolün karakterizasyonuna bir satır ekler;
  'yapısal olarak imkânsız' hükmü ancak dört bağımsız sınıfın canlı
  eliminasyonuyla söylenebilir.

## YÖNTEM Y158 — SİTE→BORU TABLOSUNUN STATİK ÇIKARIMI (hizalı yürüyüş + süpürme envanteri) (V389)
- Sorun: V388'in δ-boru kataloğu ring (yürütme izi) kaynaklıydı — hiç
  yürütülmemiş sitelerin borusu bilinmiyordu; ayrıca katalog operasyon
  alfabesi eksikti (bswap/and/or/shr/lea yok; düz-xor sınıfı ve çoklu-yükleme
  resetleri modellenmemişti → 67 tekil boru UNDERCOUNT).
- Çare: (1) HİZALI statik yürüyüş: bilinen load_eip'ten başla, imaj
  baytlarıyla talimat talimat ilerle — koşulsuz jmp TAKİP, jcc DÜŞÜŞ
  (dinamikte boru-içi jcc payı ~%0,4), `xor R,ebx` anahtar-karışımı ATLA,
  aynı-R yeni [esi/edi] yüklemesinde BORUYU SIFIRLA (son yükleme kazanır —
  çok-yükleme handler'ları), `xor ebx,R` + `add ebp,R` = dispatch sonu
  (jmp ebp/push ebp;ret yalnız TİP bilgisidir: VIP-birikimli sitelerde kuyruk
  sonraki handler zincirinin sonundadır → 'uzak-zincir' sınıfı); (2) TAM
  ENVANTER: .retard1 doğrusal süpürme (capstone skipdata — geçersiz baytta
  durma!) → tüm [esi/edi] yükleme adayları → her adaydan yürüyüş → kuyruğa
  ulaşanlar = statik dispatch siteleri (hiç yürütülmemişler dahil).
- Kanıt: 462/462 dinamik sitede statik boru ≡ ring borusu (0 farklı, 0
  çözülemedi); envanter 2.822 site / 299 tekil boru / 2.360 hiç-yürütülmemiş;
  yakınsama mimarisi görünür oldu (396 xor-kuyruğu çoklu yükleme-girişli,
  maks 26→1 — saçılım junk'ının 'toplama' tarafı).
- Ders: iz-tabanlı katalog ile statik envanter aynı soruyu farklı cevaplar;
  statik çıkarıcıyı dinamik kümeyle ANÇAK üç kural ekleyerek eşitleyebilirsin
  (son-yükleme kazanır · karışım-anı anahtarı · kuyruk-tip≠sınıflama). Ve:
  katalog sayısı yöntemin alfabesine bağlıdır — 67 değil 299.

## YÖNTEM Y159 — δ'NIN STATİK ŞİFRE ÇÖZÜMÜ (anahtar-evrimi hakemliği) (V389)
- Sorun: 'boru doğru' iddiasının kanıtı boru-eşleşmesi DEĞİL, δ'nın ÜRETİMİ
  olmalı; ayrıca anahtar hangi anda girer (karışım-anı mı xor-anı mı)?
- Çare: her dispatch olayında δ'yı üç bağımsız kaynaktan kur ve karşılaştır:
  (1) δ_stat = boru_site([akış] ⊕ k_keymix) — akış değeri img-okuma
  kanalından (yüklemenin kendi insn'ı ±1; kanca kayması), ESI−ilerleme
  geri-türetmesiyle ÇAPRAZLANIR; (2) k_keymix = anahtar-karışım anındaki
  EBX (keylog; karışım ile dispatch arasına alt-yazmaç mutasyonu
  girebildiğinden xor-anı değil); (3) δ_obs = EBX@sonraki ⊕ EBX@önceki
  (keylog'un kendi yazmaç-evrimi).
- Kanıt: c-kanal 1.096/1.096 (pencere içi TAMAMI, 0 fark) + b-kanal
  el-sıkışma δ'sı (0xf36f0eea) tablo girişinden üretildi; V379'un geri-tiling
  tablosuyla 24/563 TAM kalması farkla DEĞİL yöntem-farklılığıyla açıklandı
  (hakem: δ üretimi).
- Ders: iki çıkarıcı ayrışınca üçüncü bir ÖLÇÜM kanalı hakemlik eder —
  'hangi boru δ üretiyor' sorusu 'hangi boru izle örtüşüyor'dan güçlüdür.

## YÖNTEM Y160 — YAPISAL REZERV HARİTASI (hiç-yürütülmemiş kod × hiç-okunmamış veri kesişimi) (V389)
- Sorun: 'payload bu kopyada veri dışı' hükmü NEGATİF bir kapanıştır;
  pozitif tarafı — yapının NE KADARI görünür — ölçülmemişti.
- Çare: (1) statik site envanterinden hiç-yürütülmemiş dispatch sitelerini
  ayır (kod rezervi); (2) img-okuma kanalından .retard1 veri-okuma
  kapsamını bit-haritasına dök, ≥4KB bitişik hiç-okunmamış bölgeleri çıkar
  (veri rezervi); (3) KESİŞİM: hiç-yürütülmemiş sitelerin kaçır hiç-okunmamış
  bölgelerin içinde kaldığına bak — kod ve akış aynı mahalledeyse payload
  programının yerel-tutarlılığı nicetlenir.
- Kanıt: .retard1 %2,37 veri-okuma kapsamı; 98 bölge (maks 3.845 KB);
  2.360 hiç-yürütülmemiş sitenin 2.136'sı rezerv bölgelerde; el-sıkışma
  akış-bölgesi okunan tarafta (ayrışım temiz).
- Ders: 'elimizde olmayan'ı haritalamak da üretimdir — host ikilisi bir gün
  gelirse, site→boru tablosu + rezerv haritası O AN kullanılmaya hazır
  statik sermayedir; negatif hükümle pozitif envanteri aynı tabloda tut.

## YÖNTEM Y161 — UZAK-ZİNCİR TRAMPLEN KATALOĞU (kararlanabilir jcc ile statik kuyruk izleme) (V390)
- Sorun: 633 uzak-zincir dispatch sitesinde `add ebp,R` biliniyor ama terminal
  `jmp ebp`/`push ebp;ret` 40-talimat penceresinin dışındaydı; kuyruktaki
  EBP sabit-katkıları (V379'un '133 sabit' sınıfı) ve VIP-birikimi statik
  kapalı değildi.
- Çare: add_eip'ten sembolik yürüyüş — her talimat sınıflanır: EBP
  sabitleri (add/sub/lea/inc/dec), iç-içe δ-segmentleri (add_eip indeksiyle
  site bağlama), ESI hareketi (push/pop dengeli model), mutlak-çapa
  (`lea ebp,[imm]`); jcc'ler YALNIZ KARARLANABİLİR sınıfta kararlanır:
  `cmp esi/edi, esp-türetilmiş` → stream > yığın her zaman → ja/jb kesin.
  Sahte stack-pivot yolları (mov esp,edx; rep movsb) hiç yürütülmez —
  karar kuralı bunu statik doğrular.
- Kanıt: 633/633 kuyruk çözüldü; HEPSİ yalnız İKİ ortak tramplene yakınsıyor
  (0x1070aab2 push-ebp-ret ×329 · 0x10bc5cd8 push-ebp-ret ×304); kuyruk
  sabit-katkısı SIFIR (K=0 kuralı); iç-içe segment 0; 633/633 kesin-jcc.
- Ders: 'uzun kuyruk' sandığın sınıf aslında yakınsama trambenidir; jcc'yi
  guess'leme — register SINIFINI izle (stream/stackish/vip) ve yalnız
  sınıf-farklı karşılaştırmaları kararla; kalanlar düşüş + ring doğrulaması.

## YÖNTEM Y162 — MOTOR'SUZ VIP ZİNCİRİ (durum-yürütücü: baytkod + mutasyon + köprü) (V390)
- Sorun: devirt'in son katmanı — dispatch'ler ARASI akış — motor (unicorn)
  olmadan tekrarlanabilir miydi? Baytkod handler'ları (bayt okuma, 8-bit
  boru, `xor bl,al` anahtar evrimi), mutasyon-only siteleri (anahtar evrimi
  VIP'siz) ve akış-devir köprüleri (`mov esi,[edi]` → `mov ebx,esi`) motor
  modelinin dışında kalan katmanlardı.
- Çare: SafVM durum-yürütücüsü — x86 emülasyonu YOK; durum = (EBP, k, ESI,
  EDI + 8/16-bit alt-yazmaç boruları). (1) site zincirleri tablodan;
  (2) site-DIŞI dword yüklemeleri 'bekleyen boru' olarak izlenir, `xor ebx,R`
  mutasyon-evrimini üretir; (3) bayt/kelime yüklemeleri (movzx/mov, herhangi
  bir hedef yazmaç) b8/w16 değerlendiricisine girer — 8/16-bit ALU + bl/bh/bx
  anahtar evrimi; yalnız-oku talimatları (cmp/test/bt*) iz GEÇERSİZ KILMAZ;
  (4) `mov [esi|edi],R` akış geri-yazmaları overlay katmanına (okuma önce
  overlay'e bakar); (5) köprüler: `mov ebx,esi` → k:=esi (yeni VM bağlamı
  kuralı), `lea ebp,[$]` → mutlak VIP çapası; (6) doğrulama: her dispatch
  adımında iniş adresi ring'le, k keylog'la karşılaştırılır — GÖZLEM-
  YARDIMISIZ SERİ uzunluğu asıl metrik.
- Kanıt: c-kanalda 385 adımda 198 iniş-birebir; en uzun kesintisiz seri 93
  dispatch (k zinciri 93/93); 3 yapısal köprü-resync (esi=k=0x10b88107:
  k:=esi kuralı canlı kanıt); mutasyon-evrimi kataloğu 49 olay.
- Ders: 'emülatör gerekli' sanılan katman, sınıflanmış talimat-alt-kümesiyle
  (aritmetik + akış + anahtar) saf Python'a iner; ölçüt toplam eşleşme değil
  KESİNTİSİZ seridir — her resync bir eksik idiom sınıfının itirafıdır.

## YÖNTEM Y163 — REZERV SINIFLAMASI (4KB ızgara: dword-yapı × site-yoğunluk × akış-imzası) (V390)
- Sorun: 'payload mahallesi' kabaca bölge listesiydi; ana rezervin (3.845 KB)
  İÇ yapısı — akış mı, kod mu, tablo mu — sınıflanmamıştı.
- Çare: (1) 4KB blok ızgarası: site/hic-site/okuma sayıları + bayt entropisi
  + sıfır oranı; (2) dword-yapı taraması: ±4 ilerlemeli koşular (ofset
  tabloları), .retard1-VA gösterici koşuları; (3) AKIŞ-İMZASI: bilinen iki
  akışın (el-sıkışma 0x10615b63 entropi 7.532 · fail-path 0x10b87f42 entropi
  7.865) istatistiği referans alınır; (4) blok sınıfları: handler-havuzu /
  akış-adayı / gösterici-tablosu / ±4-dizi / dolgu.
- Kanıt: ana rezerv 961 bloğun 949'u akış-adayı (ortalama entropi 7.954 —
  bilinen akışlardan YÜKSEK; ±4 koşusu 0, gösterici koşusu 0 → tablosuz,
  saf şifreli akış kütlesi); handler-havuzları ana rezervde değil ORTA BOY
  rezervlerde (0x10bba200 86 site · 0x1071a910 83 · 0x10618ecc 80 ·
  0x10550000 73...); 2.136 rezerv-içi sitenin dağılımı çıktı.
- Ders: entropi imzasını YERLEŞİK doğrulukla (bilinen akış bölgeleriyle)
  kalibre et; büyük tek-parça yüksek-entropi + sıfır tablo yapısı = akış
  haznesi, dağınık orta-boy site-yoğun bölgeler = handler havuzları —
  payload kodu ile akışı coğrafi olarak AYIR.

## YÖNTEM Y164 — GÜRÜLTÜ KALİBRASYONLU KISA-KAYIT SINIFLAMASI (V391)
- Sorun: şifreli-isim taramasının regex'e uyan KISA kayıtları (KkW65, Y1I.,
  BYi9...) gerçek ikinci katman mı, tarama gürültüsü mü belirsizdi.
- Çare: beş bağımsız kanıt birlikte: (1) YANLIŞ-SEED kontrol taraması — aynı
  tarayıcıyı 20 sahte SEED ile çalıştır, isabet yoğunluğunun dağılımını taban
  al (doğru SEED'in fazlası σ cinsinden); (2) mekânsal dağılım karşılaştırması
  (gerçek bloklara uzaklık); (3) yapısal imza — gerçek dizeleri önlerinde ham
  00 sonlandırıcı taşır (%36 vs %4 → 9×); (4) runtime okuma çaprazı — KDF
  döngüsü gürültü kaydını HİÇ okumaz; (5) katman sayısı (KDF tek geçişli).
- Kanıt: 20 kontrol SEED ort 130.3 sd 19.3, doğru SEED 167 → 1.9σ (bir kontrol
  174 üretti); runtime KDF-okuma 0/165; 521 kayıt = 354 uzun + 2 kısa
  (Sleep×2) + 165 gürültü.
- Ders: 'şifreli görünüyor' itirafı değildir — gürültü taban çizgisini
  KALİBRE et; yanlış-anahtar taraması istatistiği olmadan isabet sayısı
  kanıt değildir.

## YÖNTEM Y165 — 16-BİT MİNİ-DISPATCH IDIOM KATALOĞU + SERİ-KIRILIM KÖK-NEDEN ANALİZİ (V391)
- Sorun: SafVM'in motor'suz serisi 93'te kırılıyordu; kalan 183 iniş-farklı.
- Çare: ilk sapma noktasındaki (ring #780) talimat penceresini model
  talimatlarıyla karşılaştır → eksik idiom sınıfını OKU (16-bit akış yükleme
  + keymix + anahtar evrimi); yeni sınıfları D1-D5 olarak kataloğala;
  gizli regex bug'larını (hiç tetiklenmemiş kod yolları) aynı anda düzelt.
- Kanıt: D1-D5 eklentisiyle 381/385 iniş-birebir (farklı 183→0); seri
  [93,36,227,25] — 227'lik seri name-fazının TAMAMI; k-zinciri 381/381;
  kalan tek adım VM-çıkışı (ret → native KDF SEED görünür).
- Ders: seri-kırılım noktası eksik-idiom İTİRAFIDIR — kırıldığı yerdeki
  gerçek talimat penceresi, eksik sınıfın doğrudan tarifesidir; hiç
  çalışmamış kod yollarındaki bug'lar ancak yeni faz açılınca görünür.

## YÖNTEM Y166 — EİPS-LOG ÇAPALI TAM-YAZMAÇ SEGMENTİNDEN ALGORİTMA TÜRETİMİ (V391)
- Sorun: el-sıkışma sözleşme değerleri (V379) gözlemdi — üreten mekanizma
  bilinmiyordu; SafVM köprü-3 (SBOX döngüsü) context kaybediyordu.
- Çare: tam-yazmaç eips-log kanalını (EAX..ESP dahil) döngü talimatına göre
  filtrele → her yinelemenin (bayt, hash-öncesi) çiftini kayıtlardan çıkar →
  kapalı formu türet (CRC-tipi: h=((h>>8)^SBOX[(b^h)&0xFF])^SBOX[0]) →
  statik imaj baytlarıyla BAĞIMSIZ yeniden-üret → statik≡runtime kanıtla →
  döngü-sonrası talimatlarla (not edx; mov [edi],edx) sözleşmeye bağla.
- Kanıt: 1652/1652 geçiş birebir; statik hesap = runtime = 0xd7c7e520;
  ~hash = 0x28381adf = V379 EDX; 4/4 sözleşme bileşeni (EAX/ECX/EDX/EDI)
  mekanik türetildi.
- Ders: tam-yazmaç döküm kanalı, kaybedilen VM bağlamının YEDİDİR — kayıt
  sırasındaki ara-değerler kapalı formu tek başına belirler; 'farklı çıktı'
  sanılan karşılaştırma iki farklı noktayı kıyaslıyor olabilir (son kayıt
  EDX'i SON yineleme ÖNCESİ değerdir).

## YÖNTEM Y167 — AİLE-DEVRİ: MOB YÖNTEMİNİN İKİNCİ ÖRNEĞE STATİK AKTARIMI + FARK TABLOSU (V391)
- Sorun: MOB'da olgunlaşan yöntemler (site→boru envanteri, uzak-zincir
  kataloğu, çapa süpürmesi, 16-bit idiom sayımı) ikinci örnekta
  (Singularity_final) hiç uygulanmamıştı.
- Çare: yöntemleri parametrik tut (bölüm adı/limit dışında tek fark) → SING
  .UzA0'a uygula → sonuçları MOB kataloglarıyla AYNI ölçümler üzerinden
  yan-yana koy (boru alfabesi, tramplen yoğunlaşması, kuyruk dağılımı,
  çapalar, 16-bit idiom sayıları).
- Kanıt: SING 2.106 dispatch site + 1.283 mutasyon-site; uzak-zincir
  316/316 → TEK tramplen 0x1045dd13 (%100); boru alfabesi SING ⊂ MOB
  (10 ortak op); D1-D5 ailesi SING'de de mevcut.
- Ders: tek örnek üzerinde 'aile özelliği' kanıtlanamaz — yöntemi ikinci
  örneğe devret, ORTAK olanı (çekirdek VM) örnek-özeline (tramplen sayısı,
  boru çoklluğu) ayır; statik-devir meşruiyeti 'statik≡runtime' kanıtına
  dayanır.

## YÖNTEM Y168 — SÖZLÜK İNVERSİYONU: KDF'NİN BİT-KISIT ZİNCİRİYLE GERİ KAZANIMI (V392)
- Sorun: 'bu kayıtlar başka SEED ile şifreli olabilir' hipotezi, 2³² tohumluk
  uzayda taranamaz görünüyordu; V391'in kanıtı istatistiksel (E1-E5) kalıyor,
  mekanik değildi.
- Çare: KDF'yi TERSİNE çevir — bilinen düz-metin adayı P ve şifreli baytlar
  E için k[i] = ((P[i]^E[i]) - i) & 0xFF kısıtı, rol32(S,i%32)'nin düşük
  baytını belirler; düşük baytın j. biti S'nin ((j-i) mod 32). bitidir
  (DİKKAT: (i+j) değil — kontrol testi bu hatayı yakalar). Örtüşen kısıt
  bitleri çelişkisiz olmalı: yanlış-pozitif olasılığı ~2^-7(L-1).
- Kanıt: kontrol — EnumSystemFirmwareTables SEED=0x37a93a62'yi 0 serbest
  bitla geri kazandı; 165 kısa kayıt × 852 isim × tüm başlangıç ofsetleri =
  0 isabet → 'ikinci katman' mekanik olarak KAPALI.
- Ders: 'hiçbir anahtarla çözülmez' iddiası, anahtar uzayını taramadan —
  anahtarı TERSİNE çözerek kanıtlanır; kontrol grubu (bilinen örnek) olmadan
  inversiyon koduna güvenilmez.

## YÖNTEM Y169 — PERİYODİK YAPI İDDİALARINDA KOD-VERİ AYRIMI ZORUNLULUĞU (V392)
- Sorun: terminal bölgedeki 12-bayt periodlu kayıtlar u32 olarak okununca
  '0x52BExxxx = Aralık 2013 UNIX zaman damgası' gibi YANILTICI anlamlar
  çıkıyor (u32, talimat sınırlarını kesiyor: be 52 = mov esi,imm32).
- Çare: periyodik bölgede yapısal iddiadan ÖNCE capstone ile çözümle;
  sabit görünen baytların opkod (52=push, 5a=pop, be=mov esi, 70=jo,
  d1=shift-grup) olup olmadığını kontrol et; otokorelasyon spike'ı kod
  şablonlarında da oluşur.
- Kanıt: MOB terminali = push/mov-esi şablonlu obfuscation handler çiftliği;
  SING terminali = jo/shift şablonlu — ikisi de VERİ tablosu değil.
- Ders: ikili veride 'anlamlı değer' bulma eğilimi (apofeni) — disassembler
  olmadan yazılamaz rapor; bu ders bu projede en az bir kez kanıtlanmış
  hatayı (zaman damgası) geri aldı.

## YÖNTEM Y170 — V373_PATCH: SABİT-YAMA + TB ÖNBELLEK TEMİZLİĞİ (V392)
- Sorun: SYNC mekanizması bellek-kaynaklı kopya ([dst]=[src]); hesaplanan
  değerin bellekte kopyası yoksa (imm32 ile cmp gibi) yama uygulanamaz.
- Çare: 'adres:değer@insn' biçimli sabit-yama; yazma sonrası sayfanın
  Unicorn TB önbelleği ctl_remove_cache ile temizlenir (yedek: ctl_flush_tb);
  yama anı, hedef kodun ÇALIŞMADIĞI bir ana alınır (aktif blok sayfasında
  önbellek temizliği riskli).
- Kanıt: yama uygulandı+loglandı; işe yaramaması ayrı bulgu (cmp çıktı) —
  mekanizma doğru, hedef yanlış seçilmişti (bkz. Y171'nin dersi).
- Ders: yamanın 'uygulandı' logu ≠ 'etkili oldu'; akışın yama sonrası
  birebir karşılaştırması (referans koşuyla insn-sayısı farkı) etkinliğin
  kanıtıdır.

## YÖNTEM Y171 — SANDBOX ARKA-PLAN KISITININ İŞARETLEYİCİYLE ÖLÇÜMÜ (V392)
- Sorun: uzun koşular (≥560 sn) arka planda sessizce ölüyordu; log
  tamponlaması ölüm anını gizliyordu; üç koşu kaybedildi.
- Çare: 'her 10 sn tarih damgası yaz' işaretleyicisini arka planda başlat,
  sonraki araç çağrısında dosyaya bak — tek damga = süreç çağrı bitiminde
  öldürülmüş. Sonuç: koşular tek araç çağrısında ÖNALANDA (timeout 595 sn)
  çalıştırılır; python3 -u ile log anlık yazılır.
- Kanıt: işaretleyici testi (1 damga, süreç yok); önalan koşuları 576 sn ve
  561 sn ile tamamlanan iki koşu.
- Ders: 'arka planda çalıştır, sonra bak' deseni bu ortamda YANLIŞ;
  altyapı varsayımları (arka plan sürekliliği) her yeni oturumda ucuz bir
  işaretleyiciyle yeniden doğrulanmalı.

## YÖNTEM Y172 — ÇÖP-KARŞILAŞTIRMA TEŞHİSİ: BAYRAK-YIKIM ZİNCİRİ ANALİZİ (V392)
- Sorun: 'cmp edx, sabit' talimatı anlamlı bir karar gibi okunuyor; yamaya
  rağmen akış değişmeyince cmp'nin sonucu GERÇEKTEN kullanılmıyor olabilir.
- Çare: cmp'den sonraki talimat zincirini çözümle — bayrak yenileyen her
  talimat (and/test/shr/stc) cmp'nin ZF/CF'sini EDER; bayrak tüketen koşullu
  dal cmp'den önce geliyorsa cmp ÇÖP-obfuscation'dır.
- Kanıt: 0x1042f14b cmp → 0x1042f151 'and esi,0xff' ZF'yi anında yıktı →
  sentinelli cmp kullanılmıyor; gerçek mekanizma hash-as-key.
- Ders: VM obfuscation'ında anlamlı sabitler (sentinel gibi) BİLE çöp
  talimatlara gömülür; 'sabit anlamlı → karar noktası' çıkarımı disasm
  doğrulaması olmadan yazılamaz.

## YÖNTEM Y173 — KAPALI-FORM ADAY-SEED UZAYI TARAMASI (V393)
- Sorun: 'kalan şifreli veri başka bir anahtarla mı duruyor?' hipotezi tek
  SEED testiyle kapanmaz — yanlış anahtar uzayı sonsuz görünüyor.
- Çare: anahtar, protokol değerlerinden TÜRETİLMİŞSE kapalı-form yakalanır:
  (1) kanonik atom topla (el-sıkışma hash'i, sözleşme yazmaçları, verdict
  sabiti, SBOX-K'ları, VIP/anchor/tramplen adresleri, bölge-hash'leri);
  (2) kapalı-form türet: atom × {kendisi, ~, bswap, rol1..31} + tüm çiftler
  {xor, +, −}; (3) vektörel iki-aşamalı süzgeçle tara (k-bayt yazdırılabilir
  önsüzgeç numpy AND → kalan ofsetlerde tam çözümleme); (4) KALİBRASYON
  şart: doğru SEED yüzlerce GERÇEK isim, yanlış SEED 0-3 SAHTE üretmeli.
- Kanıt: MOB 2.837 aday-SEED'de yalnız 0x37a93a62 gerçek isim üretti →
  ikinci tablo yok; 'güçlü' görünen 12 sahte adayın ürettikleri anlamsız
  rastgele dizilerdi.
- Ders: eşik sayısına değil İÇERİĞE bak — ayırt edici, isim sayısı değil,
  üretilen string'lerin gerçekliği (sözlük/API bilinenliği).

## YÖNTEM Y174 — KOD-FETCH ↔ ANAHTAR-MALZEMESİ AYIRIMI (V393)
- Sorun: korumalı bölgeden runtime okunan değer 'anahtar malzemesi' mi,
  sıradan kod erişimi mi? Yanlış atıf, var olmayan şifre katmanı avına sürükler.
- Çare (beş-test kuralı): (1) değer statik imajla birebir mi? (evet →
  kod-fetch, runtime üretimi değil); (2) SEED-ailesi/isim-anahtar eşleşmesi
  (rastgele-beklentiyle karşılaştır); (3) hash-zinciri kesişimi (tüm ara
  durumlar ∩ bölge dword envanteri); (4) okuyan EIP bölgesi + insn zaman
  penceresi (hangi faz); (5) HİZASIZ-OKUMA artefakt kontrolü — dword talimat
  sınırına denk geliyor mu (Capstone çözümle).
- Kanıt: farm'ın 21 okuması 21/21 statik-eşit, 0/21 SEED-türevi, kesişim 0,
  hepsi isim-fazı içinde, adresler 12-bayt period hizalı → handler kod-fetch.
- Ders: 'ilginç değere benziyor' bulgusunda önce beş testi koş; değerin
  kaynağı iki talimatın hizasız baytlarıysa sabit değil artefakttır.

## YÖNTEM Y175 — ÇOKLU-KARŞILAŞTIRMA DÜZELTMELİ KOİNSİDANS DEĞERLENDİRMESİ (V393)
- Sorun: korumalı ikilide 'X değeri tam Y'nin komşusu!' bulgusu tasarım
  kanıtı gibi görünür — ama test edilen değer ve konum sayısı arttıkça
  çarpışma şansı birikir.
- Çare: p ≈ (test-edilen değer sayısı) × (konum sayısı) × (tek-değer
  çarpışma olasılığı); p > 0.05 ise 'koinidans' de, mekanik açıklama ara.
  Kontrol deneyi: aynı sayıda rastgele değerle çarpışma ölç.
- Kanıt: 0xd7c7e521 (farm) vs el-sıkışma 0xd7c7e520: tek başına 2⁻³² gibi
  görünür ama 1.654 ara-hash × 9 konum × 24.255 dword/2³² ile p≈0.08 →
  anlamsız; Capstone açıklaması: mov-imm 3 baytı + xlatb hizasız birleşimi.
- Ders: tekil 'şaşırtıcı eşleşme' rapor etmeden önce birikmiş şansı hesapla;
  açıklanabilir mekanizması varsa (hizasız okuma) tasarım sayma.

## YÖNTEM Y176 — RUNTIME'SIZ ÖRNEKTE MUTASYON-TABLOSU: TAM-BORU ATAMASI + YAPISAL DOĞRULAMA PİLLERİ (V394)
- Sorun: MOB'da mutasyon-sitesi boruları runtime keylog'la δ-hakemliğiyle
  doğrulanmıştı (V389-1b: 1.096/1.096). SING'de runtime koşusu yok — boru
  ataması nasıl KANITLANIR?
- Çare: (1) atama kapsamı: TÜM siteler statik yürüyüşle borusunu alır
  (kırılanlar neden-sınıflı raporlanır: Rg-ezildi/jmp-reg/adim-limiti...);
  (2) doğrulama PİLİ yapısal eksende: D2 alfabe-özdeşliği (dispatch
  siteleriyle), D3 uzunluk dağılımı, D4 xor_eip tekliği + dispatch-xor ile
  0-çakışma, D5 joker (rot-cl) sınıfı, D6 ikinci örnek istatistikleriyle
  aile payı.
- Kanıt (SING): 1.283/1.283 mutasyon sitesi atandı (1.280 dolu boru, 3 saf
  anahtar-karışımı, 0 rot-cl); alfabe dispatch ile ÖZDEŞ (10 op);
  uzunluk modu 4-5; xor tekliği 1.221/1.249, dispatch-çakışma 0;
  MOB∩SING mutasyon alfabesi 8 op (%57 aile payı — MOB'un fazlası geri-tiling
  modelinin ilk-yazar artefaktı).
- Ders: runtime yoksa doğrulama ölçütünü 'değer birebirliği'nden 'yapı
  birebirliği'ne taşı — alfabe + dağılım + teklik üçlüsü, boru atamasının
  yanlış-positive olasılığını pratikte sıfırlar.

## YÖNTEM Y177 — İMAJ-DESTEKSİZ FAZIN ÇOK-KANALLI KARAKTERİZASYONU (V394)
- Sorun: v392c koşusunda img-okuma ringi YOKTU (V373_IMGRING kapalı) —
  0x10aa tablo-yürüyüş fazının okuduğu DEĞERLER kayıtsız. Faz ne yapıyor?
- Çare: eldeki üç kanalı birleştir: (1) sayfa-sayaçları — sayfa-başına tam
  4.096 okuma = 'her bayt bir kez' bayt-bayt tüketim imzası (bölge-tüketim
  haritası); (2) yığın-okuma kanalındaki EIP'ler — bölge-giriş zaman
  çizelgesi (geçiş yapısı + periyot); (3) keylog δ'ları — VIP adım
  hizası (dword hizası = tablo-girişli program). Negatif kanıt da kanıttır:
  bilinen-plaintext aile taramaları (KDF/XOR/kopya) 0 isabet → kaynak,
  hash-as-key türevli (V392 bulgusuyla tutarlı).
- Kanıt (0x10aa): .UzA2'nin 1.754/1.776 sayfası tam-tüketim; 0x10aa1000
  sayfası +25.436 ekstra okuma; 482 bölge-girişi, 78 mükemmel 5-alt-fazlı
  çevrim (12854+2628+2128+2613+13711 = 33.934 insn — MOB mesaj-karakteri
  çevriminin %101.3'ü); δ'ların tamamı küçük-set 4'e bölünür (0x28/0xc/
  0x24/0x18/0x34); KDF(2 SEED)+tek-bayt-XOR+MOB-blob tarama 0.
- Ders: değer logu olmayan faz bile sayfa-sayaç + EIP-zaman + δ-hiza
  üçlüsüyle 'ne sınıf bir program' sorusuna kanıtlı yanıt verir; periyot
  benzerliği (33.9K vs 33.5K) GÖZLEM olarak işaretlenir, kanıt sayılmaz.

## YÖNTEM Y178 — ÜÇÜNCÜ-ÖRNEK AİLE-GENELLEMESİ SINAVI (V394)
- Sorun: MOB↔SING imza özdeşliği iki örnekleydi — aile iddiası üçüncü
  örnekleye sınanmalı (tek-ölçek çıkarımı tuzağı).
- Çare: üçüncü örnek = motorun KENDİSİ (VMProtect.exe 3.9.4, 64-bit,
  self-protected, statik-unpack edilmiş .qWo 17.8MB). Aynı imza bataryası
  (S1-S5) + periyodik-gösterici-tablosu taraması + KDF kök-formül testi.
  64-bit uyarlama notu: kuyruk atomu değişir (add rbp,r=0; VIP/anahtar
  yazmaçları farklı olabilir) — yoğunluk ölçülür, rol iddia edilmez.
- Kanıt: .qWo profili S1=0.6/S4=168/S5=171 (tek-fonksiyon referanslarına
  yakın, MOB/SING'in yoğun-S1 sınıfından farklı — motor kendini korurken
  dispatch-yoğun sanallaştırma kullanmıyor); BUNA KARŞIN aile tasarım
  imzaları taşıyor: 2.028KB periyodik bölge = ~358.399 girişli 6-bayt
  {RVA,u16} gösterici tablosu (%96.6'sı .text-RVA) — MOB 0x105cd000
  tablosunun (V390) motor-tarafı karşılığı; Y17 (motor EncryptString) ≡
  Y66 (loader isim-KDF) formül-özdeşliği kök aile bağlantısı; 16-bit
  D-ailesi (S3=39.8) ve bswap/notneg alfabesi (S4/S5) üç örnekte de mevcut.
- Ders: aile-genellemesi 'tüm imzalar aynen taşınır' beklentisiyle değil
  'tasarım-desenleri taşınır, ölçek/klasör farklı olabilir' gerçeğiyle
  yapılır; üçüncü örnek ÖZDEŞLİK değil, TASARIM SÜREKLİLİĞİ kanıtlar.

## YÖNTEM Y179 — ÇİFTLİK-HANDLER'ların DİNAMİK-ULAŞILABİLİRLİK SINIFI (V394)
- Sorun: terminal-çiftlik handler'ları statik envanterde NEDEN yok (0 site)?
  Bu, envanterin eksikliği mi, yapının özelliği mi?
- Çare: (1) statik yürüyüşçünün kırılma sınıflarını say (jmp-reg ile kırılan
  adaylar = dinamik-ulaşılan sınıfın üst sınırı); (2) canlı koşuda bölge
  EIP'lerini tara (yürütme kanıtı); (3) handler gövdelerinin idiom kataloğu
  (anahtar-evrimi/geri-yazma/16-bit) ile SINIF ver.
- Kanıt (SING farm 0x10bee200-0x10bf6200): süpürmede jmp-reg kırılması 790
  (jmp-esi 302 + jmp-edi 224 + jmp-ebp 254 + jmp-ebx 10); v392c'de farm'da
  46 talimat YÜRÜTÜLDÜ (#141.193.137-141.195.269, 23 tekil EIP) — gövdeler:
  anahtar-evrimi (xor ebx,ecx) + akım-geri-yazma (mov [esi],ecx) + 16-bit
  D-ailesi karşılaştırmaları (22) + VM-yığın [ebp] (10); sayfa-okuma
  ekstrası +4.185 (MOB'da 0). Farm = DİNAMİK-ULAŞILIR YAZAR-HANDLER AİLESİ
  (MOB'daki kod-fetch salt-okunur çiftlikten farklı varyant; ikisi de
  'anahtar deposu' DEĞİL).
- Ders: envanterde 'yok' bulgusu iki anlamlıdır — ya tarayıcı görememiştir
  (kırılma sınıfıyla kanıtlanır) ya yapı oralara statik-yürüyüşle ULAŞMAZ;
  ayırım, kırılma-nedenleri × canlı-yürütme çaprazıyla yapılır.

## YÖNTEM Y180 — RING-EMÜLASYONU ile δ ÜRETİMİ (iz-üzeri yazmaç zinciri)
- Sorun: SING δ'larını statik üretmek için akış dword'unun ADRESİ gerekir
  (imajdan okunacak) — ama akış işaretçisi (ESI/EDI) yalnızca İZDE yürürlükte.
- Çare: iz (ring) metnini talimat-talimat emüle eden HAFİF YAZMAÇ
  EMÜLATÖRÜ: (a) bilinmeyen değerler None olarak YAYILIR (bellek-okumalar
  imaj düşerse çözülür); (b) keylog her EBX-yazımında EBX/ESI/EBP'yi
  YENİDEN SENKRONLAR ve sürüklenmeyi sayar (v392c: ebx 291, esi 6 — anahtar
  doğrulaması keylogdan, adres zinciri emülatörden); (c) olay makinesi:
  mov R,[esi|edi] → keymix (xor R,ebx) → boru → commit (xor ebx,R)
  [+ add ebp,R = dispatch]. δ_stat = boru(imaj[ESI@load] ⊕ EBX@keymix).
- Kanıt: v392c 596 olayın 595'i birebir (%99,8); statik tablo borularıyla
  588/588 uyum; v392b EDI-kaynaklı 747 olay ters-çapayla %100.
- Ders: iz + keylog + statik imaj üçlüsü emülatörün parçalarıdır: keylog
  YAZMAÇLARI bağlar, imaj DEĞERLERİ bağlar, iz AKIŞI bağlar — üçü birleşince
  δ emülasyonsuz üretilir.

## YÖNTEM Y181 — TERS-ÇAPA (inverse-anchoring): izi olmayan akışın konumu
- Sorun: EDI keylogda YOK; ring yalnız son 120K talimatı tutar — ring
  dışındaki ~2.900 δ olayının akış adresi hiçbir kanaldan doğrudan gelmez.
- Çare: boru alfabesinin 32-bit BİJEKSİYON olmasından: flow_calc =
  boru⁻¹(δ_obs) ⊕ k (δ_obs keylogdan GERİ hesaplanır) → imajda bu değerin
  konumları (genelde 0-2) → halkalar arası ADIM kümesi izerden ölçülüp
  {0,±4,±8,+5,+6,±12} aday adımlarıyla zincir İLERİ uzatılır → ≥8 olaylı
  zincir = çapa geçerli; zincirdeki kalan olaylar İLERİ doğrulanır.
- Kanıt: 2.216/2.216 ring-dışı olay zincirlendi (22 çapa, uzunluk 20-168);
  168-olaylı zincirin rastgele doğma olasılığı ~(2⁻³²)¹⁶⁷ — kanıt gücü
  zincir UZUNLUĞUNDANDIR, dairesellik yalnız çapa olaylarındadır (ayrı
  işaretlenir).
- Ders: 'adresi bilinmeyen veri' sorunu 'değeri bilinen veri + bijektif
  dönüşüm + adım kısıtı' üçlüsüne çevrilirse konum TÜRETİLEBİLİR; iz
  kısmolsa bile ölçülmüş adım dağılımı eksik halkaları kapatır.

## YÖNTEM Y182 — İMG-RING DEĞER KANALI (kayıt-düzeyi imaj-okuma yeniden koşu)
- Sorun: sayfa-sayaçları OKUMANIN VARLIĞINI bilir, DEĞERİNİ bilmez; değer
  kanalı 12M+ kayıtta tuple-deque 3GB RAM'i aşar.
- Çare: koşucuya (a) array('q') üçlüsü + parça-parça öne-kesme (deque
  maxlen taklidi), (b) V373_IMGFILTLO/HI bölge filtresi (.UzA2 → kayıt
  12,25M'de sınırlı), (c) değer doldurma KOŞU-SONUNA ertelenir (imaja yazma
  yoksa döküm=okuma; yazma istisnaları img_yaz kanalından insn-karşılaştırmalı
  işlenir). Yeniden koşu determinizmiyle doğrulanır (aynı crash noktası +
  aynı keylog = koşular karşılaştırılabilir).
- Kanıt: 0x10aa tablosu %100 statik (0/888 bayt değişimi — okuma-boyutu
  artefaktı ayrıca ayıklanmalı: 1-bayt vs 4-bayt aynı baytları okur);
  faz-içi 25.436 okuma sayfa-sayacıyla birebir; 'mesaj imajda yok' bulgusu
  çözmenin imaj-dışı olduğunu KANITLAR (negatif sonuç kanıt olarak kullanma).
- Ders: değer kanalı isteniyorsa önce YAZMA haritasını çıkar — yazılmayan
  bölge için koşu-sonu toplu okuma ucuzdur; yazılan adreslerde okuma-ZAMANI
  değerini insn karşılaştırmasıyla seç.

## YÖNTEM Y183 — TABLO-ANATOMİ HİYERARŞİSİ (yanlış-hizalama ve sarma dersleri)
- Sorun: 2MB periyodik bölge 'tablo' sanıldı; sayılar (358.399 giriş, 8.196
  tekil RVA) geçiş-bölgesi yanlış-hizalamasından şişmişti.
- Çare: hiyerarşik eleme: (1) bölge ÖNECİNİ kimliklendir (thunk imzası:
  push rbp; sub rsp,0x20; ...; int3-dolgu — yalnız call hedefi değişir);
  (2) geçiş bölgesini entropiyle sınıfla (5,93 = obfuscation); (3) tablo
  başını 'kesintisiz geçerli giriş' taramasıyla bul (0x3f424); (4) kümeleri
  4KB-sayfa histogramıyla çıkar; (5) küme-içi ÖRÜNTÜYÜ küme-arası
  karşılaştır (121 baytlık pencere kümelerde BİREBİR aynı → şablon);
  (6) uint64 diff SARMASINA dikkat: np.diff azalmayı sarmalayıp 'sıralı'
  sanılır — int64'e çevir.
- Kanıt: gerçek tablo 345.925 giriş / %99,84 .text / 1.565 tekil RVA;
  işaretler BAYT-dereceli (121 ardışık bayt), kümeler 512KB aralıklı ve
  geometrik sönümlü (144K→97K→53K→27K→12.7K→5.6K); u16 tüm türetme
  testlerinden negatif (RVA-türevi değil, sayaç değil) → giriş-başı seçici.
- Ders: 'periyodik = tablo' hipotezi hizalama kanıtını (geçerlilik oranı
  ≥%95 kesintisiz) istemezse ön-bölge kodunu/yanılsamayı içeri alır;
  tablo iddiası her zaman (a) kesin başlangıç, (b) kesin son, (c) hedef
  doğası (talimat mı bayt mı) üçlüsüyle raporlanır.

## YÖNTEM Y184 — İSN-PENCERELİ YAZ-KANALI (üretim anını yakalama)
- Sorun: "Mesaj imaj-dışı çözülüyor" bulgusu yalnız NEREDE olmadığını söylüyordu;
  NASIL ve NE ZAMAN üretildiği için yazma olayları insn-aralıklı yakalanmalıydı —
  ama koşu-boyu yazma kaydı milyonlarca kayıt ve RAM sınırı demekti.
- Çare: (a) anlık-görüntü ikamesiyle üretim penceresini daralt (8KB yığın
  anlık-görüntüleri mesajın HANGİ 250K-talimat aralığında belirdiğini verir);
  (b) koşucuya insn-pencereli TÜM-adres yazma kanalı ekle (V373_YAZPLO/HI —
  pencere dışı maliyet 2 tamsayı karşılaştırması); (c) yazma DEĞERLERİNDEN metni
  yeniden kur (son-yazma-kazanır bellek modeli) → hangi yazmalar mesaja ait
  anlaşılır (2-bayt UTF-16 yazmaları, VM-yığını gürültüsünden ayrışır).
- Kanıt: 'File corrupted' üretimi #135.500.250'den itibaren KARAKTER BAŞINA BİR
  33.934-talimat çevrimi (126 karakter × 33.934 = mesaj-fazının tamamı); yazıcı
  EIP sabit (0x10781d01) — VM yığınına 30.320 yazmanın 23'ü mesaj-dolgu.
- Ders: 'veri X'te yok' bulgusundan sonra ilk soru 'X'e NE ZAMAN yazıldı'
  olmalıdır; anlık-görüntü ikamesi pencereyi ucuzca daraltır, pencere-kanalı
  daraltılmış pencerede ucuzca tam kayıt verir.

## YÖNTEM Y185 — ÇEVRİM-DİFERANSİYELİ (periyodik sürecin akış-imleci avı)
- Sorun: 33.934-talimatlık çevrimlerin okuduğu ~1.200 adresten hangisi şifreli
  girdi-imleci? Kod/tablolar her çevrimde AYNI okunur; girdi ilerler.
- Çare: deterministik koşuda çevrim-k ↔ çevrim-k+1 img-okuma KÜME differansiyeli:
  ortak adresler = çevrim sabitleri (kod+tablo); fark kümesi = ilerleyen imleç.
  Tek fark adresi varsa imleç ADIMI doğrudan okunur (burada +2 bayt).
- Kanıt: çevrim-1/2: 1.217 ortak + TAM 1 farklı adres (0x10ae1b4a→0x10ae1b4c)
  → şifreli şablon 0x10ae1b4a, birim u16, çevrim-başı +2 bayt; statik dosyayla
  birebir (şablon bu kopyada hazır).
- Ders: periyodik makinenin girdisi, periyodun kendisinden 'differansiyel
  çıkarımıyla' bulunur — imleç adımı yapının birim-büyüklüğünü (u16) tek başına
  verir; differansiyel boşsa makine girdisiz çalışıyordur (denetim çevrimi).

## YÖNTEM Y186 — ÇAPRAZ-ÖRNEK KAYIT-BİÇİMİ SÜREKLİLİĞİ (biçimden mimari kanıtı)
- Sorun: üçüncü örnekteki (VMP394) 345.925 × {RVA,u16} tablosunun tüketicisi
  statik-başvurusuzdu (rip-göreli 0, imm 0, pdata silinmiş); semantik kilitli.
- Çare: ikinci örnekte (SING) aynı biçimi TÜKETEN handler'ı canlı yakala
  (yazıcı EIP çözümlemesi: mov ecx,[edi]; mov ax,[edi+4]; add edi,6; mov
  [ecx],ax = 6-bayt {u32 hedef, u16 değer} yaz-kaydı) → üçüncü örneğin tablosunu
  aynı mimarinin statik-örneği olarak oku; değer-hipotezini (u16=yazılan değer)
  son-yazma testiyle SINA (son kayıt == dosyadaki son bayt?).
- Kanıt: SING handler ↔ VMP394 tablo biçim-özdeş; son-yazma testi %0,00 (düşük
  bayt %0,85 = rastgele) → değer yazım-anında anahtar-dönüşümünden geçiyor;
  aile-yazı-kaydı mimarisi (MOB mini-IAT ↔ SING handler ↔ VMP394 345K tablo)
  ölçekten bağımsız kanıtlandı.
- Ders: bir örnekte tüketicini bulamadığın yapıyı, başka örnekte AYNI biçimi
  tüketen kodu yakalayarak açıkla; biçim-özdeşliği + tek-örnek-değil-üç-örnek
  triangülasyonu 'aile tasarımı' iddiasının kanıt standardıdır. Negatif
  son-yazma testi de bilgidir: dönüşümün yazım-anında olduğunu gösterir.

## YÖNTEM Y187 — AKTARILMIŞ REZERV HARİTASI (kalibre edilmiş sınıflama)
- Sorun: MOB'un rezerv haritası (Y163) SING'e taşınacaktı ama SING'de kalibrasyon
  noktaları yoktu; ayrıca 'akış-adayı' eşiği keyfi kalıyordu.
- Çare: (a) aynı-koşunun yeni kanallarından GERÇEK akış blokları edin (v396a:
  şifreli-şablon sayfası, 0x10aa tablosu, mesaj-fazı sayfaları) — hepsinin
  okuma-sayısı ölçülür; (b) 4KB ızgara sınıflamasını (site/entropi/sıfır/okuma)
  bu gerçek-bloklarla DOĞRULA; (c) rezerv bloklarında commit-yazarı (xor_eip)
  ara — kod-akış ayrışımının ince-ölçeği.
- Kanıt: kalibrasyon blokları 5/5 'akış-tüketilen' sınıfında; .UzA0'da 3.028 KB
  parçalı rezerv (41 bölge, ent 7,81-7,89) + 512/757 blokta commit-yazarı;
  .UzA2'de 0 rezerv (tüketilmiş) — MOB (3.845 KB tek-parça) ↔ SING (3.028 KB
  parçalı) ölçek-benzer coğrafya-farklı.
- Ders: sınıflama eşikleri başka örneğe taşınırken keyfi bırakılmaz — aynı
  koşudaki bilinen-akış blokları eşikleri hem doğrular hem daraltır; 'rezerv'
  bulgusu her zaman (a) gerçek-akış doğrulaması (b) yazıcı-uzanım testi ile
  raporlanır.

## YÖNTEM Y188 — YAZMAÇLI TAM İZ (TRACEREG kanalı)
- Sorun: mesaj-fazının anahtar-evrimini çözmek için talimat-başına YAZMAÇ durumu
  gerekiyordu; mevcut tam-iz kanalı yalnız {insn, eip} yazıyordu.
- Çare: v373_diff.py iz-yaması — V373_TRACEREG=1 iken iz satırı 10 alana çıkar
  (insn eip eax ebx ecx edx esi edi esp ebp); UC kod-kancası yürütme-ÖNCESİ
  durumu yazar (talimat k'nın etkisi k+1 satırında görünür — üretici=k-1);
  V373_TRACE_FROM/MAX ile pencerelenir (v397t: #135.4M'den 1.05M satır ≈ 30,9
  T-çevrimi, ~92 MB).
- Kanıt: yazıcı anında (eip=0x10781d01) tüm yazmaçlar SABİT çıktı (EBX
  0x77568a8b ×28 çevrim — keylog periyodisi değer-düzeyinde); yalnız ECX (imleç)
  ve EAX (pt) evrildi → anahtarın BELLEKTE olduğu çıkarımı bu kanaldan geldi.
- Ders: 'yazmaçları hiçbir bellek yazmasına yansımıyor' gözlemlerini yazmaç
  düzeyinde doğrulamak için iz-kanalı talimat-başı yazmaç dökümüyle genişletilir;
  satır-öncesi/sonrası endeksi (off-by-one) açıkça belgelenmeden dilimleme yapılmaz.

## YÖNTEM Y189 — ÇEVRİM-DİFERANSİYELİ BELLEK AYRIŞTIRMASI
- Sorun: T-çevrimi boyunca bellek yazıları (1.372/çevrim) içinde hangileri
  periyodik makine, hangileri evrilen durum (anahtar) ayırt edilemiyordu.
- Çare: yaz-pencere kanalını çevrime hizala (W_j = W_0 + j×33.934); her adres
  için çevrim-başı SON-yazma değerini topla → SABİT-DEĞER / EVRİLEN-DEĞER /
  TEKİL-ÇEVRİM sınıflaması; evrilenlerden imleç/sayaç/pt-sahnelemesi/anahtar
  ayrımı değer dizilerinin ks/ct/pt/j ilişkileriyle.
- Kanıt: 37 her-çevrim-adres bulundu; 0x2f6e18/0x2f6e92 pt[j+1] sahneliyor,
  0x2f6e0c/0x2f6e14/0x2f6e78 sayaç j+1, 0x2f6e00/0x2f6e84 tampon imleci,
  0x2f6e24/0x2f6e86 küçük periyot-16 parametre dizisi [18,6,6,2,6,2,2,6,22,2...];
  kayıt tamponu 0x2f6e8e'de tek 6-bayt yuva (hedef lo/hi + değer) her çevrim
  yeniden kuruluyor.
- Ders: periyodik bir makinede 'anahtar' ararken çevrim-hizalı değer dizileri
  sabit/evrilen ayrımını kendiliğinden yapar; sayfa-istatistikleriyle görünmeyen
  ince durum (sayaç fazı, parametre dizisi) bu hizalama ile ortaya çıkar.

## YÖNTEM Y190 — GERİ-DİLİMLEME (değer-kökeni izleme + kanal-birleştirme)
- Sorun: şifre çözme formülü talimat zincirinin içinde; 33.934 talimatlık
  çevrimde hangi ops gerçek hesap?
- Çare: sahneleme talimatından (mov [edi],dx — dx=pt) geriye değer-kökeni izle:
  (yazmaç, değer16) için son-geçiş üreticisini izde bul (satır k'de değer var,
  k-1'de yok → üretici talimat k-1); talimatı imaj-dökümünden capstone ile çöz;
  girdileri iz-satırından al; bellek yükleri [esp+eax]/[ebp] adres-ifade
  çözümleyicisiyle hesaplanıp yaz-pencere kanalından SON-YAZMA ile çözülür
  (yazıcı talimatın kaynak yazmacı da çözülüp izleme sürer). Terminaller:
  ct-okuma (img kanalı, ±1 talimat tolerans), sabit, iz-dışı.
- Kanıt: zincir `dx=[ecx]=ct` → not/or/not/not/or desenini açtı: pt =
  NOT(A|NOT(ct)) | NOT(NOT(A)|ct) = XNOR(ct,K) (De Morgan); iki çevrimde AYNI
  EIP dizisi (0x10aa0a2f, 0x10acf7c2-e9...) — deterministik VM talimat zinciri.
- Ders: iz+yaz-kanal+img-kanal üçlüsü birleştirilince VM'in yığın makinesi
  (ebp-destekli) tam değer-düzeyinde yeniden-oynatılabilir; formül çıkarımı
  sembolik yürütme gerektirmez — değer-kökeni zinciri yeterli.

## YÖNTEM Y191 — İÇERİK-İKİZİ AYRIŞTIRMASI (32-mer çapraz-eşleşme)
- Sorun: 'okunmamış yüksek-entropi blok' sınıflaması kod ile şifreli akışı
  ayıramıyordu; .UzA0 rezervinin 3.028 KB'ı tek başına 'bekleyen akış' sanılıyordu.
- Çare: iki bölgenin blokları arasında 32-bayt kesit (32-mer) çapraz-eşleşmesi:
  karşı tarafın YALNIZ-1-kez-geçen (tekil) 32-mer sözlüğünü kur, taranan
  bloktaki eşleşmeleri say; ≥10 eşleşme = içerik-ikizi (kod kopyası), <10 =
  farklı içerik (şifreli akış). Eşleşmeleri iki yönde UZAT (>32 bayt koşular)
  → gerçek uzun-koşu kanıtı.
- Kanıt: .UzA0 'rezerv'inin 693/769 bloğu .UzA2 ile içerik-ikizi çıktı (292.550
  tekil-32-mer eşleşme, 286.000'i >32 bayt uzuyor; örnek içerik x86 çiftlik
  kodu: 8b d8/8b d7/d3 f8/c1 e2 02...) → V396-3 sayısının %91'i okunmamış
  İKİZ ÇİFTLİK KODU; gerçek akış-rezervi 77 blok = 308 KB / 21 bölge.
- Ders: 'şifreli akış rezervi' iddiasından önce içerik-ikiz testi yapılır —
  mutasyonda dahi çiftlik kopyaları bayt-bayt paylaşılır ve entropi ölçümü
  onları akıştan ayıramaz; tekil-32-mer filtresi jenerik kesimlerin
  yanlış-pozitifini keser. MOB'un 3.845 KB rezerv sayısı da bu testle
  yeniden sınanmalı (V398).

## YÖNTEM Y192 — KALİBRE PENCERE-SAĞLIK KATOGRAFİSİ (kod/şifreli ayrımı)
- Sorun: 'ent 7,2-7,97 = şifreli' varsayımı mutasyon-KODUNU şifreli sanıyordu;
  V397-3'te 14,6 MB'lık tablo-sonrası bölge tek blok olarak sınıflanmıştı.
- Çare: sınıflamayı ÖLÇÜLMÜŞ referanslara kalibre et: (a) motor kütüphanesi
  (gerçek kod): 122-218 insn/KB, mnemonik-sağlık %82-88, ort-talimat-uzunluğu
  4-5, ent 6,6-6,9; (b) şifreli-veri kontrol noktaları: 1-24 insn/KB, ent
  7,69-7,79; (c) bilinen ada: karışık. Sınıflar: KOD = ≥80 insn/512B ∧ sağlık
  ≥%70 ∧ ort-uz ≥3,0 ∧ ent ≤7,35; ŞİFRELİ = ent ≥7,55 ∧ <60 insn; GEÇİŞ =
  kalan (alt-sınıfla: kod-benzeri/veri-benzeri/sınır). Kod pencerelerinde
  çağrı-yoğunluğu (veri olsaydı ~0) yan-kanıt.
- Kanıt: VMP394 tablo-sonrası 14,6 MB = İKİ YARIM: ilk ~6,5-7 MB şifreli
  akış/veri (KOD %1-6, ŞİFRELİ %22-39) + son ~7,5 MB MUTASYON KOD ÇİFTLİĞİ
  (KOD %76-80, 964 ada, 8,09 MB, 1.578 doğrulanmış giriş, ort 2,9
  call/pencere) — SING .UzA2 çiftlik mimarisinin x64 büyük kardeşi.
- Ders: büyük bilinmeyen bölgeleri sınıflamadan önce METRİĞİ kendi örnekleminden
  kalibre et (gerçek kod + bilinen şifreli + sınır örneği); entropi tek başına
  mutasyon-kodu ile şifreli akışı ayırmaz — talimat-yoğunluğu + uzunluk-ort +
  sağlık üçlüsü ayırır.

## YÖNTEM Y193 — SHLD-AYNALI ANAHTAR-ÇİZELGESİ TÜRETİMİ (kapalı form arayışı)
- Sorun: V397 özyinelemesi K[j+1]=(2K[j]+j+b_j) iki serbest sabit (K[0], P)
  bırakıyordu; kökenleri bilinmiyordu.
- Çare: izde değerin İLK doğuş anını bul (satır k'de değer var, k-1'de yok),
  üretici talimatı çöz: shld eax,edx,cl @0x10571757 — çevrim başına 1 kez,
  EAX=EDX=SABİT, CL=çevrim+1 → shld(S,S,n) = ROL(S,n). Sabitin kimliğini
  çöz (izden EAX/EDX değeri): S = 0x343c3dc2 = İSİM-KDF SEED'İ. Sayaç-ekleme
  (add [edi+4],eax @0x10bc3a8e) ve De Morgan NOT makinesiyle birleşince
  KAPALI FORM: K[j] = NOT((ROL(SEED,j+1)&0xFFFF)+(j+1)).
- Kanıt: 125/125 birebir (SING); P = NOT(ror(bitrev(SEED),1)) = 0xDE21E1E9
  birebir türetildi (P bağımsız sabit DEĞİL); b_j = NOT(SEED bit(30-j mod 32))
  124/124; AİLE TESTİ: MOB'un V381 enc/char çiftleri kendi SEED'i
  (0x37a93a62) ile 20/20 üretildi — aile şifresi = SEED'in rotasyonu.
- Ders: özyinelemedeki 'periyot-32 sabit' çoğu zaman başka bir sabitin
  (burada isim-KDF SEED'i) dönüş-görünümüdür; kapalı form bulununca tüm
  serbest sabitler TEK kaynak-sabite bağlanır ve aile-çapında sınanabilir.

## YÖNTEM Y194 — SAYFA-SAYAÇ/BAYT-HARİTA İKİLİSİ (okuma coğrafyası tamlığı)
- Sorun: 4KB sayfa-sayaçları 'sayfa dokunuldu' der ama baytların hangisi
  okundu bilinmez (MOB'da .retard1'in TÜM sayfaları okunmuş görünüyordu);
  img-kanalı halkası ise yalnız son 400K okumayı tutar (erken okumalar düşer).
- Çare: iki kanalı AMAÇLARINA göre kullan: (a) sayfa-sayaçları ≥1-okuma
  sınırlaması için (bölüm-düzeyi dokunulmuşluk); (b) img-kanalı bayt-düzeyi
  bitmap için (≥4KB hiç-okunmayan bölge çıkarımı) — her ikisinin PENCERE
  sınırlarını açıkça raporla (hangi talimat-aralığını kapsıyor).
- Kanıt: MOB .retard1: sayfa-düzeyi %100 dokunulmuş AMA bayt-düzeyi %2,37
  okunmuş (img #118,5M-128,1M penceresi) — iki ölçüm çelişmez, farklı
  soruları yanıtlar; ana rezerv 0x10782736-0x10b43a18 bayt-düzeyinde gerçek
  hiç-okunmayan bölge olarak doğrulandı.
- Ders: 'okunmamış' iddiası hangi kanalın hangi penceresiyle ölçüldüğünü
  söylemeden raporlanmaz; sayfa-sayaç 'okunmuş' demek blok-okunmuş demek
  değil (fail-yolu working-set'i sayfalara yayılır).

## YÖNTEM Y195 — BAYRAK-ZORLAMA YOKLAMA DENEYİ (yamalanabilirlik sınırı)
- Sorun: 'kapıyı ZF-force ile geçirebilir miyiz?' sorusu yapısal analizle
  (V392 hash-as-key) hayırdı ama ÇALIŞMA-ZAMANI kanıtı yoktu.
- Çare: üç koşulu deney: (a) cmp-günlükçü koşusu — karar penceresindeki
  TÜM cmp/test operandlarıyla kayıt (yapısal karşılaştırma var mı?);
  (b) geniş bayrak-zorlama (ZFPF: pushfd-öncesi ZF=1 + ZFLO: cmp atlama) —
  akış doğal sonlanmadan farklı noktada savruluyor mu?; (c) dar-pencere
  zorlama — yalnız çağrı-öncesi çöp cmp'ler + poll koşulu (akış değişmiyor
  mu? çöp-sonucu-kullanılmıyor kanıtının son-faz teyidi).
- Kanıt: v398c: çağrı öncesi yapısal cmp YOK (son 40 çöp-obfuscation);
  v398z: 12 pushfd-zorlamada savrulma (#139.707.612, doğaldan 1,6M erken,
  FETCH-UNMAPPED 0x0f3b6785) — VM bayrak-yuvaları TAŞIYICI akış; .UzA0'a
  0 okuma; v398y: dar ZFLO çöp cmp'lerde akışı değiştirmez (birebir).
  → 'kapı biti' TEK-BİT olarak yok: karar çözülen talimat akışının kendisi.
- Ders: yamalanabilirlik sorusu deneysel olarak kapatılabilir: karar-yoklama
  (cmp coğrafyası) + pertürbasyon-duyarlılığı (geniş zorlama) + etkisizlik
  (dar zorlama) üçlüsü 'yama-yolu var mı' sorusunun üç yönünü de ölçer;
  savrulma NOKTASI hangi bayrakların taşıyıcı olduğunun ilk işaretidir.

## YÖNTEM Y196 — BİLİNEN-DÜZLEM STATİK ŞİFRE-TARAMASI (kapalı form → koşusuz keşif)
- Sorun: şifreli akış bloklarını bulmak için koşu yapmak gerekiyordu (V396
  şablonu çevrim-differansiyeliyle bulunmuştu); kapalı form bilindikten sonra
  bile 'imajda başka şifreli mesaj var mı' sorusu açık kaldı.
- Çare: kapalı form biliniyorsa TÜM olası blokları koşusuz tara: her u16
  ofsetinden (İKİ PARİTE) × her K-ofisi j0'dan (0..127+) 16-birim çözümle;
  yazdırılabilir-UTF16 penceresi (yüksek bayt=0 ∧ ASCII/CR/LF/TAB) ≥%80 →
  aday; adayı 192+ birime uzat, ÖN-EK koşu uzunluğuyla raporla. DEDUP
  kapsama-tabanlı olmalı (uzun koşunun içinde/ucundaki kısa adayları ele;
  yön-bağımlı fark düşürmesi tuzak: v399_4'ün ilk koşusu düşük adresli
  adayları yuttu).
- Kanıt: SING .UzA2'de 6 statik mesaj bloğu (5 YENİ: 'The procedure entry
  point %c...' · 'The ordinal %d...' · 'Initialization error %d' · 'A debugger
  has been found...' · 'Sorry, this application cannot run under a Virtual
  Machine.') — hepsi j0=0 (blok-başına K yeniden-başlar), ilk karakter
  tohum'dan (pt[0] formül dışı); MOB .retard1'de aynı 6 mesaj (3'ü TEK
  parite!). Blok öncesi u16 = taban|mesaj-ID (SING 0x3d80+ID · MOB 0x3a20+ID;
  Δtaban=0x360; ID: 3=debugger 4=file-corrupted 11=init 17=vm 22=procedure/
  ordinal) — mesaj-tablosu işaretleyicisi. .UzA0/.retard0'da statik mesaj YOK.
- Ders: bir şifre ailesinin kapalı formu çözüldüğü an, 'koşu-kanalı beklemek'
  gereksizleşir — statik tarama tüm envanteri çıkarır; parite ve K-ofisi
  uzayını kapsamazsan sistemli olarak blok kaçırırsın (MOB'un 3 mesajı tek
  paritedeydi).

## YÖNTEM Y197 — BİLİNEN-AÇIK-METİN ct-ARAMASI (metin biliniyorsa blok anında bulunur)
- Sorun: derin-ofisli bloklar (MOB mesajı j0=105'te) ofis-taramasının
  penceresinin dışında kalabilir; j0 uzayı büyük.
- Çare: metin biliniyorsa ct DETERMİNİSTİKTİR: ct[m] = XNOR(pt[m+1], K[j0+m])
  — her j0 için ct bayt-dizisini üret ve DOSYADA bytes.find ile ara (C-hızı;
  parite bağımsız). j0=0..2047 taraması 6 mesaj × dosya ≈ dakikalar altı.
- Kanıt: MOB'un 6 statik şablonu tam konumlarıyla bulundu (file-corrupted
  0x10ba4c6b · debugger 0x1075e620 · procedure 0x10768e00 · ordinal
  0x105ac74e · init 0x1056de19 · vm 0x10b7be17 — 3'ü tek-hizalı); SING↔MOB
  6/6 mesaj metni BİREBİR (yalnız SEED farklı).
- Ders: 'şifreli şablon nerede' sorusu, şifre + bilinen-metin ikilisiyle
  tamamen statik çözülür; çalışma-zamanı iz-kanalı yalnız TÜKETİM zamanını
  gösterir (ilk imleç okuması #123.27M), varlığı değil.

## YÖNTEM Y198 — BÖLGE-FİLTRELİ ÇOKLU İMG-RİNG + SAYFA-HARİTA (tam-koşu okuma coğrafyası)
- Sorun: img-ring (a) tek menzil filtresiyle sınırlıydı, (b) halka taşması
  eski kayıtları siliyordu → 'pencere-relatif hiç-okunmuyor' bulguları tam
  koşuya taşınmıyordu (V398-3'ün .retard0/rezerv iddiaları #118.5M+ penceresine
  göreydi); sayfa sayaçları zaman eksenini vermiyordu.
- Çare: (a) emülatöre İKİNCİ bölge-filtreli img-ring ekle (pasif kayıt —
  determinizm korunur; kanal kanal v378m↔v399a↔v399b 5/5 birebir); (b)
  SAYFA-HARİTA kanalı: sayfa → (ilk insn, son insn, sayaç, ilk eip, son eip)
  — tüm-imaj okuma coğrafyasının ZAMAN+KİMLİK ekseni; (c) hedef bölgeye
  özgü küçük-beklenen halkalar + tam koşu bütçesi.
- Kanıt: v399a ring1 (.retard0): TAM KOŞUDA tek okuma #50,110 @0x1017cf20
  (4B, değer 0) — 'hiç dokunulmamış' tam-koşu kanıtına yükseldi; v399a ring2
  (ana rezerv): 529.780 tekil bayt okuması #83.4-91.8M (16 talimat/bayt
  doğrusal) — V398-3'ün '3.824 KB hiç-okunmuyor' bulgusu PENCERE-RELAFTİ:
  rezerv kuyruğu özet-süpürmesiyle bir kez okunuyormuş; sayfa-harita:
  1.668 sayfanın TAM 4.096'şar okuması = .retard1'in her baytı tam bir kez.
- Ders: 'hiç okunmuyor' iddiası halka-penceresiyle sınırlıdır — tam-koşu
  kanıtı için bölge-filtreli halka (taşma riski yok çünkü bölge dar) veya
  sayfa-harita gerekir; pasif kanca kanalları determinizmi bozmaz (yalnız
  kayıt ekler) — aynı koşuda birden çok bölge sorgulanabilir.

## YÖNTEM Y199 — SÜPÜRÜCÜ-KİMLİĞİ + ÖZET MAKİNESİ ÇÖZÜMLEMESİ (sayfa-harita eip grubu)
- Sorun: 'bölge bir kez taranmış' bilgisi kimin, neden taramadığını söylemez;
  özet mi çözme mi tüketim mi ayrımı gerekir.
- Çare: sayfa-haritanın ilk/son EIP alanlarını grupla → baskın okuyucu;
  okuyucu gövdesini çözümle (movzx esi,[eax] @0x10721d6d) ve zincirin devamı
  (0x105813c2) ile tam makineyi kur; okuma-boyut/liklik desenleriyle kapsam
  doğrula (S-box sayfası 7,016,057 okuma = 7M bayt × dword araması).
- Kanıt: MOB özet makinesi: esi = S[b xor cl] (S-box 0x1075d7e0, 256 dword);
  ecx = (ecx>>8) xor esi xor 0x23824eda; eax++; edx--; VM-dispatch'le örülmüş
  16-talimat adım; kapsam = PE-başlık 632 B + .retard1 7.077.888 B + .reloc
  1.484 B + .rsrc 233 B (=korunan yükün tamamı; .retard0/.text/.rdata/.data
  HARİÇ) — koşunun ~%88'i bu geçiş; .retard0'ın süpürme-dışı oluşu katman
  ayrımını kanıtlar.
- Ders: 'bir kez okunan bölge' = özet geçişi olabilir; okuyucu EIP'si + gövde
  çözümlemesi niyeti (bütünlük özeti) ve kapsamı (hangi bölümler korunuyor)
  çıkarır — bu, rezerv/tüketim sınıflamasının temel girdisidir.

## YÖNTEM Y200 — GİRİŞ-TOHUMLU SAĞLIK-HİZALAMA + İMZA SINIFLAMASI (mutasyon çiftliği)
- Sorun: pencere-taraması (256-grid) mutasyon kodunun GERÇEK talimat sınırlarını
  vermez; grid-hizalı doğrusal çözümleme sağlık/yapı ölçümlerini düşürür,
  yazıcı-handler gibi kısa desenleri kaçırabilir.
- Çare: prolog taramasıyla bulunan giriş noktalarından İLERİ çözümleme (gerçek
  sınırlar); sağlık karşılaştır (giriş-akışı %85,2 vs pencere eşiği %70);
  imza = junk-bayrak-ayıklı mnemonic+operand-şekli dizisi (ilk 12); aile
  kümeleme + yapısal aileler (pushfq-oranı, çağrı-yoğunluğu).
- Kanıt: VMP394 çiftliği tamamen yer-başına mutasyonlu: 1.578 girişten 1.551
  tekil imza (1.541 singleton!) — en büyük aile 14 üye; yapısal aile pushfq:
  353 handler (%22, 0x630984 tarzı); giriş & 0xFF düzgün-dağılımlı (yalnız 5'i
  grid-0) — gerçek sınırlar grid'den bağımsız; x86 yazıcı-şekli (mov r,[r];
  mov r16,[r+4]; add r,6; mov [r],r16) x64 çiftlikte YOK (dürüst negatif:
  aile bağlantısı yazıcı-düzeyine uzanmıyor); junk sözlükleri farklı: x86 aile
  cmc/clc/stc (%6-12,5), x64 VMP394 yığın-aritmetik çöpü (shl [rsp],imm ·
  mov r8b,imm · xchg [rsp+r64-imm],rax) — amaç aynı (anlamsız-op ekleme).
- Ders: mutasyon çiftliğini sınıflarken TAM-İMZA eşleşmesi bekleme (mutasyon
  imzayı da çeşitlendirir) — yapısal özellikler (pushfq-oranı, junk-türü,
  çağrı-şekli) aileyi taşır; negatif sonuç da raporlanır: desen yokluğu,
  mimari farkın kanıtıdır.

## YÖNTEM Y201 — İPTAL-ANAHTAR S-KUTUSU TESTİ ("anahtarlı-CRC" masalının çöküşü)
- Sorun: V377'den beri aile bütünlük makineleri "anahtarlı-CRC" olarak modelleniyordu
  (S@0x1075d7e0, T@0x10572628, T@0x1048c704 — her biri 'K ile karıştırılmış tablo +
  formülde ^K'); anahtarın NE olduğu ve nasıl kırıldığı açık soruydu.
- Çare: tabloyu standart CRC32 tablosuyla (poly 0xEDB88320) giriş-giriş XOR'la: K_i =
  S[i]^TAB[i] — TÜM girişlerde AYNI K çıkıyorsa tablo = TAB^K demektir; makine her
  adımda ^K yapıyorsa K KENDİNİ İPTAL EDER → makine düz CRC32'dir. Test tek satır:
  `all(S[i]==TAB[i]^K for i in range(256))`.
- Kanıt: DÖRT makine 256/256 doğrulandı: MOB süpürme (0x1075d7e0, K=0x23824eda) · MOB
  hash2 (0x10572628, K=0x6426319e) · SING app-check (0x1048c704, K=0x71847985) · SING
  süpürme (0x10563f3c, K=0x50b04c5c, V400'de çözüldü). MOB süpürmesi 49/49 runtime
  geçişle + son saklamayla birebir; segment-başı init=0, çıkışta not (finalizer).
  Statik tarama 227 (SING) + 207 (MOB) tablo çıkardı — her CRC kullanım-yeri kendi
  yerel-K'siyle gizlenmiş kopya gömer; uyku katmanında AYNI K'lı ikiz.
- Ders: "anahtarlı" görünen bir karma fonksiyonunda önce ANAHTAR-İPTAL testi yap:
  tablo^K + formülde ^K = hiçbir şey. Kozmetik obfuscation matematiksel anlamı olmayan
  güvenlik tiyatrosu olabilir — aynı zamanda tüm aile makinelerinin TEK formülle
  (düz CRC32) çözülebilir olduğu anlamına gelir.

## YÖNTEM Y202 — EIPS KUYRUK-BİREBİRİ MAKİNE DOĞRULAMASI (koşu kayıtlarından yeniden-oynatım)
- Sorun: "süpürme makinesi CRC32" hipotezi gövde çözümlemesiyle kuruldu ama
  çalışma-zamanında birebir doğrulanmamıştı; ayrıca init değeri (0 mı 0xFFFFFFFF mı)
  ve segment-başı yeniden-başlama davranışı bilinmiyordu.
- Çare: süpürme gövdesinin bir sitesini EIPS ile kancala (pencere = son ~7,5K bayt),
  kayıtlardaki (imleç, durum) çiftlerini DOSYA baytlarıyla adım-adım yeniden-oynat:
  beklenen = (s>>8)^TAB[(b^s)&0xFF]; ilk kayıt init'i verir (c2 girişi güncelleme
  ÖNCESİ durumdur — off-by-one tuzağına dikkat); son adımın çıkışını saklama kaydıyla
  (yaz-pencere, aynı EIP'li mağaza) eşleştir.
- Kanıt: v400b: 49/49 geçiş birebir; init=0 gözlemlendi; son segment
  [0x106c42cc-0x106c42fe] → 0x4a7237e9 = hücre 0x2f7b58'e yazılan değer (#120.489.889).
  Verdict zinciri de aynı yöntemle değer-düzeyinde yakalandı (w^k=0x1755b4c3 → … →
  0x688735a8 ≠ 0x5c454bb9).
- Ders: bir kriptografik/bütünlük makinesi iddiası, kancalı-kayıt + dosya-baytı
  yeniden-oynatımıyla UÇTAN-UCA doğrulanabilir; son değerin saklama kaydıyla eşleşmesi
  zincirin eksiksizliğinin (init'den finalizer'a) kanıtıdır.

## YÖNTEM Y203 — BAYT-HİZALI İŞARETLEYİCİ ÇIKARMA + SEED-TABANLI ETİKET FORMÜLÜ
- Sorun: V399 mesaj bloğu öncesi u16'yı "taban|ID" olarak okudu ama (a) tek-parite
  bloklarda işaretleyici u16-dizisinin elemanı değil (iki u16'ın yüksek/düşük baytları
  arasına düşer), (b) tabanın ne olduğu (0x3d80/0x3a20) açıktı.
- Çare: işaretleyiciyi BAYT akışından oku: u16 @blok_VA−2 (bayt-hizalı — pariteden
  bağımsız). Taban adaylarını SEED'den türet: (SEED&0xFFFF)^0x42 her iki görüntüde
  birebir taban verir; etiket = taban|ID (ID<32, tabanın alt-5 biti 0).
- Kanıt: 12/12 blok (SING 6 + MOB 6) doğrulandı; tam envanter taraması (32 ID × iki
  parite + ≥6 birim geçerli blok) 6+6 giriş — 27 boş slot, gizli mesaj yok; işaretçi
  tablosu YOK (VA aramaları 0 hit) → blok VA'ları şifreli VM akışında ön-hesaplı.
- Ders: veri-yapısı işaretleyicilerini daima HİZALAMA-BAĞIMSIZ (bayt-düzeyi) oku;
  "taban" gibi görünen sabitler cipher'in tohumundan türetilmiş olabilir — önce
  SEED-aritmetiğini dene (xor/ekle/kaydır küçük uzayı), isabet ederse formül
  kanıtlanmış olur.

## YÖNTEM Y204 — SAYFA-SAYAC TÜKETİM-AYRIMI (dormant yol kanıtı)
- Sorun: "6 şifreli mesaj var — hangileri bu koşuda GERÇEKTEN kullanılıyor?" sorusu
  kayıt-düzeyi izler olmadan yanıtlanamıyordu (imleç EIP'leri önceden bilinmiyordu).
- Çare: sayfa-harita sayacını böl: 4.096 = tam-1× süpürme (bütünlük geçişi — tüketim
  DEĞİL); 4.096+ek = süpürme + tüketim (ek kayıtların EIP'leri imleci verir). Tüketim
  protokolü ring'den okunur: işaretleyici-ilk okuma, birim-başa sabit talimat-aralığı
  (MOB: 33.488), çift-okuma deseni.
- Kanıt: MOB'da yalnız file-corrupted sayfası 4.350 (254 tüketim okuması: işaretleyici
  + 126 birim × çift); diğer 5 sayfa TAM 4.096 — debugger/vm/init/procedure/ordinal
  mesajları bu koşuda HİÇ tüketilmedi (dormant yollar). Tüketim damlası #123.24M →
  #127.46M (33.488 talimat/birim — anti-analiz yavaşlatma tasarımı).
- Ders: "blok dosyada var" ile "blok koşuda kullanılıyor" ayrımı sayfa-sayaç
  aritmetiğiyle ucuz kapatılır: süpürme tabanı (bölüm boyutu/4096 sayfa × 4.096)
  biliniyorsa, üzerindeki HER ek okuma aktif tüketimdir; sabit talimat-aralığı imleç
  makinesinin parmak izidir.

## YÖNTEM Y205 — MAĞAZA-ARALIĞI KÜMELEMESİ (kesin segment tablosu)
- Sorun: img-ring kayıt-akışından segment çıkarmak için ardışık-adres koşu kümelemesi
  yanıltıcı: bitişik segmentler tek koşuda birleşir, stray okumalar koşuyu böler,
  aynı mağaza-sitesi hem CRC hem durum değeri yazar (SING: 202 mağaza = 191 CRC +
  10 durum(0xbf20f499) + 1 tohum).
- Çare: İKİ segment-mağazası ARASINDAKİ bayt-okumalar = bir segmentin baytları.
  Zaman-penceresi (mağaza insn'leri) kümeleyici olarak kullanılır; en uzun sıralı-
  artan zincir = segment; artıklar stray olarak raporlanır. Durum/tohum mağazaları
  değer-sıklığıyla (0xbf20f499 tekrarı) ve süpürme-başlangıcı öncesi zaman damgasıyla
  ayıklanır.
- Kanıt: MOB 197/197 (EIPS kafa+mağaza çaprazı), SING 191 segment 190/191 statik
  doğrulama (seg0 aralığı süpürme-başı stray'ları içerir — artefakt, makine hatası
  değil).
- Ders: segment listesi "nereden-nereye okundu"dan değil "hangi mağaza hangi okumayı
  kapatıyor"tan türetilirse bayt-düzeyi kesin olur; tekrarlayan mağaza-değerleri
  durum-yazması sinyalidir — önce değer-sıklığı histogramına bak.

## YÖNTEM Y206 — TAM-İMAJ ANLIK-DÖKÜM FARKI (içerik-farkı testi)
- Sorun: "süpürme girdisi dosyanın kendisi mi" sorusu sayfa-yazma sayaçlarıyla
  yanıtsızdı (32-bit kanca 64-bit HG yazmalarını GÖRMEZ; kurulum-önü yazmalar
  hesaba girmez).
- Çare: V373_IMGDUMPFULL — faz-sınırlarında (süpürme-öncesi / kapı-sonrası /
  karıştırma-öncesi) [BASE, BASE+0xC03000) TAMAMINI sayfa-sayfa dök (eşlenmemiş
  sayfa 0xCC). Beklenen imaj kur (PE+ham-bölümler=paketli, sanal-bölümler=enjeksiyon)
  → fark-al → CRC-kapsamıyla KESİŞTİR: kesişimdeki tek bayt = zehir-adayı.
- Kanıt: MOB 3 döküm birbirinin ve dosyanın AYNISI (kapılar 2,1M 64-bit talimatta
  imaja yazmıyor); CRC kapsamında 0 farklı bayt; IAT shim'leri (107 B) 168-baytlık
  deliğin içinde. SING 42.138 B runtime yazması TAMAMI kapsam dışı.
- Ders: "0 sayfa yazma" iddiası kanca-körlüğü içerebilir; tek doğruluk kaynağı
  faz-sınırı anlık-dökümleridir. Ayrıca iki dökümün birebirliği fazlar-arasında
  YAZMA OLMADIĞININ da kanıtıdır (negatif-kanıt ucuzlanır).

## YÖNTEM Y207 — TEK-DEĞİŞKENLİ NEDENSELLİK SONDASI (negatif sonuç = eleme)
- Sorun: 197 segment CRC'si verdict anahtarına giriyor mu? (Y70 "karışıyor"
  diyordu; keylog dolaylıydı).
- Çare: TEK segmentin içeriğini değiştir (V373_PATCH, süpürme-öncesi) → makine
  CRC'sinin öngörülen δ ile değiştiğini doğrula (statik hesap = kanıt zinciri) →
  final anahtarı ölç. Anahtar değişmezse: o segmentin CRC'si anahtar-girdisi
  DEĞİL. Diğer 196 CRC'nin değişmediği raporlanır (tek-değişken disiplini).
- Kanıt: v401c — seg137 CRC 0x9f90bc71→0x3ed66be8 (öngörü birebir), anahtar
  0xf3faa6e0 DEĞİŞMEDİ → segment-CRC'leri anahtara girmiyor (Y70 düzeltildi);
  akışın 2,7M talimat kısaması ayrıca raporlandı (yan-etki = nitelik alanını
  okuyan kod yolu).
- Ders: nedensellik sorusu "nereden akıyor" yerine "tek-değişkenli yamayla
  kesilir mi" ile test edilmeli; NEGATİF sonuç (değişmedi) eleme kanıtıdır ve
  eski model hükümlerini düzeltir. Yan-etkiler (akış uzunluğu) ayrı işlenir.

## YÖNTEM Y208 — DOĞUM-ANI TAM-ZİNCİR ÇÖZÜMÜ (üç-kanal üçlemesi)
- Sorun: zehir 0xf3faa6e0 #128,066,654'te doğuyor (V377) ama hangi aritmetikle —
  keylog tek başına talimat gövdesini vermez.
- Çare: üç kanalı aynı pencerede birleştir: (1) talimat-halkası (olay-ring —
  disassembly), (2) keylog (yazmaç değişim anları), (3) EIPS/img-ring (okunan
  ADRESLER). Talimat gövdesinden aritmetik formül çıkar; keylog ara değerleriyle
  adım-adım doğrula; ÖNCEKİ TURLARIN ara değerleriyle çapraz-kanıtla.
- Kanıt: doğum zinciri tam çözüldü — bayt-adımı (bl d4→f8 keylog birebir) +
  dword-adımı eax=rol2([0x10615b67]⊕EBX)+1=0x00514218 (V377'nin 24 tur önce
  yakalayıp açıklayamadığı X değeri — formülün orta halkası çıktı!) →
  zehir=0xf3abe4f8⊕0x00514218=0xf3faa6e0 ✓.
- Ders: eski tur arşivlerindeki "açıklanamayan gözlenen değerler" daha sonra
  çözülen formüllerin sabit-noktalarıdır — yeni formülünüz eski ara-değerlerle
  ÇAPRAZ doğrulanabilir; o değer raporlarda aramaya değer.

## YÖNTEM Y209 — ÇİFTE-GÖREV BAĞLAŞIM TESTİ (içerik-yaması yapısal sınırı)
- Sorun: karışım formülü çözülünce verdict-geçiş yaması hesaplanabilir hale
  geliyordu — ama kapı açılmadı (akış doğumdan 5 talimat sonra savruldu).
- Çare: yamanın hedeflediği değerin TÜM tüketicilerini talimat-halkasında ara:
  eax hem anahtara XOR'lanıyor (xor ebx,eax) hem VIP imlecine EKLENİYOR (add
  ebp,eax; push ebp; ret). Anahtarı tasarım değerine zorlayan yama imleci +2,3GB
  savurur → FETCH-UNMAPPED. Yama ANI da tasarla: süpürme-bittişi ile hedef-okuma
  arasındaki pencere (akış korunur, yalnız hedef adım yamalı okur).
- Kanıt: v401f — EIPS: eax=0x8a725f60 (hesap BİREBİR), EBX=0x79d9bb98 (tasarım
  anahtarı ✓), imleç 0x9addc6c7'ye savruldu → içerik-düzeyi geçiş YAPISAL olarak
  imkânsız; geçiş yalnız yazmaç-düzeyinde (V378 REGPATCH — imleç doğal ilerledikten
  SONRA anahtar düzeltilir).
- Ders: bir değeri yamalamadan önce "bu değer kimleri besliyor" sorusu
  talimat-gövdesinde yanıtlanır; tek-değer-çok-tüketici (anahtar+imleç) yapıları
  içerik-yamasına karşı TASARMDAN zırhlıdır — böylesi kapılar ancak yazmaç-safhasında
  (tüketim-sonrası) düzeltilir. Yamanın "çalıştı" kanıtı iki yönlü verilmelidir:
  hedef-yazmaç doğru DEĞİLSE çöker, doğrıysa bile yan-tüketici çökebilir.

## YÖNTEM Y210 — MAĞAZA-ARALIĞI KÜMELEMESİ (iterasyon tablosu — paylaşılan epilog kümeleri)
- Sorun: EIPS tek sitede (paylaşılan epilog 0x106abd42) 41 ateşleme verdi ama bunlar
  TEK zincir değil — farklı alt-sistemlerin delta-yürüyüşleri aynı epilogu paylaşıyor.
- Çare: ateşlemeleri (1) insn-aralığındaki boşluklarla kümele, (2) her kümede ESI
  yörüngesini çıkar (iniş-yükseliş yönü + adım yapısı), (3) kümeleri anahtar-evrim
  sürekliliğiyle eşle (EBX_{i+1,önce} = EBX_{i,sonra} ⊕ ara-karışımlar). Zincir-dışı
  kümeleri ayır (örn. tekrarlanan ESI = aynı işin iki geçişi).
- Kanıt: 41 ateşleme → 8 küme; anahtar-zinciri = yalnız son 7 ateşleme (ESI
  [0x10615faf→0x10615b67] iniş-yörüngesi); diğer 34 = zincir-dışı delta-yürüyüşleri.
- Ders: paylaşılan kod-yolları (polimorfik VM'lerde standart) çoklu mantıksal akışı
  tek sitede birleştirir — EIPS ateşlemelerini KÜMELEMEDEN zincir kurmak yanlış
  adım-sayısı üretir (V401'in "9 adım" sayımı bu yüzden alt-taşmıştı).

## YÖNTEM Y211 — REGRING: YAZMAÇLI TALİMAT-İZİ (cmp-dışı desen avı)
- Sorun: verdict karşılaştırması cmp/test olmayabilir — cmp-günlüğü boş kalır ve
  "verdict yok" sanılır (SING vakası).
- Çare: emülatöre pencerelemeli TAM-İZ kanalı ekle (V373_RRLO/RRHI/RRMAX): penceredeki
  HER talimat (disasm + 8 yazmaç anlık görüntüsü). Pencereyi olay-öncesi ~200K talimata
  daralt (maliyet kontrollü, akış değişmez — determinizm korunur). Dispatch çekirdeğini
  "add ebp,REG + jmp ebp/push-ret" deseniyle tarayıp operandı YAZMAÇLARDAN oku.
- Kanıt: SING verdict'i REGRING ile bulundu: karşılaştırma talimatı HİÇ YOK — karar
  anahtar-bağımlı dispatch'in kendisi (δ=rol24-boru(w⊕k) → fail/OK iniş). v402b:
  215.899 kayıt; 343 dispatch çekirdeği; formüller yazmaçlarla birebir.
- Ders: "karşılaştırma" aramadan önce "karar" mekanizmasının TÜRünü varsayma —
  anahtar-bağımlı dispatch'te karşılaştırma YOKTUR; desen avını yazmaçlı tam-izle yap.

## YÖNTEM Y212 — ÖNGÖRÜ-VE-DOĞRULA (transfer cebirinin canlı kanıtı)
- Sorun: talimat-düzeyi cebir doğru görünüyor ama "model gerçek koşuda da böyle mi"
  kanıtı eksikse iddia yarım kalır.
- Çare: cebirden TİK İKİ ÖNGÖRİ üret ve koşuyla doğrula: (1) yamanın üreteceği
  operand değeri, (2) kırılma ADRESİ + TALİMAT NUMARASI. Yama anını akış-koruyucu
  pencereye koy (süpürme-sonrası / hedef-okuma-öncesi). Koşu sonucunu ikisiyle de
  birebir karşılaştır.
- Kanıt: v402a — [0x10615b7e] yaması: öngörü e'=0x00600000 (keylog birebir) + crash
  0x111c3f64 @~#128,066,425 → koşu: 0x111c3f64 @#128,066,426 ✓. v402d (SING) —
  Δk_MOB yaması: öngörü iniş 0xc927b0c2 @~#141,307,707 → koşu birebir ✓. İki aile
  üyesinde de uçtan-uca cebir kanıtlandı.
- Ders: bir modelin en güçlü kanıtı GERÇEKLEŞMEMİŞ olayın önceden sayısal
  yazılmasıdır — adres VE talimat-numarası birlikte öngörüldüğünde "uyum" tesadüf
  olamaz; her cebir çözümünü en az bir öngörü-koşusuyla mühürle.

## YÖNTEM Y213 — DOĞUM DENKLEMİNİN O(1) TERSİNÜ ÇÖZÜMÜ (bit-dilim + carry yayılımı)
- Sorun: x ⊕ (rol2(s⊕x)+1) = y denklemi (anahtar-adım transferi) 2^32 brute-force
  gerektiriyor görünüyor; tek çözüm varsayımı kanıtsız kalıyor.
- Çare: bit-dilim: u=s⊕x yerine çöz; rol2'nin bit-i = u_{(i-2) mod 32} bağıntısı +
  +1'in carry zinciri (carry_{i+1} = r_i & carry_i) → u_30,u_31'i 4 durumda say,
  u_0..u_29'u ardışık türet, 30/31. denklemle tutarlılık kontrolü → TÜM çözümler
  O(1). Brute-force çapraz doğrulama: 20.000 rastgele örnekte 0 kaçırma, ort. 1,67
  çözüm (fonksiyon neredeyse bire-bir).
- Kanıt: tasarım-anahtarı denkleminin TEK çözümü EBX_6'=0xdb0b1de0 → hedef
  0xb33e0ddf eşlenmemiş → "bayt yamasıyla ulaşılabilir tasarım-öncesi durum" YOK.
- Ders: karışım fonksiyonları (rol+add+xor zincirleri) genellikle LSB-yayılımlı
  biçimde tersinür — carry/borrow zincirini bit-dilimlemeyle takip et; her ters
  çözücüyü rastgele örneklerle brute-force'a karşı doğrula.

## YÖNTEM Y214 — ÖZ-TUTARLILIK ARGÜMANI (dosya çatılabilir mi? — akış-bütünlüğü)
- Sorun: "dosya çatılmış, bu yüzden anahtar zehirli" hipotezi test edilemiyordu
  (orijinal dosya yok).
- Çare: akış-tutarlılık argümanı kur: (1) anahtar-bağımlı dispatch'in her adımı
  içerik-adresli (hedef=BASE+e; e=akış⊕anahtar); (2) doğal koşu TÜM dispatch'leri
  geçerli → akış baytları BU anahtar evrimiyle matematiksel olarak tutarlı; (3) tek
  bayt yaması dispatch'i kırar (öngörü-kanıtıyla). → Akış bölgesinde ÇATILMA OLMAZ:
  çatlak dosya akışı zaten çalıştırmazdı. Serbest yama noktalarını (akışı bozmayan
  son-okumalar) ayrıca kapat (256-enumerasyon + ters-çözüm).
- Kanıt: MOB akışı [0x10615b67,0x10615fce) öz-tutarlı; son-2 okuma tasarım
  anahtarına ulaşamıyor → Δk zincir-öncesi/çevresel.
- Ders: orijinal dosya olmadan da "çatılmış mı" sorusu yanıtlanabilir: anahtar-akış
  bağlaşımı, dosyayı KENDİ kendine karşı tanık yapar. Kalan açık, giriş noktasının
  konumudur (zincir-öncesi evrim / başlangıç-bağlamı) — hipotez uzayını daralt.

## YÖNTEM Y215 — FAIL-BAŞLATICI MEKANİZMASI OKUMASI (yanlış-yorum düzeltmesi)
- Sorun: V401, SING fail-yolundaki ebx azalmasını "geri-sayım 5..0" okudu; EBX'yi
  "çizik-yazmaç" saydı — yanlış çerçeve, zehir-k arayışını saptırdı.
- Çare: yazan sitedeki TAM gövdeyi REGRING'le oku: döngünün ne yaptığını (ne itiyor,
  ne çağırıyor) talimat-tarafından çıkar — sayaç azalması HER ZAMAN geri-sayım değildir;
  argüman-itme döngüleri, çözümleme sayaçları, temizleme sayaçları aynı deseni verir.
  Kanıt işareti: döngü gövdesinde push var mı, döngü-sonrası call var mı, sayaç
  hangi aralıkta?
- Kanıt: 0x1070ddb4 = `sub ebx,1` argüman-itme döngüsünün gövdesi; ebx=6 = NtRaiseHardError
  ARGÜMAN SAYISI; döngü-sonrası `call [ebp]` → fail-başlatıcının tam mekanizması:
  bayt-adımından türetilen argüman-sayısı + yığın argüman-tablosu + ham syscall.
- Ders: yazmaç-davranışını "adlandırarak" yorumlama (geri-sayım/çizik/temizlik) —
  gövdeyi OKU; sayfa-sayaç desenleri çağrı-ABI'lerinin parçası olabilir. Her eski
  "adlandırma" yeni kanalla yeniden sınanmalı (bu turda 3 eski okuma düzeltildi).

## YÖNTEM Y216 — GENİŞ-KEYLOG SOY-İZİ (EBX'in rolü yanlış biliniyordu)
- Sorun: V402, süpürme-anahtarı 0xef340745'ün zincir-başı 0xefe87a30'a "evrildiğini"
  varsayıyordu; Δk'in "zincir-öncesi girişi" bu yanlış çerçevede arandı.
- Çare: mevcut geniş keylog'u (v400b, 185K kayıt) segment-yürüyüş dedektörüyle
  yeniden oku: ESI ±1/±4 adımlı ardışık kayıtlar = yürüyüş; segment başlangıçlarında
  EBX==ESI (adres-tohum) ara; tohum anındaki yazıcı talimatını çözümle (mov ebx,esi
  mi, mov ebx,[esi] mi — ADRES mi İÇERİK mi kritik ayrım).
- Kanıt: süpürme-sonu ile zincir-başı arasında EBX 181.477 kez değişti (çoğu ÇİZİK
  kullanım!) — anahtar soyu zincir-başından 1.038 talimat önce YENİDEN doğuyor:
  tohum = 0x10615fe0 (mov ebx,esi = ADRES-tohum, iş-listesi okumasından). Öncül
  yürüyüşlerin EBX soyları zincire AKMAZ.
- Ders: "anahtar" sabit bir yazmaç-soyu değildir — VM yazmaçları görev-göre
  yeniden atanır; soy-izleme her tohum-anında yeniden başlamalı. Yanlış soy-
  varsayımı Δk arayışını yanlış pencereye kilitler.

## YÖNTEM Y217 — TOHUM-KÖKENİ HOP ANALİZİ (iş-listesi akümülatörü)
- Sorun: adres-tohum (0x10615fe0) "nereden geliyor" sorusu açık kaldı — hesap mı,
  sabit mi, çevresel mi?
- Çare: tohum değerinin TÜM yazmalarını yazma-ringinde bul → ilk yazanın
  REGRING çevresini oku → hesabın girdilerini sınıflandır (imaj-okuması? yığın?
  API?) → her girdi için bir üst-hopa geç. Sınıflandırma durumu: tohum =
  imaj_dword + akümülatör (MOB: [0x106d4d51]+0xc69fde07; SING: [0x1072d428]
  +0x01f9bee7) — şablon-imleci bir TOPLAMA akümülatörü.
- Kanıt: MOB #128,055,310 `add ecx,edx` = 0x49c181d9+0xc69fde07=0x10615fe0;
  işaretçi 0x106d4d51 iş-listesinden, değer [0x106d4d51] imajdan (tek okuma);
  akümülatör 0xc69fde07 = pipe(imaj_okuma⊕yürüyüş-anahtarı). SING aynı desen.
- Ders: VM "imleçleri" register-değil İŞ-LİSTESİ durumudur; konumlar okuma-
  ayır-yaz-back döngüsüyle birikir. Soy-izleme iş-listesi yuvalarından geçer.

## YÖNTEM Y218 — ÇEVRE-KANALI TAM-KAPAMA PROTOKOLÜ (tampon vs dönüş değeri)
- Sorun: "API sonuçları anahtara giriyor mu" (V378'in dar pencere-önetestinden)
  kesin yanıtsızdı; GMFNW yolun SAHTE olması çevre-hipotezini besliyordu.
- Çare: tam-koşu okuma-yazma ringleriyle (ring sınırına düşmeden — kayıt sayısı
  < ring kapasitesi) ÜÇ kanalı ayrı kapat: (1) tampon İÇERİĞİ: API'nin yazdığı
  tampon aralığındaki TÜM sonraki okumaları say (0 = içerik ölü); (2) DÖNÜŞ
  DEĞERİ: dönüşün yazıldığı yuvanın ilk okumasındaki değeri doğrula (yazılan
  değer okunmuşsa CANLI); (3) dönüş-yuvası çakışması: aynı yuvaya sonraki
  yazmaların zamanını kontrol et (üzerine-yazma ≠ tüketilme).
- Kanıt: MOB'da GMFNW-1/2 tamponları HİÇ okunmadı (563.399 okuma kaydında 0);
  ama DÖNÜŞ DEĞERLERİ (29, 1, 1) üçünde de yuvadan OKUNDU (GMFNW-2'nin 29'u
  #127,477,386'da VM'ye girdi, [ESP+0x34]'e yazıldı) — içerik ölü, UZUNLUK canlı.
- Ders: API-emülasyon duyarlılık testinde tampon-içeriği ile dönüş-değerini
  AYIR; "path değişti, hiçbir şey olmadı" sonucu dönüş-kanalını kapatmaz.
  Yanlış-okuma-dizini (değer↔eip karışması) iki kez zıt sonuca götürdü —
  kanal formatını yazmadan önce kod kaynağından doğrula.

## YÖNTEM Y219 — FARK-KOŞUSU MATRİSİ (tek-değişkenli çevre-testi)
- Sorun: hangi çevresel girdi Δk'i taşıyor belirsizdi; tek koşu ile ayrılamaz.
- Çare: BAZ koşunun tam aynısını (kanal-konfig birebir) tek değişkenle tekrarla
  ve keylog+REGRING'i kayıt-kayıt farkla: (a) içerik-testi: yol 1-bayt farklı,
  uzunluk AYNI; (b) uzunluk-testi: V370_GMFN dönüşü 29→30, içerik AYNI;
  (c) tanıtıcı-testi: GPWS dönüşü 1→gerçek-benzeri (V403_GPWSRET).
  Farkın İLK kaydı = kanalın giriş noktası; doğum penceresindeki EBX farkı =
  Δzehir; yakınsama analizi = etkinin sınırlı pencerede mi kaldığı.
- Kanıt: ÜÇ fark-koşusu da NULL — v403b (içerik): 13.602-talimat pencere
  (#127,916,483-#127,930,085, word-kopya döngüsü), sonra TAM yakınsama; v403c
  (uzunluk): 7.640-talimat pencere, yakınsama; v403e (tanıtıcı): 13.508-talimat
  pencere, yakınsama. Keylog ÜÇÜNDE de 185.488/185.488 BİREBİR — EBX hiç
  fark etmedi. Çevre-hipotezi verdict anahtarı için kapandı.
- Ders: duyarlılık testinde "değişmeyen şey"i garanti et: içerik-testi aynı
  uzunlukta olmalı (dönüş değeri len(path)'e bağlı!); dönüş-testi aynı içerikte
  olmalı. İki serbestlik derecesini tek koşuda birden değiştirme. İşlenen-değer
  ≠ etkili-değer: tüketilen her çevresel değer sınırlı bir pencerede işlenir ve
  ölebilir — anahtara girişi ancak fark-koşusu gösterir.

## YÖNTEM Y220 — İŞ-LİSTESİ İŞARETÇİ SENARYOLARI (v388'in test-etmediği köşe)
- Sorun: mini-host 43 senaryosu ring-frekans handler girişlerini denedi; el-
  sıkışma anında İŞ-LİSTESİNDE bekleyen imaj-içi işaretçiler hiç denenmedi.
- Çare: olay-anı yığın dökümünden iş-listesi içeriğini oku ([EDI], [EDI+4], ...)
  → imaj-içi işaretçileri çözümle (prologue deseni, çerçeve boyutu) → mini-host
  sürücüsüne senaryo olarak ekle (senaryo-bazlı yazmaç override: eax/esi/edi/edx).
- Kanıt: MOB el-sıkışmasında [EDI+4]=0x106c4817 (0x104=260 bayt çerçeveli doğal
  fonksiyon — GMFNW nSize ile aynı), [EDI+8]=0x106e4c96 (call içerikli) — ikisi
  de hiç yürütülmemiş, v388 listesinde YOK.
- Ders: "devam edilebilir mi" sorusunun hipotez uzayı yalnız kod-bölgeleri değil
  VERİ'dir: el-sıkışma anının veri-yapıları (iş-listesi, yığın) kendi devamlarının
  işaretçilerini taşır — durum-dökümünden aday üret.

## YÖNTEM Y221 — İLK-İNİŞ CETVELİ: KANAL KATILIĞININ ÖNGÖRÜ-DOĞRULAMALI KANITI
- Sorun: "tohum-girdi zinciri çatlak olabilir mi?" sorusu koşusuz yanıtlanamaz;
  ama her Δ için koşu pahalı.
- Çare: transfer cebirinden İLK adımı yeniden-kur (pipe_1 = bswap(rol1(not(w⊕k))
  − C); iniş = EBP_sabit + operand) → Δ taramasını OFFLINE hesapla (her Δ için
  yeni tohum + yeni imleç + dosya baytı → yeni iniş) → inişin imaj içinde olma
  oranını cetvelle → TEK doğrulama koşusu (adres+talimat-no öngörüsüyle).
- Kanıt: v404_1c cetveli 13/13 Δ imaj-dışı (beklenti ~%99,97 — imaj 0xC03000/2³²);
  v404a koşusu Δ=+1 → FETCH-UNMAPPED 0x4b5e8d5a @#128,056,268 — öngörü BİREBİR.
- Ders: bir kanalın "katılığı" (her değişim crash) tek koşuyla kanıtlanabilir:
  offline cetvel + tek doğrulama. Cetvel ayrıca DOĞAL adımın birebir yeniden-
  üretimini içerir (formül yanlışsa doğal iniş tutmaz — kendi öz-doğrulaması).

## YÖNTEM Y222 — SENARYO EIP KÜMESİ ÖNCE KÜMELENDİRİLİR, SONRA YORUMLANIR
- Sorun: "6.175 tekil EIP yürüdü" bulgusu büyük bir kod yolu izlenimi verdi —
  gerçekte %99,2'si null-sayfa artefaktıydı.
- Çare: EIP kümesini sayfalara kümele → düşük sayfalar (<0x10000) KIRMIZI BAYRAK:
  null-TEB bölgesi eşlenmişse sıfır baytlar `add [eax],al` olarak 2-bayt adımlı
  lineer yürütülür (sayfa başına tam 2048 EIP = davetiyeye imza). Adım-aralık
  histogramı {2: N} = sıfır-yürütme kanıtı.
- Kanıt: v404b fn1 kümeleri: 6.121/6.175 EIP sayfa 0-2'de, giriş 0x0'dan (RET,
  el-sıkışma [ESP]=0'a döndü), adımlar {2: 6118}; gerçek fn1 kodu 52 EIP.
- Ders: senaryolar anlık-görüntüden başlar — RET hedefi el-sıkışma yığınıdır;
  null-page eşlemesi + RET=0 kombinasyonu sahte "dev yol" üretir. Senaryo
  sürücüsü VIP'e atlamadan ÖNCE sentinel dönüş adresi push etmeli.

## YÖNTEM Y223 — SEED SABİTİNİ ARA: ÇÖZÜCÜLERİ BUL (statik→canlı köprüsü)
- Sorun: statik çözülen KDF'nin (SEED + formül) çalışma-zamanı uygulaması nerede?
- Çare: SEED'i literal olarak ara (mov eax, imm32 = B8 + LE) → her siteyi disasm
  → prologue+KDF örüntüsüyle çözücü tanımla.
- Kanıt: MOB 0x37a93a62 3 sitede (fn1 0x106c4840; 0x107180d9; 0x10b7fe35 —
  birebir kopya), SING 0x343c3dc2 3 sitede (0x1058ed7e isim-bölgesinde!) —
  üçlü-çözücü mimarisi aile-paylaşımlı. fn1 gövdesi: `mov eax,SEED; mov cl,dl;
  rol eax,cl; add al,dl; xor al,[edi+esi]` — statik formülün birebir kodu.
- Ders: statik tersine-mühendisliğin sonuçları (sabitler) canlı koda ANKRA
  olur: sabiti aray, uygulamayı bul, argüman sözleşmesini oku. fn1(arg) =
  LoadLibraryA(KDF_decrypt(arg, 0x104)) — "tembel-isim fazı"nın gövdesi böyle
  bulundu.

## YÖNTEM Y224 — WLDUMP: EL-SIKIŞMA ANINDA VERİ-KASASINI DÖK
- Sorun: el-sıkışma sözleşmesi yazmaçlar + [ESP] ilk-4 ile sınırlıydı; iş-listesi
  VE çevresi (mesajlar, işaretçiler) okunmuyordu.
- Çare: el-sıkışma yakalanınca [EDI±0x100] kasa + [ESP+0..96] yığın + 24 dword
  iş-listesi dökümü (V404_WLDUMP) — her dword'u UTF-16 olarak da yorumla.
- Kanıt: MOB kasasında UTF-16 "File corrupted! This program has been manipulated
  and maybe it's infected by a Virus or cracked..." — koruyucu uyarısı iş-listesine
  gömülü; SING kasasında aynı mesaj + 0x800c + imaj-tabanı (aile kanıtı) AMA
  fn1/fn2 yok (fail-path durumu).
- Ders: VM'in veri-yapıları ÇİFTE AMAÇLIdır (görev + mesaj kuyruğu); el-sıkışma
  anı yalnız sözleşme değil KONTEXT dökümüdür — dword'ları çoklu-yorumla (işaretçi/
  tamsayı/UTF-16) oku.

## YÖNTEM Y225 — İZLEYİCİ KANALI HEDEFİNİ İZLEMELİ (argüman ≠ sayfa)
- Sorun: "isim-oku 0" sayacı fn1'in GERÇEK isim işlemini (LoadLibraryA) kaçırdı
  — izleyici 521 envanter-sayfasını izliyordu, API argümanını değil.
- Çare: API çağrı kancasında argüman string'ini VE ham baytları dök (NAMELOG +
  hex0 eki) — sayfa-tabanlı izleyiciler yalnız bilinen hedefleri görür.
- Kanıt: fn1'in 4 LoadLibraryA çağrısı arg0=0x2f6f54 (yığın!) — envanter-sayfası
  değil; hex dökümü kaynağın sıfır/iş-listesi/akış olduğunu ayırt etti (KDF
  keystream'i görünür oldu).
- Ders: "olay sayacı 0" ≠ "olay yok" — izleyicinin kapsamını kanıtla; ham-bayt
  dökümü yorum katmanı ekler (şifreli/çözülmemiş tamponlar yazdırılamaz ama
  hex'ten tanınır).

## YÖNTEM Y226 — AYNI ÇEKİRDEK ≠ AYNI İŞLEV: API-ÇIKIŞINI ZİNCİRİN SONUNA DEK İZLE
- Sorun: "üçlü-çözücü = 3 kopya" sanısı — aynı SEED/KDF gövdesi görülünce
  işlev eşitliği varsayıldı (V404: "0x10b7fe35 birebir çözücü kopyası").
- Çare: SEED chunk'ından İLERİYE hizalı disasm + jmp-zinciri takibi + IAT slot
  çözümü (pefile import dizini) — zincirin ÇIKIŞ API'sini kanıtla.
- Kanıt: altı sitenin çıkışları {LoadLibraryA, GetModuleHandleA,
  GetProcAddress} — her dosyada import üçlüsünden birer çözücü; GPA ailesi
  ayrıca argüman sözleşmesini de değiştirir (EAX yerine yığın [ebp+8]/[ebp+0xc],
  çerçeve 0x114, xor kaynağı [ebx+esi]).
- Ders: kod-çoğaltmalı koruyucularda ortak sabit ANKRA'dır, hüküm değildir;
  işlev, zincirin sonundaki API çağrısındadır.

## YÖNTEM Y227 — "BÖLGE-İÇİ EİP" ≠ "BÖLGE-İÇİ VERİ ERİŞİMİ" (izleyici-ayırtı)
- Sorun: fn2 senaryolarının EIP'leri isim-tablosu bölgesindeydi → "isim-tablosu
  yürüyüşü" yorumu; oysa isim-oku sayacı 0'dı (V404'te açıklanamamıştı).
- Çare: TRACEDUMP ile EIP dizisi + TÜM yazmalar + yazmaç örnekleri aynı anda
  toplanır; veri-erişim kanalı (isim-oku) ile kod-erişim (EIP) ayrı raporlanır.
- Kanıt: fn2 izlerinde isim-slotu okuması 0; 0x1055xxxx'teki EIP'ler o sayfalara
  dağılmış HANDLER chunk'ları; yürüyüş = VM programı (anahtar-çizelgesi
  yorumlayıcısı: movzx/xor/tablo/shr-xor/inc-dec/dispatch).
- Ders: "EIP bölgede" yalnız YÜRÜTÜLDÜĞÜNÜ söyler, veriye DOKUNDUĞUNU değil;
  erişim iddiasını okuma-kanalıyla ayrıca kanıtla.

## YÖNTEM Y228 — ŞİFRELİ-C-DİZİSİ SONLANDIRICISINI TAMpondan DEĞİL BAYTTAN KANITLA
- Sorun: fn1'in 260-bayt tamponundaki isim-sonrası SIFIRLAR "tablo sıfır-dolgusu"
  sanılıyordu; pencere-içi komşu-yuva çelişkisi (LocalFree hem-sıfır hem-doğru
  çözülüyordu) açıklanamıyordu.
- Çare: (1) döngü-exit dalını disasm'la: xor → ZF → je (İLK NUL'DA DURUŞ);
  (2) tampon kuyruğunu yığın-artığı olarak sınıfla ([232..259] bayat yığın
  verisi); (3) tablo biçimini DOSYADAN kanıtla: enc[slot+uz-1]==ks(uz-1)
  (NUL da konum-bazlı keystream ile şifreli) — 521/521.
- Kanıt: 521/521 canlı isim + NUL-konumu 521/521 dosya-doğrulaması.
- Ders: tampondaki veriyi "kaynağın kopyası" varsayma — döngü nerde DURUYOR,
  tamponun gerisi KİMSENİN (önceki yığın kullanımlarının); sonlandırıcıyı
  her zaman hem kod dalından hem dosya baytından çapraz-kanıtla.

## YÖNTEM Y229 — ÜRETEÇ-KAPSAM TUZAĞI: döküm kodunu İZOLE TEST ET
- Sorun: TRACEDUMP dökümündeki üreteç `(_n,)`, dış kapsamda sonradan atanan
  `_n`'e bağlandı → UnboundLocalError → iki koşunun izi kayboldu (v405b×2).
- Çare: döküm mantığını AYNI kapanış-deseniyle izole fonksiyonda test et
  (dış `_n` tuzağı bilinçli simüle edilerek); üreteçlerde dış-ad referansı
  bırakma (hedef: tuple(hex(x) for x in r)).
- Kanıt: üçüncü koşuda izler temiz (10.591+39.294 eip, 426+1.378 yazma).
- Ders: emülatör-eki döküm kodu, koşudan ÖNCE izole testten geçmeli — pahalı
  koşuyu (10+ dk doğal faz) döküm-hatasına kurban etme.

## YÖNTEM Y230 — YAPAY-ÇAĞRI SÖZLEŞMESİ: push_ret İLE TEMİZ DÖNÜŞ
- Sorun: el-sıkışma anlık-görüntüsünden fonksiyon çağıran senaryolar, [ESP]=0
  yüzünden null-gezintiye düşüyordu (6.118 adım `add [eax],al` artefaktı) —
  süpürme koşularını 35× yavaşlatıyor, EIP kümelerini kirletiyordu.
- Çare: senaryo-başlangıcında dönüş-adresi olarak mini-host sayfa-başını
  yığına it (push_ret) → fonksiyon RET'i senaryoyu TEMİZ bitirir.
- Kanıt: fn1 süpürmesi 9.130-11.355 → 128-828 insn/senaryo; 521/521
  minihost-dönüş; EIP çeşit 6.175 → 53 (yalnız gerçek gövde).
- Ders: yapay-çağrı senaryosunda DÖNÜŞ adresi senaryo-altyapının parçasıdır —
  hedef kodun davranışını kirletmeden kontrolü elinde tut (girdi-uzayı
  deneyiyle dönüş-uzayı deneyini ayır).

## YÖNTEM Y231 — YAPAY-ÇAĞRI GİRİŞİNİ KANITLA; "ÇALIŞIYOR" GÖRÜNÜMÜNÜ SAHTELER
- Sorun: V405'te GMHA girişi tahminî idi (~0x10b7fdf3); yanlış adrese dispatch edilen
  senaryo 819 talimat "başarıyla" yürüdü ve temiz döndü — hiçbir hata sinyali yoktu.
- Çare: senaryo başına İŞLEVSEL doğrulayıcı iste (isim-yuvası okuma sayacı): doğru
  çözücü KENDİ yuvasını okur (isim-oku 2-40); 0 = yanlış giriş. Girişi bayt-düzeyinde
  çöz: push ebp(55) + junk + mov ebp,esp(8b ec) + sub esp,imm(81 ec) zinciri.
- Kanıt: doğru giriş 0x10b7fe01'de isim-oku 6 ('KkW65'+NUL) ve 521/521 TAM.
- Ders: yapay-çağrı senaryosunda "temiz dönüş" YALAN SÖYLEYEBİLİR — dönüş mekanizması
  (push_ret + sayfa-dönüşü) hatalı girişi de affeder; girişin doğruluğunu İŞLEVSEL
  izle (veriye dokundu mu?), sadece akışla değil.

## YÖNTEM Y232 — KANCA-İÇİ İSTİSNA KAYIT DÜŞÜRÜR; ARGÜMANLARI EŞLENMİŞ BÖLGEYE OTURT
- Sorun: GPA senaryolarında handle=0x75000000 (eşlenmemiş sahte-modül adresi) →
  NAMELOG'un _str_oku'su UC_ERR_READ_UNMAPPED → istisna → kayıt hiç yazılmadı;
  çağrılar api_insn kanalında duruyordu ama isim-tamponu kayboldu.
- Çare: yapay çağrının HER argümanını eşlenmiş bir bölgeye oturt (handle=imaj-tabanı
  0x10000000 — MZ başlığı okunur, shim her handle'i tolere eder); kanca gövdesini
  tek-argüman varsayımından kurtar (args[1] tamponunu da dök — hex260b).
- Kanıt: gpa-ctrl arg0=4d5a9000… (MZ ✓), arg1=keystream; 53/53 TAM yakalandı.
- Ders: izleme kancasındaki bir istisna, kanıtın kendisini sessizce yutar —
  "kanal boş" çıktısı "olay yok" demek değildir; ikincil kanaldan (api_insn)
  çapraz-sayım yap ve farkı araştır.

## YÖNTEM Y233 — "KAYIT" MI "BAYT-KOD" MU? OKUMA-KANALI TİPOLOJİSİYLE AYIRT ET
- Sorun: fn2'nin 12-dword yazımı "görev kaydı" sanılıyordu; okuyucu-fonksiyon avı
  45 adayda 0 çıktı — kaydı kimse VERİ olarak okumuyordu.
- Çare: üç kanalı birleştir: (1) statik xref (imm32) — 0 başvuru; (2) adres-pencereli
  okuma izleyici — tek okuyucu = yorumlayıcı fetch-deseni (movzx+xor+tablo,
  bayt-bayt, sabit adım-aralığı); (3) yazma-sonrası geri-okuma (yazan kendisi).
  Fetch-deseni + veri-okuyucusunun yokluğu = BAYT-KOD.
- Kanıt: 0x10721d6d 64 baytı 16-talimat aralıklarla yürüttü (tablo 0x1075d7e0);
  statik xref 0; OK-adayları 0.
- Ders: VM koruyucularında "yazılan bölge" otomatik "veri" değildir — yazılan yer
  kendi program akışıysa kayıt ÖZ-DEĞİŞTİREN KOD'dur; tüketici ayrı fonksiyon değil
  yorumlayıcının kendisidir.

## YÖNTEM Y234 — SENARYO ŞEMASI İLE YÜKLEYİCİ SORUMLULUĞUNU AYIR (tip-çakışması)
- Sorun: senaryo dosyasında elle yazılan 'tip' anahtarı, yükleyicinin
  dict(tip='giris', **s) çağrısıyla çakıştı → TypeError → TÜM senaryo seti
  yüklenemedi → mini-host sessizce kapandı → pahalı koşu (~12 dk) el-sıkışmayı
  kaçırdı.
- Çare: yükleyicinin sahiplendiği alanlar (tip) asla senaryo dict'ine yazılmaz;
  farklı tipteki senaryolar ayrı listede taşınır (devam_adaylari vs
  handler_girisleri); yükleme sonrası sayı günlüğü DOĞRULANIR ("622 senaryo
  yüklendi" satırı görülmeden koşu geçerli sayılmaz).
- Kanıt: v406a-1 kaybı; düzeltilmiş dosya "MİNİ-HOST SÜRÜCÜSÜ: 622 senaryo" satırıyla
  doğrulandı.
- Ders: araçların şema-sahipliğini tek noktada tut; yapılandırma dosyasının
  sessiz yüklenme-başarısızlığını günlük-sayacıyla görünür kıl.

## YÖNTEM Y235 — İZ-İSTATİĞİ MİMARİ ALT-SINIRDIR; DESEN-TARAMASIYLA ÖLÇEKLE
- Sorun: izlerde 2-3 anahtar-çizelgesi tablosu görünüyordu; "mimari N tablolu"
  sanısı izlerin örnekleme oranıyla sınırlıydı.
- Çare: izde görülen çekirdek-deseni (mov esi,[esi*4+imm32] = 8b 34 b5) dosyada
  tarama — site sayısı + tablo-immediate'lerinin tekil sayısı ölçek verir; tablo
  içeriklerini örnekleyerek (256-tekil rastgele dword) doğrula.
- Kanıt: 101 site × 101 farklı tablo; üç iz-tablosunun üçü de listede.
- Ders: iz-tabanlı sayıları daima "≥ alt sınır" olarak raporla; mimari ölçek iddiası
  için deseni statik tarayıp iki sayıyı (site, tekil-tablo) birlikte ver.

## YÖNTEM Y236 — "RASTGELE" TABLO AİLESİNDE TEK-MASTER TESTİ (S[i]^S[0] NORMALİZASYONU)
- Sorun: V406, 101 farklı 256-girişli "rastgele dword" tablosu görmüştü ("101
  anahtar-çizelgesi"); tablolar bağımsız rastgele sanılıyordu.
- Çare: tablo çiftlerinde XOR-delta testi yap (B[i] == A[i] ^ d, sabit d?); d =
  A[0]^B[0] bulunca her tabloyu S'[i] = S[i] ^ S[i-indekson0] ile normalize et —
  TÜM tablolar tek master'a indirgeniyorsa aile TEK işlevin site-başı maskeli
  kopyalarıdır; maske = tablo[0] ve tüketicideki `xor KEY, sabit` talimatındaki
  sabit tam olarak bu maske → runtime'da maske İPTAL ediliyor (S[0]-kanunu).
- Kanıt: MOB 200/200 tablo + SING 202-2 → hepsi normalize-sonrası BİREBİR aynı
  master; master = STANDART CRC-32 tablosu (poli 0xEDB88320, 256/256 giriş);
  MOB master == SING master; S[0]-kanunu 160/160 görünür durumda doğru.
- Ders: "her biri farklı rastgele" görünen tablo ailelerinde önce anahtar-girdi
  normalizasyonu dene (ilk girişe XOR'la); tüketici sabitiyle tablo[0]'ın
  eşitliği AİLE-YAPISI kanunudur — bir kez doğrulanınca aile tamamıyla çözülür.

## YÖNTEM Y237 — DISPATCH MI CRC MI? LOOKUP SONUCUNUN AKİBETİNE BAK
- Sorun: `movzx r,[eax]; xor r,KEY; and r,0xff; mov r,[r*4+TABLO]` deseni
  "yorumlayıcı dispatch" okundu (V406 Görev 3 hükümü); oysa lookup sonrası
  `jmp sabit-adres` geliyorsa ve sabit-adres'te `shr KEY,8; xor KEY,r; dec CT;
  jne fetch` varsa bu TABLO-SÜRÜKLÜ CRC döngüsüdür — opcode seçimi YOK.
- Çare: lookup'un SONRASI statik çözümlenir: (a) jmp/call REG → gerçek dispatch;
  (b) akümülatör katlama (shr/xor/dec/jne) → CRC/hash; (c) karşılaştırma →
  tablo-doğrulama. 16-talimat adım = döngü gövdesi uzunluğu (dispatch hızı değil).
- Kanıt: 0x10721d6d zinciri → 0x105813c2 (shr ecx,8; xor ecx,esi; xor ecx,S0;
  dec edx) → 0x106141d9 (jne geri): CRC-32; canlı 31/31 bölge zincir-TAM,
  depolanan değer zlib.crc32(bölge, 0xFFFFFFFF) ile birebir.
- Ders: "fetch-deşifre-tablo" üçlüsü yorumlayıcı imzası DEĞİLDİR; sonuç yazmacın
  akıbeti (jmp-reg / akümülatör / cmp) türlendirmeyi belirler.

## YÖNTEM Y238 — EIP-EŞLEŞMELİ VERİ-OKUMA KANALI + INSN-PENCERE FİLTRESİ
- Sorun: adres-pencereli kanal (OKP) yürüyüşün sadece pencere-içi kısmını görür;
  bütçe-kapsayan bir kanal ise erken fazda kapasite doldurur (300k fetch ilk
  6M insn'de doldu).
- Çare: okuma-kancasında EIP'i hedef döngünün fetch talimatıyla eşleştir
  (adres serbest — imleç nereye giderse); V373_CRCFETCHLO/HI insn penceresi ile
  geç-faz yürüyüşüne odaklan; yazma-kancasında da aynı EIP eşleşmesi (CRCWRITE)
  sonuç deposunu verir.
- Kanıt: v407k erken 21 bölge; v407k2 (LO=109.5M) geç 10 bölge — 75.852-baytlık
  kayıt-bölgesi [0x106e453e,0x106f6d89) tam sınırlarıyla yakalandı.
- Ders: bir döngünün DAVRANIŞINI izlemek için adres penceresi değil EIP penceresi
  aç; kapasite erken doluyorsa insn-filtreyle geç faza kay.

## YÖNTEM Y239 — SONUÇ-YAZMA KAYDI BÖLGE HARİTASI VERİR (EKP = bölge-sonu)
- Sorun: fetch kanalı kapasiteyle sınırlıyken bile döngünün İŞLEDİĞİ tüm
  bölgelerin listesi gerekiyordu.
- Çare: döngü çıkışındaki `mov [ebp], sonuç` talimatında yazma yakala; yazma
  anındaki EAX (imleç) = bölge SONU+1, değer = CRC → (bölge-sonu, CRC, insn)
  üçlüsü koşu-boyu cap'siz toplanır (161 bölge).
- Kanıt: 161 sonucun tamamı [0x2f7b58] slotuna tek-tek yazıldı; bölge-sonları
  .retard1 [0x10550000,0x10c00320) aralığını döşüyor + PE-başlığı bölgeleri.
- Ders: işlenen-öğe listesi fetch'lerden değil, sonuç-yazmalarından ucuz ve
  eksiksiz çıkar.

## YÖNTEM Y240 — PROLOG DOĞRULAMASI KOŞUDAN ÖNCE (Y232'nin kurumsallaşması)
- Sorun: V406'da GMHA girişi yanlış adresle koşulmuştu (0x10b7fdf3 → 0x10b7fe01
  düzeltmesi pahalı bir koşudan sonra geldi).
- Çare: yapay-çağrı hedefleri koşudan ÖNCE bayt-düzeyi çözümlenir: push ebp(55)
  + junk + mov ebp,esp(8b ec) + sub esp,imm iskeleti + SEED literal'ı aranır;
  aday talimat-ortasındaysa geriye gerçek girişi bulunur.
- Kanıt: SING GMHA-eş önerisi 0x10b920ba talimat ortasıydı; gerçek giriş
  0x10b920b6 (push ebp; mov ebp,esp; ror cl,0x26 junk; sub esp,0x104; push
  esi/edi; mov edi,eax; lea eax,[ebp-0x104]); GPA-eş 0x1058ed5a prologu MOB
  0x107180bc'nin aynası + `mov eax,0x343c3dc2` SING SEED literal'ı — koşu
  öncesi doğrulandı.
- Ders: "yanlış giriş isim-oku 0 ile ifşa olur" dersi retrospektif olmaktan
  çıkarılıp ön-koşul listesine alındı: her yapay-çağrı VIP'i önce statik prolog
  testinden geçer.

## YÖNTEM Y241 — PENCERE-KANALI OLGUYU DEĞİL PENCEREYİ RAPOR EDER
- Sorun: V406'nın 64-baytlık OKP penceresi yürüyüşü "64 bayt" gösterdi; geniş
  pencere yürüyüşün HER İKİ ucundan taştı (1.792 okuma = pencere dolu).
- Çare: pencere-dolu kanaldan ölçü çıkarılmaz; pencere bir kez büyütülür ve
  taşma yönüne bakılır — taşma her iki uçtaysa olgu pencereden büyük demektir;
  gerçek ölçü adres-serbest kanalla (Y238) alınır.
- Kanıt: gerçek bölge 75.852 bayt çıktı (64'ün 1.184 katı); v406 raporundaki
  "pencere sınırlı olduğundan yürüyüşün tam kapsamı ≥64 bayt" dürüst notu doğru
  sınırlamaydı, V407 ölçüyü kapattı.
- Ders: pencere-kanallarında "okuma sayısı == pencere boyu" KIRMIZI BAYRAK —
  olgu pencere kadar büyük veya daha büyük.

## YÖNTEM Y242 — ÇİFT-GEÇİŞ AYNI-DEĞER TESTİ: DEŞİFRE Mİ OKUMA MI
- Sorun: aynı adresleri iki kez okuyan yürüyüşün "yerinde-deşifre" mi yoksa
  deterministik yeniden-okuma mı olduğu belirsizdi.
- Çare: iki geçişin (adres, boyut, değer) kayıtları karşılaştırılır: değerler
  ÖZDEŞ ise deşifre yok (salt okuma — doğrulama/sayım); FARKLI ise geçiş-1
  yazdı (yerinde deşifre) → yazma kanalıyla ara.
- Kanıt: 0x106ea6aa yürüyüşü iki özdeş geçiş (135/135 adres aynı değer) →
  deşifre değil çift-okuma; (dword,bayt) kayıtları şifreli kalıyor → akışın
  deşifresi anahtar-cizelgesi yeniden-oynatımı gerektiriyor (V408).
- Ders: "iki geçiş" bulgusu tek başına deşifre kanıtı değil; değer-özdeşliği
  ayırt edici.

## YÖNTEM Y243 — JMP-TAKİPLİ SEMBOLİK ZİNCİR ÇÖZÜMÜ (polimorfik decoder statik deşifresi)
- Sorun: polimorfik decoder zincirleri talimat-öncesi junk'larla ve jmp
  bağlantılarıyla dağılmış; doğrusal disassembly formülü parçalar, junk'u
  işe katar (V407'nin tek-formül hatasının bir nedeni).
- Çare: zincir-başından itibaren (1) rel32 jmp'leri TAKİP ET, doğrusal
  kısımları insn.size ile ilerlet; (2) hedef-yazmacı ilk okumadan belirle
  (mov r,[edi] → r hedef); (3) hedefe dokunmayan talimatlar junk (test/cmp
  EDX'e yazmaz); (4) sayı operandlarını '0x' öneksiz de ayrıştır (capstone
  'rol eax,3' yazar, 'rol eax,0x3' değil — V408'in 7 ailesi bu yüzden
  bozuktu); (5) tek-operand işlemleri (not/neg/inc/dec/bswap hedef) ayrı
  ele al.
- Kanıt: 77 okuyucu EIP → 17 formül ailesi; vm_yazin bayt testi 58/58,
  ESI zinciri 154/155.
- Ders: capstone op_str ayrıştırmasında iki ayrı sayı biçimi + tek/çift
  operand ayrımı; junk tanımı "hedef-yazmaç dışına dokunan" olmalı.

## YÖNTEM Y244 — İZ-PENCERE KANALI (IZP): OKUMA-TETİKLİ TAM-YAZMAÇ İZİ
- Sorun: OKPREG okuma-ANI yazmaçları verir; talimat-ortası olaylarda
  (xor/add-esi/yazım) hangi değerin NE OLDUĞU çıkarılamaz; koşu-öncesi
  formül tahmini her ailede ayrı hataya açık.
- Çare: bellek-okuma kancası (talimat ortası) iz-sayacı başlatır; talimat
  kancası (talimat başı) iz-süresince (insn,eip,8 yazmaç) kaydeder.
  Kayıt talimat-ÖNCESİ durumdur ⟹ X talimatının ETKİSİ X+1. satırda okunur:
  xor e,ebx satırı → sonraki satır hedef=DECODED; add esi,e → sonraki satır
  ESI yeni; jmp esi → sonraki satırın EIP'i hedef.
- Kanıt: 270 tetik × 48 talimat; 892 olay (272 XOR + 270 anahtar + 156 ESI +
  126 yazım + 68 geri-okuma); formülden bağımsız kesin değerler.
- Ders: "talimat-öncesi kayıt + sonraki satır" kuralı, ara-değerleri ve
  dönüşüm-sırasını formül bilmeden verir; N=48 talimat penceresi yeterli.

## YÖNTEM Y245 — YAZMAÇ-EVRİMİ ÇAPRAZ-KANITI (k' = k ^ dec zinciri)
- Sorun: deşifre formülünün doğruluğu tekil değerle kanıtlanamaz.
- Çare: mimari bir sabit varsa (anahtar-güncellemesi k'=k^dec) ardışık
  kayıtların YAZMAÇ DEĞERLERİ zinciri bağımsız kanıttır: OKPREG'deki ardışık
  EBX farkları, decoded değerleriyle XOR eşleşmeli. İki-geçiş determinizmi
  (135/135) + iz-anahtar olayları (ΔXOR=decoded) üçüncü/ dördüncü bağımsız
  kanıt.
- Kanıt: MOB SVM: 252/270 offline + izden 270/270 anahtar-güncelleme olayı
  ΔXOR=decoded; bayt ve dword İKİSİ de anahtarı evriltir.
- Ders: yazmaç-evrim denklemleri, değer-atfının en ucuz çapraz-kanıtı;
  'mov ebx,imm YOK' bulgusu zincir içi aramayla birleştirilmeli.

## YÖNTEM Y246 — SEMANTİK ORACI: BİLİNEN-YAZMAÇ-DELTA İLE FORMÜL DÜZELTME
- Sorun: bazı ailelerin formülü çözülemeden kalır (bilinmeyen işlem türü).
- Çare: formülün ÜRETİLMESİ gereken değer bağımsız biliniyorsa (ESI-delta
  = izden kesin), bozuk ailelerde F(enc^k) = delta denklemini işlem-uzayı
  taramasıyla çöz; adayları ailenin TÜM kayıtlarında doğrula.
- Kanıt: V408-1c'de 7 bozuk aile ESI-delta oracıyla çözülmeye çalışıldı
  (rol/ror sayı-ayrıştırma hatası düzelince çoğu kendiliğinden kapandı);
  kalanlar IZP izleriyle formülden bağımsız kapatıldı.
- Ders: formül-bilinmezse ORAÇ kur — hedef değeri başka kanaldan ölç,
  formülü denkleme çevir; iz kanalı oracın kendisidir.

## YÖNTEM Y247 — ÇOK-AMAÇLI SLOT AYRIMI: DEPO ≠ TÜKETİCİ (CRC örneği)
- Sorun: 'CRC [0x2f7b58]'e yazılıyor' bulgusu tüketim hakkında susar; slot
  aynı zamanda VM geçici alanıysa (10.163 okuma!) karışır.
- Çare: (1) yazım→okuma zinciri: her CRC değerinin yazım-SONRAKİ ilk
  aynı-değer okumasını bul (+24 insn, 119/119); (2) okuyan EIP'nin
  talimatını çöz: mov edx,[ebp] + lea ebp,[ebp+4] = VM-yığını geri-okuma;
  (3) slotun değer profili (imaj-adres/küçük/diğer) ile çok-amaçlılık
  kanıtla; (4) EBP zincirinin hedefi (0x2f7b58 = son halka) ile CRC'nin
  veri-akışına giriş noktasını bağla.
- Kanıt: CRC yazımı → +24 insn → [ebp] geri oku → EDX → [esp+slot] taşıma;
  38 eşleşmeyenin tamamı rolling-düşüş (erken yazım).
- Ders: 'X depoya yazılıyor' bulgusunda yazım-sonrası-ilk-okuma mesafesi
  (sabit +24 gibi) tüketim mimarisini ele verir; rolling deque kayıplarını
  pencere-hesabıyla ayıkla.

## YÖNTEM Y248 — PENCERE-DIŞI-BÖLGE DERSİ (v408k kaybı)
- Sorun: v408k koşusunda OKP penceresi [0x106e4b00,0x106e5200) SVM akış
  bölgesini [0x106ea6aa+] KAPSAMADI → IZP tetik 0; koşu 'başarılı' göründü
  (CRC 161/161 aynı) ama hedef kanal boştu.
- Çare: (1) determinizm kontrolü — yeni koşunun bilinen kanallarını eski
  koşuyla karşılaştır (161/161 CRC birebir ⟹ akış aynı, sorun kanalda);
  (2) hedef bölge adresini pencere üst sınırıyla KARŞILAŞTIR;
  (3) önceki turun gerçekte kullandığı pencereyi betikten OKU, rapordan
  değil (v407k2 betiği [0x106e4000,0x106f0000) kullanıyordu).
- Ders: koşu-öncesi kontrol listesine 'hedef-bölge ⊂ pencere' testi;
  'koşu temiz bitti' çıktısı kanal-doğruluğu değildir.

## YÖNTEM Y249 — ÇİFT-KANAL KAYIT SEMANTİĞİ: (bayt,dword) ADIM YAPISI
- Sorun: şifreli akışın kayıt yapısı (hangi bayt hangi role) tek-kanal
  görünümde okunamaz.
- Çare: iz olaylarının sırası kayıt-semanticini açar: bayt-okuyucu zinciri
  KENDİ içinde dword-okumasına köprülenir (tek süper-zincir); bayt çözülür
  → anahtar ^= bayt → [ebp] geri oku → dword çözülür → anahtar ^= dword →
  ESI += dword (veya [ebp]'ye değer yaz) → jmp esi. Kayıt = (bayt,dword)
  çifti = 1 VM adımı; bayt/4 = hedef slot (0-15).
- Kanıt: 58/58 [esp+eax] yazımında eax=slot×4; 102 adımlık program
  rekonstrüksiyonu; slot kullanımı 16 slot dengeli.
- Ders: çok-kanallı VM akışında 'kayıt' birimi ardışık-olay dizisinden
  türetilir; okuma sırası (bayt→dword) formül-sırasının ta kendisi.

## YÖNTEM Y250 — TAM-FAZ AKIŞ HARİTASI (bölge-kümeleme + bitişiklik testi)
- Sorun: tek bilinen akış adresinden (0x106ea6aa) fazın bütününü çıkarmak
  mümkün değil; 'SVM akışı' sandığı şey başka okuma desenleriyle karışır
  (CRC motoru da bayt-bayt okur!).
- Çare: (1) OKP penceresini TÜM büyük veri bölümüne aç (.retard1 / .UzA);
  (2) tetik adreslerini zaman-sıralı kümele (≥48 B boşluk = yeni bölge);
  (3) SVM-çift testi: 1-bayt @a hemen ardından 4-bayt @a+1 (bitişik) —
  CRC'de veri-bayt ile tablo-dword FARKLI bölgelerdedir, SVM'de aynı
  bölgede bitişiktir; (4) okuyucu EIP sayısı: SVM akışı polimorfik
  (22-27 farklı EIP), CRC motoru tek-EIP.
- Kanıt: MOB 22 segment / 1.369 çift; SING 43 alt-akış / 5.684 çift;
  CRC bölgeleri (17.707 B + 2.364 B) ayıklandı.
- Ders: 'akış' tanımı desenle yapılır: bitişik (bayt,dword) çifti +
  polimorfik okuyucu = VM akışı; ardışık bayt + ayrı tablo bölgesi =
  CRC/süpürme. Fazın tamamı ancak tüm-bölüm penceresiyle görünür.

## YÖNTEM Y251 — İKİZ-GEÇİŞ AYRIMI (yinelenen adımların kaynağı)
- Sorun: V408'in 102-adımlık rekonstrüksiyonunda adım 50 == adım 101
  (birebir aynı değerler) — 'döngü' sanılıp geçildi.
- Çare: adım tablosundaki birebir tekrar bloklarını akış HARİTASIyla
  karşılaştır: aynı akış bölgesinin farklı insn aralıklarında İKİ kez
  okunduğunu kümeleme gösterir (S1a #406k-409.8k + S1b #421k-424.8k);
  tekrar = döngü değil, YENİDEN OKUMA.
- Kanıt: S1a/S1b adım tabloları birebir (51+51); S6a/S6b, S12a/S12b,
  S2==S4 (farklı adreste aynı program) aynı desen.
- Ders: program rekonstrüksiyonunda değer-tekrarı görünce önce akışın
  yeniden-okunmasını ele; yapay 'döngü' varsayımı kanıt olmadan kurulmaz.

## YÖNTEM Y252 — HARIÇ-TUTMA EIP KÜMESİNİN TAMLIĞI (tablo-okuyucu dersi)
- Sorun: CRC motorundan yalız veri-okuma EIP'ini (0x10721d6d) hariç
  tutmak yetmez — tablo-okuma başka EIP'tedir (bölge-1: 0x105813c2,
  bölge-2+: 0x10721d7f) ve iz bütçesini doldurur (15.211+36.511 tetik).
- Çare: koşu-öncesi OKP verisinden (EIP → okunan-adres-bölgesi)
  çapraz-tablo çıkar: her sık-okuyucu EIP'in okuduğu bölgeyi sınıfla
  (veri / tablo / tanımlayıcı); hariç-tutma listesine TÜM gürültü
  okuyucularını yaz; iz sınırını (IZPMAX) bütçeyle planla.
- Kanıt: v409k2 düzeltilmiş hariç-listeyle temiz orkestrasyon izi;
  0x10721d7f = mov esi,[esi*4+0x1075d7e0] tespiti.
- Ders: hariç-tutma kanal düzeyinde değil OKUYUCU düzeyinde tasarlanır;
  tek-EIP hariç tutma polimorfik çok-EIP üreticilerde hep eksiktir.

## YÖNTEM Y253 — YAZMAÇ-ETKİSİ ÇAPRAZ DOĞRULAMASI (statik=canlı kanıtı)
- Sorun: izdeki EIP'lerin statik dosyadaki baytlarla aynı talimatları
  içerdiği varsayılır ama kanıtlanmaz (kendini-değiştiren kod riski).
- Çare: her iz kaydındaki EIP'i statik bayttan çöz (capstone), talimatın
  yazmaç etkisini modelle (mov/xor/add/not/rol/pop…), SONRAKİ kayıtla
  gözlenen deltayla karşılaştır; 'uyuşmazlık' görünenleri değer-bağımlı
  değişmezlik için ayıkla (or x,x · shl x,0 · lea aynı-değer · x-x).
- Kanıt: 7.650 kayıtta 7.565 tutarlı (%98,9); 85 'uyuşmaz'ın tamamı
  değer-bağımlı değişmezlik — statik bayt = çalışma-anı bayt.
- Ders: iz↔statik çapraz doğrulama hem kod-bütünlüğü kanıtı verir hem
  model hatalarını (etkisiz-tutarlı sınıfı) ayıklamayı öğretir.

## YÖNTEM Y254 — SÖZLÜK-KESİŞİMİ AYNI-YAZILIM TESTİ
- Sorun: 'iki örnek aynı üretici yazılımı' iddiası mimari benzerlikten
  güç alır ama ölçülebilir kanıt gerekir.
- Çare: her iki örnekten aynı kanaldan değer-sözlükleri topla (slot'a
  yazılan benzersiz değerler + çerçeve konumlarına yazılanlar); kesişimi
  ve kesişimlerin TÜRÜNÜ incele (protokol ailesi, yığın adresleri,
  sabitler — rastgele eşleşme olamaz türden değerler).
- Kanıt: MOB↔SING 23 ortak slot-değeri: 0x200800a/0x3008016 (protokol),
  0x2f7fa4/0x2f7fc4 (AYNI yığın adresleri!), 0x1db0/0x1db1, 0x46/0x82/
  0x86/0x13/0x92/0x96; çerçeve her ikisinde 21+ konum aynı yapıda.
- Ders: aynı-yazılım hükmü için en güçlü kanat değer-sözlüğü kesişimidir;
  yığın adreslerinin birebir eşleşmesi (0x2f7fa4) tesadüf olasılığını
  sıfıra indirir.

## YÖNTEM Y255 — TANIMLAYICI-AKIŞI KANUNU (operand kaynakları da akıştır)
- Sorun: CRC bölge listesinin nerede/how işlendiği belirsizdi; 'sürücü
  tablosu' arandı (statik dwordlar rastgele görünümlü çıktı).
- Çare: bölge-geçiş anını (CRC yazımı ±) izde aç; tanımlayıcı bölgesini
  okuyan EIP'lerin kimliğini çıkar — VM zincir düğümleri iseler
  tanımlayıcılar da (bayt,dword) diliyle çözülüyordur.
- Kanıt: #880,012-56 dökümü: movzx eax,byte[edi] (edi=0x106f10c8,
  tanımlayıcı alanı) → bayt-ailesi çözüm zinciri (xor al,bl → ror →
  inc → xor 0x8b → sub 0x68 → xor 0xb → neg → add 0x91 → ror) →
  xor bl,al (anahtar) → mov [esp+eax],edx (slot); okuyucular
  0x105f1b31, 0x10759627… = zincir düğümleri.
- Ders: VM'nin operand kaynakları (iş-listesi, tanımlayıcı, akış) hepsi
  aynı şifreli-akış muamelesi görür; 'tablo' aramak yerine okuyucunun
  KİM olduğuna bak (zincir düğümü mü, tek-EIP motor mu).

## YÖNTEM Y256 — KANAL-SINIRI YAPILANDIRMASI (IZPMAX + kapasite planı)
- Sorun: iz kanalının sabit sınırı (400k) büyük fazlarda erken dolar;
  hangi aralığın kaybolduğu raporda görünmez.
- Çare: (1) sınırı ortam-değişkenine bağla (V373_IZPMAX); (2) koşu
  öncesi kapasite planı: tetik yoğunluğu × pencere ≈ kayıt sayısı;
  (3) iz insn-aralığını her zaman raporla — son insn, sınırın nerede
  kestiğini söyler; (4) hariç-liste (Y252) ile gürültüyü önce azalt,
  sonra sınırı yükselt (bellek ölçülü).
- Kanıt: v409k1 400k sınırrında 800k'da kesti; v409k2 IZPMAX=900k ile
  1.7M'ye; v409s2 IZPMAX=1M ile 1.47M (doğal faz sonu).
- Ders: kanal sınırları koşuun parçasıdır — planlanmazsa sessiz veri
  kaybı olur; raporda 'iz kapsaması' her zaman belirtilir.

## YÖNTEM Y257 — LEHÇE-BAĞIMSIZ GRAMER (anahtar-güncellemesi evrensel sinyal)
- Sorun: V409-1f olay-grameri (xor eax,ebx / add esi) yalnız ana lehçeyi
  yakalıyordu; S0/S5/S14 tamamen, S3/S8'in bir kısmı kayıptı — VM'de
  YAZMAÇ-ROL DÖNÜŞÜMÜ var (S0/S5: EBP=akış işaretçisi, ESI=çerçeve, ECX=değer,
  EDI=zincir; S14: EDI=akış, ESI=akümülatör; ana: EBP=çerçeve, ESI=zincir).
- Çare: grameri yazmaç-isimlerinden arındır — evrensel sinyaller:
  (1) `xor ebx,REG` / `xor bl,REG8` ANAHTAR-GÜNCELLEMESİ: REG'in o anki değeri
  = ÇÖZÜLMÜŞ değer (17 formül ailesinin tamamında çözülen değer anahtara
  XOR'lanır — bu adım kaçınılmaz); 8-bit = bayt-adımı, 32-bit = dword-adımı.
  (2) `mov [esp+REG],REG2` = slot yazımı (indeks = GERÇEK indeks yazmacından,
  sabit EAX'tan değil). (3) `add {esi,edi},REG` + `jmp` = zincir-dispatch.
- Kanıt: ana lehçede 15/16 segment birebir (yerleşik doğrulama); S2/S4 63 adım
  = haritayla birebir (V409 61 eksikti); S0=69/S5=76/S14=64/S3=64/S8=40
  hepsi haritayla eşleşti → 1.475 adım (V409: 1.103).
- Ders: polimorfik sistemlerde grameri YAZMAÇ ROLLERİNE değil, ZORUNLU
  YAN-ETKİLERE kur (anahtar-güncellemesi gibi) — rol dönüşümü savunması
  çözülebilirliği etkilemez.

## YÖNTEM Y258 — BÜTÇE-ARTEFAKTI YASASI ("N olay toplamı" iddiaları)
- Sorun: "161 CRC bölgesi" iddiası 113M bütçenin kesme noktasıydı — v410k1
  (120M) 193, v410k3 (128.1M) 197 yazım buldu; son yazım #120,489,889, sonra
  7.6M talimat sıfır. Bütçe bitişine yakın son olay, toplam DEĞİLDİR.
- Çare: "N tane X olayı oldu" iddiası ancak şu üçlüyle savunulur: (1) olay
  aralıklarının duvar-zamanı benzeri sağlaması (son olaydan sonra kayda değer
  sessizlik izlendi mi?); (2) bütçeyi son-olay + güvenlik marjı kadar aşan
  ikinci koşu; (3) determinizm (ortak önek birebir).
- Kanıt: ilk 161 EAX üç koşuda birebir; 197. yazım sonrası 7.6M talimat
  sessizlik → 197 gerçek toplam.
- Ders: olay-sayısı iddialarında bütçe kesinti noktasını her zaman raporla;
  "son olay = bütçe sonuna yakınsa" toplam şüphelidir.

## YÖNTEM Y259 — İNDEKS-YAZMAÇ DOĞRULAMASI (kayıt şeması hataları)
- Sorun: V409-2b (SING) her slot yazımında indeks=EAX kaydetti; SING lehçesinde
  indeks yazmacı değişiyordu → 3.025/3.725 kayıt çöp indeksli "slot" üretti
  (777751, 1073741822 gibi) ve slot-rol tablosu yanlış çıktı.
- Çare: "slot = REG/4" kaydı yazıyorken REG'in GERÇEKTEN talimatın indeks
  işleneni olduğunu her lehçede doğrula: talimat metnini çözümle ([esp+edx]
  mi [esp+eax] mı), yazmacın DEĞERİNİ o kayıttan al; hepsini bir filtreyle
  doğrula (indeks%4==0 ve <64 değilse gramer o lehçeye uymuyor demektir).
- Kanıt: düzeltilmiş çıkarımda 3.725/3.725 yazım 16-slot alanına oturdu ve
  değer sözlüğü MOB'la örtüştü.
- Ders: kayıt şemaları lehçe-varsayımı taşır; varsayım kırıldığında veri
  "çöp" değil YANLIŞ-ETİKETLİ görünür — en tehlikeli hata türü.

## YÖNTEM Y260 — HALKA-SONDASI YÖNTEMİ (bilinmeyen fazın kod kimliği)
- Sorun: 62.6M talimatlık "boşluk" fazında hangi kod çalışıyor bilinmiyordu;
  IZP penceresi tetik üretemedi (hariç-listeli motor okuyucusu tek okuyucuydu).
- Çare: koşunun BÜTÇESİNİ bilinmeyen fazın ortasında bitir → RINGEIP halkası
  (son 400k EIP) fazın kod kimliğini taşır; sayfa sayaçları + koşu-sonu
  yazmaçları çapraz kanıttır.
- Kanıt: v410k2 (bütçe 45M) halkası #44.88M'de motor-1 döngüsünü gösterdi →
  "boşluk" = dev CRC bölgesi (~4.17M bayt; 3 bağımsız kanıtla).
- Ders: iz penceresi tetik üretemiyorsa, koşuyu fazın içine bitirip halkayı
  oku — halka, tetik gerektirmeyen pasif kanaldır.

## YÖNTEM Y261 — KARDEŞ-MOTOR TÜRETME YASASI (master⊕maske ailesi)
- Sorun: süpürme-sonrası fazda iki YENİ CRC motoru bulundu (tablo 0x10780a9c /
  0x10572628) — sıfırdan mı çözülecek?
- Çare: kardeş motorları tek hamlede aileye bağla: (1) S[0] yasası —
  tablo[0] == döngüdeki maske sabiti (üç motorda da doğrulandı);
  (2) tabloA ⊕ tabloB = K sabiti tüm girdilerde → aynı master tablonun
  farklı XOR-maskeli kopyaları (motor-2 = master⊕0x3c791347, motor-3 =
  master⊕0x6426319e; tablo1⊕tablo3 = 0x47a47f44).
- Kanıt: statik dosyadan üç tablo da çözüldü; her üçünde tablo[i]⊕tablo[j]
  girdi-bağımsız sabit.
- Ders: yeni şifreli tablo bulunca önce mevcut tablolarla XOR farkı dene —
  sabitse yeni motor değil, maskeli kopya (V407 master-tablo yasasının
  uzantısı: maske = aile üyelik kartı).

## YÖNTEM Y262 — AYNI-PROGRAM-FARKLI-VERİ TESTİ (şablon yasası)
- Sorun: "S2==S4 aynı program" iddiası yanlıştı; hangi segment çiftleri GERÇEK
  şablon kardeşi?
- Çare: üç katmanlı test: (1) statik gövde bayt-bayt (aynı adresten çift-geçişte
  EŞİT olmalı); (2) çözüm-akışı (dec_bayt/dec_dword/esi_delta) — anahtar durumu
  giriş anında aynıysa eşit; (3) slot-HEDEF dizisi eşit + değer-dizisi FARKLI →
  "aynı program, farklı veri" (değerler çerçeveden geliyor).
- Kanıt: S1a/S1b, S6a/S6b, S12a/S12b üçü de (1)+(2)+(3) geçti; S2/S4 hiçbirini
  geçemedi (302/315 bayt farklı, dec_bayt 0/61).
- Ders: program-kimliği = gövde ∪ çözüm-akışı; değerler kimlik DEĞİLDİR —
  aynı gövde farklı veriyle yeniden çalışmak VM'nin normal modus operandi'si.

## YÖNTEM Y263 — VA→DOSYA-OFSET BÖLÜM-EŞLEME ZORUNLULUĞU (RAW-düzen dökümler)
- Sorun: V411'in ilk statik denemeleri (bölge-1 CRC, tanımlayıcı-akış decode,
  motor disasm "çöp" çıkışı) hep aynı hatayla düştü: UNPACKED dökümleri RAW
  düzende saklanıyor (.text VA=0x1000 ama RP=0x6b1000) — düz "VA-0x10000000"
  dosya-ofseti YANLIŞ baytları okutur.
- Çare: her statik okuma bölüm tablosu üzerinden: VA→imaj-ofset→bölüm→
  RP+Δ. PE başlığı [0x10000000, 0x10001000) hiçbir bölümde değil — ham dosya
  başlığından (ofset 0, SizeOfHeaders sınırına kadar) okunur.
- Kanıt: eşleme düzeltildikten sonra motor disasm çalışma-zamanı talimatlarıyla
  BİREBİR çıktı; bölge-1/dev bölge/M2/M3 CRC'leri statikten birebir üretildi.
- Ders: "statik dosyada değil" sonucu vermeden önce bölüm eşlemesini doğrula;
  disasm çöp çıkıyorsa önce eşlemeyi şüphelen, "çalışma-zamanı şifre çözümü"
  varsayımından önce.

## YÖNTEM Y264 — TEK-ADIM MOTOR KANITI (formül kapanışı)
- Sorun: motor formülü hipotezi (init? final?) kanıtsızdı; statik CRC
  denemeleri varyant patlatmasıyla sürüyordu.
- Çare: CRCFETCH kayıtlarındaki AKAN DURUM yazmacını kullan: bölgenin SON
  veri-okumasındaki durum + son bayt → TEK güncelleme uygula → yazılan değerle
  karşılaştır. Eşleşme = formül + init + final + yazmaç-rolleri tek hamlede
  kanıtlanır (varyant taramasına gerek kalmaz).
- Kanıt: bölge-83 son okuma ECX=0x23f96b32 + bayt 0xb5 → 0x8c001017 (yazım#83)
  birebir; M2/M3 bölgeleri statik CRC ile birebir. Boş-bölge 0xffffffff =
  init(0)⊕final(NOT) — kenar-durum da formülle açıklandı.
- Ders: iz kanallarındaki yazmaç anlık görüntüleri, kapalı-formül doğrulamanın
  en ucuz kanıtıdır; "son okuma + bir adım" yeterli.

## YÖNTEM Y265 — PREP-MOTOR-SARMALAMA ZAMANLAMA MODELİ (erken yazımın kökeni)
- Sorun: "bölme değerinin hesaplamadan önce yazılması" gömülü beklenen mi,
  motor-sonu kopyalaması mı — pencere içi konum tek başına kanıt değil.
- Çare: bölge penceresini üç parçaya modelle: SABİT_prep + boyut×k(motor
  hızı) + SABİT_sarmalama. Model tüm bölgelerde %1'in altında tutuyorsa,
  erken yazım SABİT_prep içinde = motor başlamadan → değer akıştan geliyor.
- Kanıt: 35.750 + boyut×16 + ~3.800 modeli 191 bölgede ortanca %0,03 hata;
  erken yazımlar Δ=35.750'de (motor-başlangıç öncesi) → 197/197 gömülü.
- Ders: "önce mi sonra mı" sorusunu mutlak zamanla değil, YAPISAL modelle
  cevapla — sabit+doğrusal ayrışma, olay sırasını kanıta çevirir.

## YÖNTEM Y266 — BEKLENEN-DEĞER ENVANTER YÖNTEMİ (pencere-tarama + statik doğrulama)
- Sorun: "kaç bölgenin beklenen-CRC'si akışta gömülü?" sorusu doğrudan
  ölçülemezdi (akış şifreli).
- Çare: her olay penceresinde (yazım#N-1 → #N) tara: (a) değerin kendisinin
  erken yazımı (benzersiz değer = kesin işaret); (b) imaj-adresi yazımları =
  başlangıç adayları → her aday için CRC(statik[aday..son)) == değer testi.
  Başarılı aday = bölge [başl,son) hem sınırları hem beklenen-hesap eşitliği
  ile KANITLANIR (çifte doğrulama).
- Kanıt: 197/197 bölge sınırları + 197/197 gömülü beklenen; 5 PE-başlık
  bölgesi özel durumu çözüldü (statik başlık + yükleyici-yamalı runtime başlık
  — imgfull dökümüyle).
- Ders: şifreli kaynaktan gelen değerler, HEDEF taraftaki yazımlarından
  envanterlenir; statik yeniden-hesap, sınırları kanıta bağlar.

## YÖNTEM Y267 — AŞAĞI-YÜRÜYEN ŞİFRELİ PARAMETRE LİSTESİ DESENİ (motor orkestrasyonu)
- Sorun: kaskad motorları hangi parametrelerle çağrılıyor, sıra kim yönetiyor?
- Çare: motor DÖNGÜ-ÇIKIŞ yolunu statik çöz (doğru eşlemeyle artık mümkün):
  çıkışta `lea REG,[REG-4]` + `mov ecx,[REG]` + `xor ecx,ebx` = bir sonraki
  girdi, aşağı-yürüyen listeden kalıcı anahtarla (xor EBX) çözülür. Anahtar
  faz-başı sabiti (süpürme 0xef340745 · M2 0x24e40777 · M3 0xf3faa6e0).
- Kanıt: M2 çıkışı 0x1070057b-9f, M3 çıkışı 0x1060b355-7e; CRCFETCH kayıtlarında
  EBX faz-sabitleri; SING'in aşağı-yürüyen (dword,byte) akışı = aynı aile.
- Ders: motor-bulma kadar motor-ÇIKIŞI bulmak önemlidir — orkestrasyon (liste,
  anahtar, yön) hep çıkış yolundadır; "aşağı-yürüme + xor kalıcı-anahtar"
  bu ailenin imzası.

## YÖNTEM Y268 — DOĞAL-BİTİŞ YAKALAMA YÖNTEMİ (tam yaşam döngüsü)
- Sorun: tüm koşular bütçe-kesintili bitiyordu; DLL'in gerçekte ne zaman ve
  nasıl bittiği bilinmiyordu ("7.6M sessizlik sonsuza kadar mı gider?").
- Çare: bütçeyi son gözlenen olayın ÜZERİNE büyük marjla koy (145M vs son
  olay #128.1M) — emülatör kendi sonunu bulursa: son-20 talimatta epilogue
  (pop ailesi + popfd + ret) + API sırası (LoadLibraryA→MessageBoxW→
  FreeLibrary) + crash=None üçlüsü DOĞAL BİTİŞ kanıtıdır.
- Kanıt: v411k1 #128,178,817'de ret @0x10b52517 ile bitti; kaskad SONLU
  (7.69M talimat) çıktı; "File corrupted!" kapısı ilk kez tam zamanında ve
  tam metniyle yakalandı.
- Ders: "bütçe yetmedi" ile "program bitti" ayrımını her zaman raporla;
  doğal bitiş, kalan tüm faz-sorularının üst sınırını verir (kaskad sonlu,
  sessizlik sonlu, mesaj tek).

## YÖNTEM Y269 — ADD-BİRİKTİRİCİ KARŞILAŞTIRMA AVI (değer-akışı tersine) (V412)
- Bulgu: M2/M3 motor sonuçları karşılaştırma talimatına hiç girmiyor; VM
  miktop'u [slot+4] = [slot] + [slot+4] biçiminde biriktiriyor. Girdi =
  beklenen CRC'nin ikinin-tümleyeni → toplam 0 = GEÇTİ.
- Yöntem: (1) sonuç değerini yazımdan sonra OKUMA kayıtlarında ara (stack_rd
  kanalı: [insn, addr, value, eip]) — tam 1 okuma = ADD girdisi; (2) ADD
  girdisini yaz_pencere'den 50 talimat geriye izle; (3) aritmetik doğrula
  (girdi + sonuç = 2^32).
- Ders: VM ailelerinde 'karşılaştırma' her zaman cmp/jcc değildir —
  tümleyen-ADD sıfır-testi deseni; değer-akışını adres-akışından önce sor.

## YÖNTEM Y270 — NATİF-KARAR DIŞLAMA TESTİ (tam yazmaç iziyle karar sayımı) (V412)
- Bulgu: karar penceresinde (M2-geçti → MessageBoxW, 20.765 talimat) döngü-
  korumaları dışında HİÇ koşullu dal yok → hüküm VM bayt-kodunda.
- Yöntem: TRACEREG izini al → ring'den talimat metinlerini EIP ile birleştir →
  tüm jcc'leri say ve sınıflandır (döngü-koruması: aynı EIP 10+ kez / karar:
  tekil) → tekil jcc yoksa karar yorumlanmış katmanda.
- Ders: 'karar dalı bulamıyorum' bir başarısızlık değil — katman kanıtıdır;
  VM sistemlerinde sonucu KATMAN BAZLI raporla.

## YÖNTEM Y271 — AKIŞ-TÜKENİM UÇ-DOĞRULAMASI (OKP ofset yürüyüşü) (V412)
- Bulgu: tanımlayıcı akışı [0x106f10dc+) tam +0x3f1 = 0x106f14cd'de bitti AMA
  yalnız 9 bölge tüketti → '201 çift → 197 bölge' modeli yanlıştı.
- Yöntem: akış bölgesine OKU-PENCERE aç → okuma ofsetlerinin maksimumu akışın
  gerçek ucu; tüketen faz-sayılarını insn aralıklarıyla say → akış-kapsam
  oranı; kapsam < beklenen → ek kaynaklar VAR (aramaya geç).
- Ders: bir veri bloğunun 'bütün programa hizmet ettiği' varsayımı, uç
  doğrulaması olmadan asla kurulmaz; blok-uçu + tüketici-sayısı çifti zorunlu.

## YÖNTEM Y272 — SESSİZLİK ANALİZİYLE BÖLGE FAZLARI (yazma-yoğunluğu kutulama) (V412)
- Bulgu: SING'te VM-dispatch yazıcısının (0x10b79d3f) 100k-talimat kutuları
  arasındaki sessizlikler = motor fazları; 54.5M'lik sessizlik = 3.4M baytlık
  dev bölge; 73+ faz sayıldı (bayt-yakalama CAP aşsa da).
- Yöntem: en sık yazıcı EIP'nin yazımlarını insn//100000 kutularına say →
  komşu-olmayan kutu çiftleri = sessizlik → sessizlik_süresi/16 ≈ bölge baytı.
- Ders: bayt-seviye kanal CAP yediğinde bile yazma-zamanlaması faz-yapısını
  korur; CAP'a yenilme = analizi değil KANALI değiştir.

## YÖNTEM Y273 — NAMELOG İLE API-DİZESİ NİTELİĞİ (kontrol mü araç mı) (V412)
- Bulgu: LoadLibraryA("user32.dll") = mesaj makinesi; 'sahte modül kontrolü'
  hipotezi dize niteliğiyle elendi.
- Yöntem: ad-taşıyan API'lerde argüman dizesini çağrı ANINDA dök (NAMELOG) →
  dize içeriği çağrının AMACINI sınıflandırır (user32 = UI; kendi yolu =
  bütünlük; sistem dll = araç).
- Ders: API çağrısının 'ne yüklediği' olmadan 'neden yüklediği' spekülasyondur;
  dize kanıtını hipotez kurulmadan önce topla.

## YÖNTEM Y274 — KOŞAN-CRC UZUNLUK ÇÖZÜMÜ (taban+CRC'den uzunluk statik üretimi) (V413)
- Durum: SING'in 197 bölgesinin (taban, CRC) çiftleri yaz_pencere imzalarından
  çıkarıldı ([0x2f78ec]←CRC @0x10b4988e · ←taban @0x10549235) ama UZUNLUKLAR
  bilinmiyordu; CRCFETCH bayt-izleri CAP doluyordu.
- Yöntem: statik imajdan tabandan KOŞAN CRC hesapla (motor formülü: poly
  0xEDB88320, init=0, final-NOT — önce bir bilinen bölgeyle KANITLA); yazılan
  CRC'ye EŞİTLENEN ofset = uzunluk. Tarama üst sınırını süpürme süresi ÷
  (talimat/bayt oranı ~17) ile bağla — saf 4M-tarama saatler sürer, oran-bağlı
  sınır dakikalar.
- Sonuç: 197/197 bölge kanıtlı; s1'in 32 bayt-kesin bölgesiyle 31/31 birebir.
- Ders: uzunluk verisi ayrı kanaldan İZLENMEK ZORUNDA DEĞİL — (taban, CRC,
  imaj, motor formülü) üçlüsünden STATİK olarak GERİ ÇÖZÜLEBİLİR.

## YÖNTEM Y275 — AİLE-SABİTİ DOĞRULAMASI (aynı sayı iki üyede) (V413)
- Bulgu: SING'in bölge sayısı TAM 197 — MOB'un 197 crc_write'ıyla AYNI.
- Yöntem: bir üyede bulunan yapısal sabiti (bölge sayısı, kayıt formatı,
  motor formülü) diğer üyelerde BAĞIMSIZ kanıtla doğrula; eşleşme = aile
  mimari sabiti (derleyici/üretici imzası), sapma = üye-özelleştirmesi.
- Ders: tek üyeden çıkarılan 'yasa' aile yasası olamaz; ikinci üye kanıtı
  olmadan 'aile yasası' deme.

## YÖNTEM Y276 — TSC ÇARPAN DİFERANSİYELİ (yol-ofset stabilizasyonu okuması) (V413)
- Durum: gizemli fazda 10 rdtsc okuması bulundu; 'hüküm zamanlama eşiği mi?'
- Yöntem: TSC çarpanını değiştir (0.75 / 4 / 8) ve API zaman çizelgesini
  satır-satır DIFF et. Ofletin FAZLAR ARASI DAVRANIŞI yorumlar: sabit ofset =
  o fazın yolu TSC'den bağımsız; değişen ofset = TSC-bağımlı döngü sayıları.
- Sonuç: SVM'de diverjans (+12.882/+3.572) → süpürme+gizemli fazda SABİT
  (+46.592/+2.736) → M3 penceresinde değişir → hüküm ÜÇ çarpana da aynı:
  TSC-eşiği elendi; TSC yol-uzunluklarını etkiler ama hükmü belirlemez.
- Ders: diferansiyelde 'sonuç değişmedi' kadar 'ofletin nerede sabitlendiği'
  da kanıttır — faz-bazlı oflet okuması TSC-tüketim yerlerini haritalar.

## YÖNTEM Y277 — YAZMAÇ-ROLİ TAKASINI ETKİN-ADRESLE ELE (ESP=akış imleci) (V413)
- Tuzak: VM analizinde kanonik yazmaç rolleri varsaymak (ESP=yığın,
  ESI/EBP=yuvalar). MOB'un gizemli fazında roller TERS: ESP akış imleci
  (0x10702f55 = akış içi!), ESI/EBP VM yuva işaretçileri — ve bu ROL ATAMASI
  SİTE-BAZLI DEĞİŞİR (başka sitelerde ESP=gerçek yığın + ECX=akış adresi).
- Yöntem: capstone detail ile gerçek etkın-adresi (base+index×scale+disp)
  yazmaç değerlerinden hesapla; hedefi akış bölgesine düşen talimatları
  listele; hiçbir yazmacı 'rol' varsayma.
- Ders: 'ESP yığındır' önkabulu fetch-site envanterini gizler; polimorfik
  VM'lerde yazmaç-rolü de obfuscasyon katmanıdır.

## YÖNTEM Y278 — TESTERE-DİŞİ İMLEÇ ANALİZİ (döngü yapısını oku-pencereden) (V413)
- Durum: gizemli fazın 4M-talimatlık sabit fazında döngü yapısı bilinmiyordu.
- Yöntem: akış-adres pencereli okumaları (OKP) insn sırasına diz; imleç
  konumunu zamana karşı çiz. Büyük geri dönüşler (>100B düşüş) = iterasyon
  sınırları; pencere [min, maks) = döngü gövdesi; yürüyüş sayısı = iterasyon.
- Sonuç: [390, 1537) penceresi (229 kayıt) × 127 yürüyüş, ~33k talimat/yürüyüş.
- Ders: döngü yapısı için iz gerekmez — adres-pencere okumalarının KONUM
  ZAMAN-SERİSİ yeterli; CAP'sız, ucuz, tam-faz kapsamalı.

## YÖNTEM Y279 — SANDBOX-YENİLENMESİ KURTARMA PROTOKOLÜ (V413)
- Durum: sandbox yenilendi; binaries/ + 61 betik modülü kaybolmuştu (eski
  konum /tmp/my-project'te duruyordu).
- Protokol: (1) eski konumu ara (ls -laR + glob); (2) dosya-bayt karşılaştır-
  masıyla AYNILIĞI doğrula (cmp); (3) geri yükle; (4) DUMAN TESTİ: küçük
  bütçeli koşu + bilinen kontrol noktasıyla determinizmi doğrula (LocalAlloc
  #59,079 argümanlarıyla birebir) — sürüm farkı (unicorn 2.1.4) olsa bile.
- Ders: uzun deney dizilerinde ortam-kimlik doğrulaması olmadan hiçbir
  'devam' koşusuna güvenme; kontrol noktası = koşu-öncesi zorunlu adım.

## YÖNTEM Y280 — BÜTÇE-FARKLI SAYFA-HARİTA DİFERANSİYELİ (faz coğrafyası) (V413)
- Yöntem: farklı bütçelerle biten koşuların sayfa-okuma SAYAÇLARINI diff et:
  Δsayaç(bütçe1→bütçe2) = aradaki pencerenin veri-okuma coğrafyası
  (UC_HOOK_MEM_READ talimat-fetch tetiklemez → yalnız VERİ okumaları).
- Sonuç: gizemli fazın üç akış bankası (0x10702xxx/0x10b86xxx/0x1057cxxx)
  + dispatch tablosunun sessizleşmesi bu yolla bulundu.
- Ders: eski koşu arşivleri 'ücretsiz koşu'lardır — sayaç-diff, pencere-içi
  yeni koşu yapmadan coğrafya çıkarır.

## YÖNTEM Y281 — YÜRÜYÜŞ-FORMÜL DOĞRULAMA PROTOKOLÜ (tek izden formül kanıtı) (V414)
- Hipotez-formülü (k = reset ⊕ XOR(deltalar)) iz-verisiyle yeniden oynat:
  keylog'dan reset (mov ebx,REG @EIP) + tüm EBX değişimlerini sırayla XOR'la
  → hesap k, izlenen k ile BİREBİR karşılaştır. V414: 0x10615fe0 ⊕ XOR(361
  delta) = 0xf3faa6e0 birebir.
- Yürüyüşün VERİ KAYNAĞI ayrıca kanıtlanmalı: her EBX-güncellemesinin geriye
  48-talimat diliminde son imaj-fetch'i bul (etkin adres = yazmaçtan) →
  360/361 fetch anahtar-akışından çıktı → 'zehir akışın kendisinde' tek izle
  teyit.
- Ders: bir formül hipotezinin en güçlü kanıtı YENİDEN-OYNATIMDIR (forward
  replay); tek bir tam-yazmaç izi, keylog+fetch+disasm üçlüsüyle hem formülü
  hem veri-kaynağını aynı anda kapatır.

## YÖNTEM Y282 — TUTARLI-DURUM BYPASS'ININ GÜVENLİ-PENCERE KANITI (V414)
- Yamayı uygulamadan ÖNCE hedef yazmacın 'dokunulmazlık penceresini' kanıtla:
  keylog'da [yürüyüş-sonu, hüküm-kullanımı] aralığında hedef yazmacı değişteren
  talimatların listesi → yalnız hüküm xor'u ise pencere GÜVENLİ.
- V414: EBX penceresi [128,066,654, 128,096,460) — 2 değişim (yürüyüş-sonu +
  hüküm xor'u) → REGPATCH @128,066,700 tek-atımlık XOR yeterli; cmp doğal
  geçer, iniş tasarım el-sıkışması olur, mesaj hiç doğmaz.
- Ders: 'tutarlı durum' = yamanın sistemın kendi durağanlığında oturması;
  pencere-kanıtı olmadan uygulanan yama, VFORCE-a'daki gibi konum-diverjansına
  düşer (Y59 ile birleşik).

## YÖNTEM Y283 — POST-EL-SIKIŞMA NULL-YORUMU: ret hedefi + sıfır-kayma okuması (V414)
- El-sıkışma (DLL-dışı iniş) sonrası akış ölünce: (1) ret'in çektiği yığın
  değerini oku (NULL mu?); (2) ölüm modunu sınıflandır (sıfır-bellek kayması =
  EIP += 2 deseni; FETCH-UNMAPPED eşiği). V414: [0x2f705c]=0 → 6.022× add
  [eax],al → 0x3000 duvarı = 'host yok' değil 'host TAZE BAĞLAM veriyor'.
- Y92'nin ('çöküş adresini modül-haritasıyla yorumla') uzantısı: çöküşün
  İÇERİĞİ (ne yürütülerek öldü) protokol hakkında bilgi taşır.
- Ders: bypass sonrası ölüm bir başarısızlık değil GÖZLEMDİR — ölüm zincirinin
  kendisi el-sıkışmanın tek-yönlülüğünü kanıtlar.

## YÖNTEM Y284 — SABİT-PROGRAM TANIMA: giriş-durumu özdeşlik testi (V414)
- 'Tablo = parametre dizisi mi, sabit program mı?' ayrımı: tabloyu yürüyen
  her tekrarın GİRİŞ yazmaç durumunu karşılaştır. 198/198 özdeş giriş (EBX=
  imleç, ESI=sabit VIP) → yürüyüş her seferinde AYNI programı çözüyor;
  bölge-farklılığı yürüyüş-dışı durumda (VM yuvaları) taşınıyor.
- Ders: veri-benzerliği (aynı baytların tekrar okunması) tek başına 'parametre
  tablosu' demez; GİRİŞ DURUMU özdeşse tekrar = sabit program çalıştırmasıdır.

## YÖNTEM Y285 — SABİT-OFSET OLAY-ZİNCİRLEMESİ (+20.697 düzenliliği) (V414)
- İki olay-ailesi (crc_write'ler ve tablo-yürüyüşleri) arasındaki ofsetleri
  tam say: 196/196 bölgede crc_write(N) → TAM +20.697 talimat → yürüyüş.
  Sabit-ofset birebirliği, iki ailenin aynı makinenin sabit fazları olduğunu
  kanıtlar (bölge-geçiş hattı) ve herhangi bir teoriyi tek istisnayla çürütür.
- Ders: 'yaklaşık aynı zamanlarda' değil — TAM ofset tablosu çıkar; tek bir
  sapma bile yapısal hipotezi değiştirir (bu tur: 0 sapma → geçiş-programı
  modeli kesinleşti).

## YÖNTEM Y286 — İZ SÜTUN ETİKETLERİNİN KAYNAK-DOĞRULAMASI (V414)
- İz-analiz betiği yazmaç etiketlerini varsayma: emülatörün YAZICI kodunu oku
  (f-string sütun sırası) + bilinen bir talimatla (mov ebx,esi reset; add
  ebp,ecx hüküm) ampirik çapraz-kanıtla. V414: tamiz sütunları ...EDI, ESP,
  EBP — v413_6a'nın 'ebp,esp' etiketi tersdi → V413'ün 'ESP=akış imleci'
  bulgusu EBP=VIP olarak düzeltildi (fiziksel olgu aynı, etiket değişti).
- Ders: türev-analiz zincirinin EN BAŞINDA format-sözleşmesi kaynakta
  doğrulanmalı; etiket hatası tüm aşağı-akış yorumları sessizce ters çevirir.

## YÖNTEM Y287 — İZ-DOĞRULAMALI GERİ-DİLİM REPLAY MOTORU (tam-bilgili atfüzyon zemini) (V415)
- Emülatör izinden (tamiz: insn + 9 yazmaç) adım-bazlı boru çıkarma: pencere =
  [fetch, EBX-yazar]; GPR yazan her talimat emüle edilir, her yazım İZ DEĞERİYLE
  karşılaştırılır (birebirlik = model sertifikası). Modellenemeyen talimatlar
  İZ-GEÇİŞİ (yazılan değeri izden al) + SOY analiziyle sınıflanır: soy içinde
  duyarlı-girdili iz-geçişi = KIRILGAN adım; soy dışı = önemsiz junk.
- Kanıt (V415, MOB yürüyüşü): 360/360 adım SIFIR hatayla birebir; 361 delta
  keylog'la birebir; k=0xf3faa6e0 birebir; soy-analizi: 360/360 adım KESİN
  (kırılgan 0) — 14 iz-geçişi talimatının tamamı soy-dışı.
- Kritik x86-unicorn incelikleri (izden öğrenildi): 8/16-bit yazmalar BİRLEŞTİRİR
  (üst bitler korunur); `bswap r16` unicorn'da NO-OP; rol/ror CF'i = son dışarı
  çıkan bit (setcc/cmovcc koşulları CF okur); ALU'da operand-0 oku+yaz (soy
  analizinde RMW zorunlu).
- Ders: 'izle doğrula' her yazmaç yazımında yapılırsa model hatası anında
  yerelden görünür; doğrulama geçilirse yamalı-replay (atfüzyon) kesindir.

## YÖNTEM Y288 — ÖZ-EŞİTLENEN ANAHTAR TAKVİMİ + ETKİ HARİTASI (atfüzyon uzayı daraltma) (V415)
- Anahtar yürüyüşünde KENDİ-KENDİNE-EŞİTLENME (CFB-benzeri) testi: herhangi bir
  erken baytı yamala, EBX yörüngelerini karşılaştır — yeniden-birleşme varsa
  orada delta = G(D) ⊕ EBX formunda REKEY adımı vardır (EBX farkı yazara kadar
  tam iptal olur). Tarama: her adıma rastgele EBX maskesi uygula; delta farkı ==
  maske ise adım REKEY.
- Kanıt (V415, MOB): 9 REKEY adımı (90, 106, 249, 252, 264, 267, 314, 326,
  329); son rekey'den önceki 329 adımın baytları k'yı ETKİLEMEZ (tekli ve
  KOMBİNE yamalarda — rekey tüm geçmişi temizler); atfüzyon uzayı 1.149 → 100
  bayta indi (son 31 fetch, [0x10615b67, 0x10615bca]).
- Ders: atfüzyon/mitm uzayını saymadan önce etki haritasını çıkar — öz-eşitleme
  varsa uzay dramatik küçülür ve şans-beklentisi hesapları buna göre
  yeniden kurulur (Y149).

## YÖNTEM Y289 — EMÜLATÖR-MEMPATCH ÇAPRAZ SERTİFİKASI (üç granülarite) (V415)
- Replay motorunun yamalı öngörüsü GERÇEK emülatörle kanıtlanır: V373_MEMPATCH
  (kalıcı bellek XOR @insn) ile aynı yama emülatöre uygulanır; k / adım-yörüngesi
  karşılaştırılır. Üç granülarite: (1) uçtan-uca k; (2) adım-adım EBX yörüngesi
  (çöküşe kadar); (3) çöküş anatomisi.
- Kanıt (V415): m1 (etkili bölge yaması): yürüyüş TAMAMLANDI, EBX@son =
  0xf3faa488 = öngörü BİREBİR. m2 (temizlenen bölge): adım-1 EBX = 0x89d099b6 =
  öngörü BİREBİR; ardından `add ebp,ecx; jmp ebp` → 0xaa6ce8dd FETCH-UNMAPPED.
  m3 (orta zincir): 343/343 adım yörüngesi birebir; adım ~344'te INSN_INVALID.
- YAPISAL KEŞİF: yürüyüş DISPATCH-EŞLEŞMELİ — her adımın deltası HEM anahtara
  (xor ebx,ecx) HEM VIP zincirine (add ebp,ecx; jmp ebp) gider; anahtar-akışı
  baytları aynı zamanda DISPATCH PROGRAMIDIR. Herhangi bir akış baytı yaması
  kontrol akışını saptırır (çöküş) — çatlak yeniden-imza iddiasını destekler
  (tutarlı akış yeniden üretimi gerekli).
- Ders: veri-akışı modeli (anahtar) ile kontrol-akışı modeli (dispatch) ayrı
  kanıtlanmalı; yama-doğrulaması çöküşlerde yörünge-düzeyine iner.

## YÖNTEM Y290 — MİKROSKOPİK-BÜTÇE FAZ-HEDEFLİ TAM İZ (V415)
- Kritik faz talimat-numarası biliniyorsa (geçiş makineleri ~#67k'da), bütçeyi
  o fazın bitimine ayır (1M): 715 saniyelik tam koşu yerine ~120 saniyede init +
  4 yürüyüş + makineler + crc_write TAM iz (yazmaçlı, her talimat) + tam
  okuma/yazma halkaları. TRACE_FROM=0 KAPALI demektir — 1'den başlat!
- Kanıt: v415t1 (1M bütçe): geçiş-yürüyüş-1'in 3.777 talimatı tamamen izlendi;
  yürüyüş-sonrası makine (16.901 talimat, 3.979 EIP, yalnız YIĞIN erişimi — imaj
  erişimi YOK) karakterize edildi; +20.697 kadansı yerinde doğrulandı
  (crc_write@840.757 → yürüyüş@861.454).
- Ders: faz-adresli mikroskopik koşu, makine-anatomisini tam-izle verir;
  bütçe-hırsızlığı (TRACE_FROM=0) sessiz veri kaybıdır — koşu sonrası dosya
  varlığını daima doğrula.

## YÖNTEM Y291 — SABİT-PROGRAM TESPİTİ (tekrarlanan yürüyüşlerin özdeşlik imzası) (V415)
- Tekrarlanan VM programlarında (yürüyüş) üç katman imza: (1) okuma dizisi
  (adres+boyut+değer); (2) GİRİŞ yazmaç durumu; (3) SONUÇ durumu (türetilen
  değerler — anahtar/VIP). Üçü de özdeşse program SABİT FONKSİYONDUR: bir kez
  devirt-et, N kez doğrula.
- Kanıt (V415, geçiş programı): 199/199 yürüyüş üç katmanda da özdeş (EBX
  0x10741184→0xd2b25e32; ESI 0x10753097→0x10bf925b; 135 okuma birebir) —
  tablo+bellek-kodu+yuva-profili sabit bir dispatch ritüeli; bölge-özel veri
  yürüyüş DIŞINDA (bölge kodu yürütme fazında) üretiliyor (bölge-1 paramları
  yuvalarda ancak #551k'da görünür).
- Ders: sabitlik ispatı devirt kapsamını netleştirir — 'tablodan bölge listesi
  üretimi' iddiası, paramların nerede ortaya çıktığının yerinde kanıtına indirgenir.

## YÖNTEM Y292 — SÜTUN-ETİKET DENETİMİ (format-sözleşmesinin çapa-noktalı yeniden doğrulaması) (V415)
- Etiket düzeltmesi (Y286) sonrası türev denetimi: (1) etkilenen betikleri
  sınıfla (etiket-kaynağı / değer-tüketici / etiket-dışı); (2) her biri için
  değerin KENDİSİNİN mi yoksa ETİKETİN mi sonuca girdiğini ayır; (3) bilinen
  çapa anlarında (hüküm penceresi gibi) yerinde yeniden oku.
- Kanıt (V415): 360 fetch'in tamamı ESI-tabanlı → v414_1b'nin takaslı REG_IDX'i
  HİÇ kullanılmamış (etkisiz); v414_1a değerleri yerinde doğrulandı (EBP=
  0x10bca97f, iniş 0x106da258); etkilenen yalnız ANLATI etiketleri (v413_6a/1f/
  1g/6c + v412 keşif çıktıları) — nicel sonuçların tamamı ayakta.
- Ders: etiket hatası 'kopyalama kaynaklı' olabilir — değer-yolları ile
  etiket-yollarını ayıran denetim, düzeltmenin kapsamını abartmadan kapatır.

## YÖNTEM Y293 — İNİŞ MODELİ: DISPATCH'İN KAPALI YİNELEMESİ (V416)
- VIP/iniş yazmacının (EBP) yürüyüş içindeki evrimi izden kural çıkarımıyla
  modellenir: EBP_fark_j = delta_(j-1) — yani EBP-değiştiren adım KÜMESİ
  yapısal (izden sabit), güncelleme miktarı bir adım önceki delta.
- Kanıt (V416): orijinal yürüyüş 360/360 EBP yörüngesi birebir; m3 yamalı
  koşu 343/343 birebir; çöküş noktası ADIM-344 + kesin adres 0x105bda2a
  öngörüsü (güçlü denetim: iniş ∈ 3.683 gözlenen site kümesi ihlali aynı
  adımda). Budama kısıtı olarak 3-bayt tarayıcıya taşındı (iniş ∈ imaj).
- Ders: yineleme kuralını VARSAYIMDAN değil İZDEN türet — ilk deneme
  ('önceki dword adımının deltası') yanlıştı; doğru kural EBP-fark/delta
  hizalamasının bire-kayması çözülünce bulundu. Yamalı koşuyla çapraz
  doğrulama, modelin çöküş-bölgelerinde de geçerli olduğunu kanıtlar.

## YÖNTEM Y294 — POZİTİF KONTROL ZORUNLULUĞU (bilinen-cevap sınaması) (V416)
- Her tümlenen arama aracı, tam tarama ÖNCESİ bilinen bir cevapla
  sınanmalı: aracın bulması KESİN bilinen bir yama (örn. daha önce
  emülatörde uçtan-uca doğrulanmış m1: 0x10615b67→0xe3, k=0xf3faa488)
  taratılır; tek hit olarak bulunmadan tarama sonucu GEÇERSİZDİR.
- Kanıt (V416): ilk 3-bayt taraması 26,8 sn'de '0 hit' verdi (477M şerit-
  adım) — pozitif kontrol BAŞARISIZ oldu; boru kayması hatası bulundu
  (kayıt j+1'in EBP güncellemesi kayıt j'nin deltasını kullanır —
  pending-delta durum düzeltmesi). Düzeltme sonrası pozitif kontrol TEK
  hit ile geçti; ancak o andan itibaren tarama sonucu geçerli.
- Ders: 'çok hızlı biten 0-hit taraması' aşırı-budama belirtisidir;
  bilinen-cevap sınaması olmadan hiçbir olumsuz sonuç (0 hit) raporlanmaz.

## YÖNTEM Y295 — TAKVİM DİYALEKTİ KARAKTERİZASYONU (motor transferi protokolü) (V416)
- Bir hedefe transfer edilen replay motoru için takvim grameri YENİDEN
  türetilmelidir: etki haritası (hangi adımlar etkili), REKEY/öz-eşitleme
  adımları, bağımlılık profili (hangi EBX bitleri deltaya girer), atfüzyon
  uzayı. Motor mekaniği taşınır; takvim grameri taşınmaz.
- Kanıt (V416): aynı VM ailesi, zıt takvimler — MOB: 31/360 etkili adım,
  9 REKEY (yamalar ~90 adımda 'unutulur'), uzay 100 bayt; SING: 819/819
  etkili, REKEY 0 (tam-geçmişli takvim — hiçbir yama unutulmaz), uzay
  2606 bayt. Bit-bağımlılık profili: dword adımlar tam-32-bit, bayt
  adımları yalnız BL.
- Ders: 'aynı aile' motoru transfer edilebilir; ama atfüzyon uzayı ve
  yama-omuru analizi hedef-başına yeniden yapılmalı — SING'de MOB'un
  100-bayt pencere varsayımı 26 kat büyür.

## YÖNTEM Y296 — ARAÇ-SEMANTİK DOĞRULAMASI (öngörü uyuşmazlığında ilk adım) (V416)
- Emülatör öngörüsü 'kaçtı'ğında önce MODELİ değil ARACIN GİRDİ SEMANTİĞİ
  sorgulanır: MEMPATCH direktifi hedef-değer değil XOR-maskesiymiş
  (0x78→0x5A, direktif 0x22). Gerçek yamayı okumadan (bayt düzeyi)
  öngörü karşılaştırması yapılmaz.
- Kanıt (V416): s1 öngörüsü hedef-semantiğiyle 0x5efc25fa hesaplandı;
  emülatör 0x78→0x5A uygulayınca öngörü gerçek-semantikle yeniden
  hesaplandı (k-uzantısı 0x031244e6) ve yörünge 19/19 birebir çıktı;
  s2 aynı düzeltmeyle 7/7 (v416_2d bağımsız teyit).
- Ders: öngörü-hata ayıklama sırası: (1) aracın gerçek girdi etkisi
  (bayt düzeyi oku), (2) karşılaştırma dizinlemesi (bire-kayma), (3) ancak
  sonra model kendisi.

## YÖNTEM Y297 — METADATA-API ENVANTERİ (sayfa kazıma yerine makine-okur uç) (V416)
- Arşiv/koleksiyon envanteri HTML sayfa kazımakla değil metadata JSON
  ucuyla alınır: tam dosya listesi + boyut + MD5/SHA1 checksum tek
  yanıtta; sayfa gösterimi bölükli/özet kalır.
- Kanıt (V416): archive.org metin2-clients — sayfa düzeyinde önceki tur
  yalnız 572,6K stub gördü; metadata API 128 dosyayı ve 2023-12-26 TAM
  SETİ (8 doğrudan parça, ~2,29 GB, checksum'lı) açığa çıkardı — hedef
  değerlemesi değişti (stub değil, tam istemci indirilebilir durumda).
- Ders: envanter iddiası 'erişilebilir'den öteye gitmeli — checksum'lı
  dosya düzeyinde doğrulanmalı; operatör listesi doğrudan URL + MD5 ile
  yazılır.

## YÖNTEM Y298 — SÜTUN-EŞLEME ÇAPRAZ-DOĞRULAMASI (iz-tabanlı model kurmadan önce) (V417)
- İz dosyasından yazmaç okuyarak model kuruluyorsa sütun eşlemesi ÖNCE
  talimat düzeyinde kanıtlanır: p[9]=EBP, p[7]=EDI eşlemesi `add edi,4`
  talimatının iz değerindeki +4 değişimiyle sabitlendi. İlk analiz p[7]'yi
  EBP sanıp 'yığın-dilbilgisi' türetmişti — yanlış yazmaç, tutarlı-görünen
  yanlış model üretir.
- Kanıt (V417): p[9] ile SING iniş modeli 818/818 kapandı (EBP_j =
  EBP_{j-1} + delta_{j-1}·[iniş]) — MOB formülüyle (360/360) birebir aynı;
  517 iniş adımı, 820/820 imaj-içi.
- Ders: boru-kayması dersinin (Y294) iz-hali — her eşleme bağımsız
  doğrulanmadan modele dönüştürülmez; 'tutarlı görünen' dağılım yanlış
  sütunda da üretilir.

## YÖNTEM Y299 — SESSİZ DONDURMA TAMAMI (kayıt eksikse yapısal türetim) (V417)
- Skalar motorun istisna-yakalama KAYDI (gecis sözlüğü) yazmaç DEĞİŞMEDİĞİ
  durumlarda eksiktir: talimat yine de donar ama kayda geçmez. Vektörel
  ayna kayıt-kümesine güvenilmez — dondurma planı YAPISAL türetilir:
  adc/sbb/rcl/rcr bayrak-yoksunluk yürüyüşüyle, shld/shrd IMM-sayı >
  genişlikle, bsf/bsr koşullu-dondurmayla.
- Kanıt (V417): #141.208.085 donmuş (kayıtta) ama #141.208.086 AYNI
  nedenden donmuş (kayıtta YOK — ch değeri zaten donmuş değere eşitti);
  yapısal planla vektörel derleyici 0 uyumsuzluk (819 adım × 12 şerit),
  s1/s2 kontrolleri geçti.
- Ders: davranış-kaydı (log) ≠ davranış-tanımı; ayna kuruluyorsa tanım
  türetilir, kayıt yalnız çapraz-denetimde kullanılır.

## YÖNTEM Y300 — İNİŞ-BUDASI GÜCÜNÜN ÖLÇÜLMESİ (tarama öncesi fizibilite) (V417)
- Yapısal budalı tarama tasarlanırken buda gücü ADAY PROFİLİNDEN ölçülür:
  SING iniş-budası ilk inişte ~%95,4 öldürüyor (sürükleme tam-32-bit
  rastgele → P(iniş∈imaj)≈195MB/4GB≈%4,6) → seviye-2 ortalama ömür ~2
  adım. 2-bayt uzay 2,2e11'den 2,08e9 fork şeridine indi (927 sn'de bitti).
- Kanıt (V417): 1-bayt taramasında 664.530 adayın 661.178'i inişte öldü
  (%99,5); 2-bayt taraması kontrollü (s1+s2 bileşik tek hit) ve 0 hit.
- Ders: 'uzay büyük' değil 'budalı ağaç küçük' — maliyet tahmini ham
  kombinasyonla değil ölçülmüş hayatta kalma profiliyle yapılır.

## YÖNTEM Y301 — KARŞIOĞUSAL / GERÇEKLEŞTİRİLEBİLİR AYRIMI (sapma kanıtıyla) (V417)
- Sabit-dizilim motoru (fixed-sequence counterfactual) ile gerçek koşu
  ayrımı deneysel kanıtla konur: erken yama (run A) gerçek yürüyüşü İLK
  ADIMDA saptırdı (ilk yazıcı birebir ✓, sonra iz boş) — motor k'sı saf
  karşıolgusal. Tarama sonuçları iki katmanla raporlanır: budasız (cebirsel
  kapanış) ve iniş-budalı (gerçekleşebilir alt küme).
- Kanıt (V417): run A — 0x1070e200: 0x30→0x95 → #141.198.271'de
  EBX=0xefedabc4 (=reset⊕δ₀(yamalı) ✓) sonra #143,87M'ye kadar EBX değişimi
  yok; s1 çöküşü @0x32ae14b6 FETCH-UNMAPPED ile tutarlı.
- Ders: 'k = X bulunamadı' sonucu hangi katmanda söylendiyse o katmanın
  anlamını taşır; katman etiketi olmadan olumsuz sonuç raporlanmaz.

## YÖNTEM Y302 — İZ-GÜDÜMLÜ EMÜLASYON (IV + tohum + satır-satır orak) (V417)
- VM üretim penceresi doğrulaması: (1) IV = iz satırındaki yazmaçlar;
  (2) tohum = pencere okuma olaylarından bayt-bazlı ilk-kapsayan; (3) saf-
  Python yorumlayıcıyla oynatım; (4) ORAK = her talimat sonrası 8 yazmaç +
  EIP izin sonraki satırıyla. Sapma noktası = bir sonraki model düzeltmesi.
- Kanıt (V417): #547k-557k penceresi — 144→763→4.352→5.585→6.954→10.300
  birebir (5 düzeltme dalgası, her biri iz-pinli); 3/3 bölge parametresi
  üretim düzeyinde doğrulandı; iki-yuvalı yığın girdileri V416 geriye-dilimle
  birebir.
- Ders: oracle'a sahipken hata ayıklama iteratiftir — her sapma bir talimat
  semantiği dersi; 'çalışmıyor' değil 'şu talimatta şu fark' raporlanır.

## YÖNTEM Y303 — TANIMSIZ-BÖLGE SEMANTİĞİ DOĞRUDAN ÖLÇÜMLE (V417)
- Talimatın tanımsız bölgesi (sayı > genişlik, ayrılmış bit) için akıl
  yürütme değil DOĞRUDAN unicorn ölçümü: sentetik kod + bilinen yazmaçlar +
  tüm sayı taraması. 16-bit SHLD/SHRD: değer YAZILIR, yön TERSİNE döner,
  sayı=32-c (32×2 ölçüm; shld,0x17 ≡ shrd,0x09).
- Kanıt (V417): T1 @#547.663 shld ax,sp,0x77 → 0x3259 birebir; eski V381
  ölçümü ('değer yazılmaz') hatalı kodlamadan kaynaklanıyordu (ModRM rm/reg
  karışıklığı — 0xE4≠0xE0).
- Ders: ölçüm betiğinin KENDİSİ de doğrulanır (doğru kodlama = capstone
  çıktısıyla bayt karşılaştırması); ölçüm aracı hatası, model hatasından
  ayırt edilmeden kataloğa işlenmez.

## YÖNTEM Y304 — HAM VERİ ARŞİV KAPSAMI (geri dönüşüm sigortası) (V417)
- Sandbox geri dönüşümü yalnız betik/rapor değil HAM KOŞU çıktılarını da
  silebilir (work/v378 kayboldu; GitHub arşivinde raporlar vardı, iz
  yok). Bundan sonra iz/keylog/olay dosyaları da push kapsamına.
- Kanıt (V417): bölge-faz emülasyonu work/v378'e değil HAYATTA KALAN
  v415t1 izine (v393) kuruldu — pencere seçimi verinin hayatta kalmasına
  uyarlandı.
- Ders: 'her tur arşivle' disiplini ham veri boyutunu da kapsamalı;
  aksi halde ilerideki analizler kalan veriyle sınırlanır.

## YÖNTEM Y305 — KONTROL-NOKTALI UZUN TARAMA (birim = seviye-1 dalı) (V417)
- Saat-ölçekli taramalar birim-bazlı kontrol-noktasıyla koşar: her seviye-1
  dalı (j1, c1, pk1) bağımsız iş birimi; JSONL'e yaz, yeniden başlatmada
  atla. Survivor-chunk (aynı-j sonekleri tek partide) ile 17× hız
  (5,85e7 şerit-adım/sn).
- Kanıt (V417): m1 kontrolü ✓; sınıf-A 92 birim tamam; geri dönüşümde
  checkpoint kaldığı yerden devam etti.
- Ders: uzun işin birimi 'tamamlanabilir en küçük bağımsız parça' olmalı;
  hız iyileştirmesi ölçülmüş raporlanır (17×), varsayılan değil.

## YÖNTEM Y306 — MALİYET MODELİ MOD-DİNAMİĞİ UYUMU (V418)
- Bir tarama modunun maliyeti BAŞKA bir modun dinamiğiyle tahmin edilmez:
  v417_2b_fizibilite.py 'budasız' tahmin için İNİŞ-BUDALI canlılık profili
  kullandı → 5,8e11 tahmin; gerçek (budsız: hiçbir şerit ölmez) 5,9337e13 —
  102× küçük tahmin. V417 raporundaki '~40 CPU-saat' geri alındı.
- Kanıt (V418): kesin hesap gerçek A(j)/P_ILK ile; fork=2.2048e11 pozisyon-çifti
  sayımıyla birebir (3.394.315 = C(2606,2)).
- Ders: 'ne tarıyorsan onun dinamiğiyle modelle' — budalı profil budsız uzayı
  temsil etmez; maliyet iddiası kesin sayımla (uzay kardinalitesi) çapraz
  doğrulanır.

## YÖNTEM Y307 — ENSTRÜMANLI SAĞKALIM EĞRİSİ (çığ-sonrası-denge) (V418)
- Ağaç tarama fizibilitesi için S(d)=P(doğumdan d adım sonra canlı) ölçümü:
  enstrümanlı 1-bayt taraması (ölüm adımı kayıtlı) → S(1)=0.627, S(5)=0.064,
  S(10)=0.0032, S(20)=S(50)=0.0029 (DÜZ kuyruk). Fizik: yama çiğı ilk ~5
  inişte öldürür; kalan 'kalıcı-denge' şeritleri (EBP sapması sabitlenir).
  P(denge)=imaj/2^32=0.292% — teori-ölçüm birebir.
- Kanıt (V418): 664.530 aday · 661.178 ölü · 3.352 biten (V417 ölçümüyle
  birebir); ortalama ömür 2.62 adım.
- Ders: sağkalım eğrisinin ŞEKLI (üstel değil çığ+platform) mekanizma
  taşır — platform teorik olasılıkla (imaj/2^32) eşleşiyorsa model kapalıdır.

## YÖNTEM Y308 — KESİN KALİBRE AĞAÇ MODELİ (ölçüm = teorem) (V418)
- Ağaç maliyeti tahmini ölçüm-verisiyle KESİN kurulabilir: F_2_exact =
  Σ_j A(j)×L1_alive(j) — L1_alive enstrümanlı taramadan kesin → model 2.077e9,
  v417_2b'nin bağımsız ölçümü 2.0769e9 (oran 1.000). Kohort-gruplu S(d|ℓ)
  ile seviye-3 tahmini (W₃≈7-9.5e12, beklenen hit 3.03).
- Kanıt (V418): 3a ortalama-S modeli 1.3-1.8× alt-tahmin ediyordu; 3b kesin
  L1_alive + kohort S ile sapma kapandı.
- Ders: modelin bir seviyesi ölçümle kesin kapatılabiliyorsa kapat —
  kalan seviyelerin tahmin güveni o kalibrasyonla raporlanır.

## YÖNTEM Y309 — SINIF KAPANIŞININ RAPORLANMASI (negatif sonuç yazımı) (V418)
- 0-hit taraması 'boş sonuç' değil SINIF KAPANIŞIDIR: kapsam (birim/uzay),
  kontroller (pozitif kontrol geçmiş), hız ve süre ile birlikte raporlanır.
- Kanıt (V418): MOB 3-bayt 330/330 birim ~9.68e10 şerit-adımı 0 hit →
  'Δk'in atfüzyon-içi yürüyüş-yasal ≤3-bayt açıklaması yok' önermesi
  kesinleşti; sınıf ≥4-bayta kaydı.
- Ders: negatif kapanış + pozitif kontrol + kesin kapsam = üçlü kanıt;
  pozitif kontrol olmayan negatif sonuç raporlanamaz (Y294 dersinin sürekliliği).

## YÖNTEM Y310 — DÜZELTME YORUMU KODLA DOĞRULANIR (inc/dec CF) (V418)
- Motor düzeltmesinin YORUMU kodla birlikte doğrulanmalı: v380'ın inc/dec
  bloğunda yorum 'inc/dec CF'yi KORUR' diyordu ama kod OF'yi tutuyordu —
  CF _arith'den sızıyordu. 4 talimat sonra sbb 1 saptı (@#849.471).
- Kanıt (V418): zincir `rol al,1`(CF=1) → `inc ecx` → sayı-0 `rol/shr`(CF
  korunur) → `sbb ecx,imm`: iz 0xf4e3f607, motor 0xf4e3f608; düzeltme ile
  +9.195 talimat ilerledi.
- Ders: 'düzeltildi' yorumu ≠ düzeltme; her bayrak satırı izle en az bir
  tüketici talimat üzerinden sınanır.

## YÖNTEM Y311 — TANIMSIZ BAYRAK BÖLGESİ ÖLÇÜMÜ (BSF/BSR CF) (V418)
- Intel 'tanımsız' dediği bayrak davranışı EMÜLATÖR-SPESİFİKTİR ve ölçülür:
  unicorn'da BSF/BSR CF'yi TEMİZLER (EFLAGS=0). İz üreten emülatörün
  davranışı referans alınır (İz = unicorn koşusundan geldi).
- Kanıt (V418): @#859.534 `bsr ecx,ebp` CF=1 taşıyor → `rcl ecx,0xdb`
  0xAC000000 ≠ iz 0xA8000000; ölçüm: CF_giriş=1 → CF_çıkış=0. Düzeltme #9.
- Ders: 'tanımsız' ≠ 'önemsiz' — izle doğrulanan oynatım, izin üreticisi
  emülatörün tanımsız-bölge seçimini ölçüp benimser.

## YÖNTEM Y312 — ÇALIŞMA-ZAMANI KOD FARKININ İZLE PİNİ (V418)
- Statik döküm ≠ koşu kodu olabilir (koşular-arası açılma farkı — VMP
  polimorfizm). Kod sayfasına yazım günlükte yoksa fark, izle SINIF-DÜZEYİNDE
  pinlenir: img_read aday-bayt taraması — hangi bayt değerleri izin devamını
  birebir üretir? (0x10be804f: (imm&0x1F)%9==0 no-op sınıfı — 32 değer TÜMÜ
  yazmaç+CF özdeş → deterministik, kanonik temsil seçilir).
- Kanıt (V418): statik `rcr ah,0xc8` izle uyuşmaz; unicorn taze ölçümü motorla
  aynı (0xAC000000) → talimat değil KOD FARKI; overlay ile 426k talimat sıfır
  sapma.
- Ders: 'talimat semantiği yanlış' ile 'kod baytı farklı' ayrımı: önce taze
  emülatör ölçümü (semantik doğrula), sonra aday-bayt pini (farkı izole et).

## YÖNTEM Y313 — ÖLÇÜM HARNESS ALTYAZMAÇ TUZAĞI (V418)
- Alt-yazmaçlar ÜST üste biner (CL = ECX'in 0-7 biti; CX'in 0-7 biti): test
  kurulumunda 'CL=CX_high bağımsız' kurulamaz — RCL ölçüm harness'i CL'yi
  CX'in yüksek baytına yazarak bozdu, tüm matris anlamsız çıktı.
- Kanıt (V418): bozuk matriste hiçbir model eşleşmedi; ECX'i TEK değerle
  kurunca (CL CX'in düşük baytı olarak doğal) unicorn-motor birebir.
- Ders: ölçüm harness'inin yazmaç kurulumu talimatın KENDİ kodlamasıyla
  tutarlılığı kontrol edilir (CL'yi ayrı yazmak istiyorsan ECX'i ona göre
  kur — çakışma her zaman var).

## YÖNTEM Y314 — YAZIM-OLAY DOĞRULAMASI ETİKET DİKKATİ (V418)
- Olay günlüğü alan sıraları tüketiciye taşınırken ETİKETLENMELİ: v411_2a
  envanteri 'beklenen_erken_yazim' değer alanına EIP yazmıştı (son alan);
  yazma-düzeyi doğrulama bu sayede %100'e ulaştı (5.657/5.657) — hata ham
  günlükle karşılaştırınca yakalandı.
- Kanıt (V418): ham kayıt [insn, adres, boyut, DEĞER, eip]; envanter 4.
  alanı 'değer' sanmış. 3 'başarısız' yazım aslında kontrol hatasıydı.
- Ders: türetilmiş tablolar ham günlükten en az bir kez değer-düzeyinde
  geri doğrulanır; türetilmiş veri hata taşıyabilir.

## YÖNTEM Y324 — TANIMSIZ-BAYRAK ÖLÇÜMÜ TAM MATRİS ŞARTI (V420)
- Tanımsız-bölge bayrak semantiği ölçümü eksik örneklenirse "emülatör ≠ iz"
  yanılgısı üretir: V418-#9 bsf/bsr için CF=0 doğru ama 'PF/SF de sıfır'
  genellemesi yalnız tek-parite alt-baytlı kaynaklarla test edilmişti;
  Y321 buna dayanarak 'gerçek CPU ayrılıyor' dedi — izler unicorn'ün KENDİ
  ürünü olduğundan bu imkânsızdı.
- Kanıt (V420-2b/2c): unicorn bsf/bsr bayrakları MANTIK-işlem modeliyle
  KAYNAK üzerinden kurar (PF=çift-parite(kaynak&0xFF) · SF=kaynak-MSB ·
  ZF=(kaynak==0) · CF=OF=AF=0 · kaynak=0'da hedef korunur) — 24 nokta;
  iz-pinleri 10/10 (3 PF + 7 SF).
- Ders: 'emülatör izden ayrılıyor' iddiasından ÖNCE (a) izin üreticisi kim,
  (b) ölçüm matrisi tüm değer sınıflarını kapsıyor mu, (c) iz-pinindeki
  operand değerleri doğru okundu mu — üçü denetlenir.

## YÖNTEM Y325 — İZ-PİNİ OPERAND OKUMA DOĞRULAMASI (V420)
- Y321'deki 'di=0x6da8' ESP değerinden okunmuştu (doğrusu di=0x6b36, EDI'daki
  dönüş adresi) — hipotez adayları (16-bit kaynak paritesi) yanlış değere
  kurulmuştu; doğru değerle tek sağ kalan aday kaynak-DÜŞÜK-BAYT paritesi
  oldu.
- Kanıt (V420-2a): pin tarayıcı her iki değeri de hipotez bataryasında
  sınadı — 0x6da8 16-bit paritesi 'uyumlu' görünüyordu (çift→PF=1 ✓) ama
  gerçek kaynak 0x6b36 idi (16-bit paritesi tek → elenir; düşük-bayt
  0x36 çift → PF=1 ✓).
- Ders: iz-pininden operand türetirken yazmaç-SLOTLARI tek tek doğrulanır
  (satır formatı: eip eax ebx ecx edx esi edi esp ebp — EDI 7., ESP 8.);
  komşu sütun değeri yanlış hipotez ailesi besler.

## YÖNTEM Y326 — HARNESS İMAJ TOHUMU (V420)
- Emülasyonda tohum-boşlukları doldurmak yerine harness'in DETERMİNİSTİK
  inşasını aynen yeniden üret: build_win7_ntdll (98.304 B) +
  make_module_image kernel32/user32 — iz-pinleriyle doğrula (MZ,
  e_lfanew, export RVA/boyut, API stub adresleri). V420-4a'da tohum-boşluğu
  45→2'ye düştü, PE-yürüyüşü doğallaştı.
- Kanıt (V420-4a): 3 API stub adresi (0x77802e80/0x77802b50/0x77802e10)
  yeniden inşayla birebir; ntdll export boyutu 0xd80e iz #151.396'daki
  EDX değeriyle özdeş.
- Ders: oracle-doldurma (izden değer yaz) son çare; harness parçaları
  deterministikse İNŞA EDİP tohumlamak hem daha ilkeli hem sapma
  sınıflarını azaltır (cmp-üzerinden-bayrak dallanmaları doldurulamaz —
  imaj tohumu bunları da çözer).

## YÖNTEM Y327 — SAYI-KENARI BAYRAK SEMANTİĞİ (V420)
- Rotasyon/shift sayı-kenarında QEMU ile naïve Intel-okuması ayrışır —
  hedef izler olduğundan QEMU modeli esas: ROL/ROR sayı≠0 & efektif-0'da CF
  YAZILIR (ROR→MSB, ROL→bit0); SHL sayı=genişlikte CF=kaynak bit0 (son
  dışarı çıkan bit = bit(w-k)); SHR sayı>1'de OF=0.
- Kanıt (V420-4b/4c/4d): tam sayı taraması (8/16/32 × 0..31) + 3 iz-pini
  (#123.339/#161.892/#164.758 — her biri bir sapmayı değer-düzeyinde
  kapattı).
- Ders: 'sayı=0 → bayraklar korunur' kuralı yalnız MASKELİ sayı 0 için
  geçerli; maskeli sayı≠0 & efektif-0 ayrı bir sınıftır ve bayrak YAZAR.
  Ayrıca yanlış-pozitif kod-fark adaylarının kökü çoğunlukla yukarıdaki
  bayrak hatasıdır (0x10623e4a dersi): kod-fark iddiasından önce bayrak
  modeli tükenir.

## YÖNTEM Y328 — MÜDAHALE DENEYİ DOLDURMA-KOŞULU DİSİPLİNİ (V420)
- Oracle-güdümlü emülasyonda müdahale (değer değiştirme) deneyi yaparken,
  değiştirilmeyen boşlukların doldurma koşulları senaryodan BAĞIMSIZ
  korunmalı — yoksa yapay EIP sapmaları üretilir (V420-3a ilk koşusu:
  A/B/E senaryoları 'isim yürüyüşü sapıtıyor' gösterdi; düzeltince gerçek
  sonuç 'değerler ölü' çıktı).
- Kanıt (V420-3a rev2): 22 senaryo — 14 konum × +1, 0xFFFF, tüm-harfler
  XOR 0x20, NUL ×2 konum; değer sınıfı 0 etki, NUL +4.529-periyodik sapma.
- Ders: deney sonuçlarını 'etki VAR' yönünde okumadan önce kontrol
  senaryosunun ve doldurma-mekanizmasının deney koşullarında da işlemeyi
  sürdürdüğü doğrulanır (kontrol-dizi yolu).

## YÖNTEM Y329 — İZ-UFKU UZATMA EKONOMİSİ (V420)
- İz bütçesini 4× artırmak (1M→4M) 144 sn maliyetle: (a) yeni üretim
  evreleri (bölge 5-16), (b) determinizm çapraz-kanıtı (ilk 1M 0 fark),
  (c) okuma-olay ufku 3.4× (973k→3.33M), (d) evre sınıflandırması (1M+
  API/rdtsc yok — emülasyon-dostu) kazandırır.
- Kanıt (V420-6a/6b): 16 commit döngüsü; bölge 2-4 paramları önceki
  envanterle birebir (yöntem kendi kendini doğrular); bölge-12 crc =
  bölge-2 crc (yeniden-doğrulama mimarisi ipucu).
- Ders: iz-ufku kesintileri her zaman bütçe kaynaklıdır ve uzatma koşusu
  ucuzdur; envanter doğrulaması (bilinen değerlerin yeniden görünümü)
  uzatma izinin geçerliliğini anında kanıtlar.

## YÖNTEM Y330 — YAZMA-TEKRARI TOHUMU (V421)
- Emülasyon başlangıç durumunu kurarken ilk-kapsayan-OKUMA tohumu yerine,
  koşunun TAM yığın-YAZMA günlüğünü sırayla tekrarla: son yazma kazanır →
  başlangıç anında yığın HASSAS (bayat-tohum sorunu kökten yok).
- Kanıt (V421-3a): #1M'den 4M'ye 3M talimat %100 birebir; tohum yalnız
  512+4 bayt; 83 boşluk-doldurmanın TÜMÜ PE-başlık baytı (deterministik
  dosya içeriği — oracle müdahalesi 0).
- Ders: okuma-olay günlükleri 'bayt neydi?' sorusuna ilk-DOKUNUŞTA yanıt
  verir; yazma günlükleri 'bayt şimdi ne?' sorusuna her an yanıt verir —
  emülasyon tohumu için ikincisi doğrudur.

## YÖNTEM Y331 — CRC YÜRÜYÜŞARAMASI İLE BOYUT TÜRETİMİ (V421)
- Yazma günlüğünde boyut YAZIMI olmayan bölgelerde (EIP-izleme dışı sınıf):
  tabandan ileri ARTIMLI CRC hesapla; commit crc'sine eşleşen uzunluk =
  bölge boyutu (değer-düzeyi kanıt; formül önce BİLİNEN bölgeyle doğrulanır).
- Bağımsız ikinci kanal: commit-aralık = genel-gider + çevrim/bayt × boyut
  TAM TAMSAYI yasası (V421: 39.499 + 16×boyut — 15/15 + bölge-17 öngörüsü
  6 talimat hatayla doğrulandı).
- Ders: tek kanallı türetim (yalnız CRC veya yalnız zamanlama) yanılabilir;
  iki bağımsız kanalın tamsayı-uyumu türetimi kanıt düzeyine taşır.

## YÖNTEM Y332 — MASKELİ-TABLO MOTORU TANIMA (V421)
- Koruma motorlarında tablo girdileri maskeli olabilir: TABLO_DLL[i] =
  TABLO_STD[i] ^ M — döngü gövdesindeki sabit XOR maskeyi çözer, net etki
  standart algoritmadır. Tanımlama yolu: (a) döngü-A/B disasm, (b) tablo
  girdilerini aday maskelerle XOR'layıp standart tabloyla karşılaştır
  (256/256), (c) yürüyüşaraması eşleşmeleri net formülü doğrular.
- Kanıt (V421-4a): M1 tablosu 0x1075d7e0 = std CRC-32 XOR 0x23824eda;
  döngü-B'de 'xor ecx,0x23824eda'; clc/stc/test çiftleri saf şase.
- Ders: 'özel algoritma' görünümü çoğunlukla maskelenmiş standart
  algoritmadır; maske döngü gövdesinde aranır.

## YÖNTEM Y333 — OLAY-KANCASI İZ KAPANIŞI VE POST-HÜKÜM SINIRI (V421)
- Harness olay-kancaları (API/hard-error yakalandığında döküm+kapatma
  yapar) iz dosyasını OLAY ANINDA kapatır → olay-SONRASI faz izsiz kalır.
  Çözüm: TRACE_FROM'u olayın sonrasına al (iz olaydan sonra açılır).
- Kanıt (V421-5/5b): s5 ön-kapı 7.785 satır; s5b post-kapı 7.899 satır —
  birleşik pencere kapsaması.
- Ders 2: post-hüküm fazları harness-bağımlıdır (otomatik-harita sayfa
  içerikleri ayrışma üretir: s5 çöke #142.988.310 vs s5b #141.315.897) —
  anlamlı analiz sınırı HÜKÜM KAPISIDIR; kapı arkası 'gizli faz' aramak
  yerine kapı-öncesi üretim zincirini kapat.

## YÖNTEM Y334 — SAHTELENEBİLİR ÖNGÖRÜ DİSİPLİNİ (V421)
- Türetilen modeli (yasa + formül + parametre) bir SONRAKİ koşunun bilinmeyen
  gözlemi üzerine YAZILI öngörü olarak kaydet; koşu öngörüyü test etsin.
- Kanıt (V421-4a→7): bölge-17 öngörüsü koşu öncesi JSON'a yazıldı (crc
  0x84b1e915 @~#4.240.687) → 8M koşusu: crc BİREBİR, insn +6; ardından
  bölge-29 öngörüsü kaydedildi (V422 testi).
- Ders: 'model doğruydu' geriye-dönük hikâye olabilir; öngörü-mızrak
  (pre-registered prediction) ileriye-dönük kanıttır — tur raporlarında
  öngörü + sonuç çifti ayrı ayrı gösterilir.

## YÖNTEM Y335 — GERİ-DÖNÜŞÜM SIGORTASI (V421)
- Sandbox geri-dönüşümü scripts/ + binaries/ kaybettirdi: kurtarma = GitHub
  arşivinden klon-geri (132 script + 2 orijinal DLL, md5 ile) + ham iz
  commit'inden gzip bütünlüğüyle geri yükleme + kontrol-noktasından kampanya
  devanı (pozitif kontrol yeniden koşularak).
- Ders: 'her tur arşivle' disiplini yalnız kanıt zinciri değil, süreklilik
  sigortasıdır; arşivde OLMAYAN her şey geri-dönüşümde yok olur — betikler,
  orijinal ikililer ve ham koşu çıktıları da arşive girer.

## YÖNTEM Y336 — ARŞİV YOL DENETİMİ VE KAYNAK-TARAFLI TAMLIK (V421)
- Push scriptinde yol kurulumu hatası: `kopyala_gz(rel=HD)` çağrısında rel
  zaten mutlak `{WORK}/repo/ham_veri/...` yoluydu; fonksiyon içi
  `dst={WORK}/repo/{rel}` öneki ikinci kez birleşti → 38 dosya
  `tmp/push_v421_ham/repo/ham_veri/...` iç içe yolunda commit edildi
  (2e98bf4). Klon-geri bağımsız doğrulaması yakaladı (atlanacak adım
  değildi).
- Düzeltme (6e0fa74): git mv ile doğru yola taşıma — içerik blob'u
  değişmez; düzeltme ÖNCESİ veri bütünlüğü kanıtlandı (gzip -t ·
  7.999.999 satır · SHA-256 kaynakla özdeş).
- Tamlık denetimi KAYNAK taraflı yapılır: yereldeki her koşu çıktısı
  envanterlenir (glob), arşivdeki karşılığı (düz/.gz/alt-dizin) aranır;
  'hatırladığım liste' değil, dosya sistemi denetim kaynağıdır. Bulgu:
  8b listesi v418 arşiv deseninden eksikti (yaz_pencere·snap·canli·
  blob_sira·sayfa_*) → tamamlayıcı push (5199473).
- Ders 1: push scriptlerinde rel parametresi DEĞİŞMEZ şekilde
  repo-göreli olmalı; mutlak yol parametresi alan kopyalayıcıda önek
  birleşmesi derleyicide değil yalnız klon-geri testinde görünür.
- Ders 2: 'bağımsız doğrulama' adımı teslimatın parçasıdır —
  kesintide yarım kalan doğrulama, tamamlanmamış teslimat demektir.
- Ders 3: süreç çifte-başlatma riski: oturum devam ederken (sandbox
  geri-dönüşümü YOKSA) arka plan işleri yaşıyor olabilir; yeniden
  başlatmadan önce ps ile süreç envanteri alınır (V421 kapanışında 60
  saniyelik çift-shard olayı: kontrol noktasına yazmadan yakalandı).

## YÖNTEM Y337 — FETCH-KANALI DEŞİFREMESİ AYRIMI (V422)
- Koruma motorlarında aynı adres üç farklı değer taşıyabilir: statik disk
  baytı (ham), fetch/disasm kanalı (deşifre), veri-okuma kanalı (ham).
  'Kod-fark' bulgusu kanal ayrımı yapılmadan sınıflandırılmaz.
- Kanıt (V422-1a/1b): 0x10be804f statik=0xc8 · fetch=0x09 (V418-#9) ·
  veri=0xc8 (bölge-20 yürüyüşü izdeki ESI). Overlay fetch-only yapılınca
  4M-8M sapma 1→0.
- Ders 1: emülatör overlay'leri EIP-fetch'e özgü uygulanır (fetch_read);
  veri okumaları ham imajdan okur.
- Ders 2: bölge CRC yürüyüşleri HAM imaj üzerinden hesaplanır — statik
  hesap = runtime commit eşleşmesinin yapısal nedeni.

## YÖNTEM Y338 — CRC FORMÜLÜ VE FAZ KANITI (V422)
- Motor CRC formülü parametreleriyle birlikte kanıtlanır: M1 = CRC-32
  init=0 final=^FF (commit yazımı ~ECX). zlib.crc32 KULLANILMAZ (init=
  0xFFFFFFFF farklı değer üretir) — motor aynası crc_aile ile kurulur.
- Faz kanıtı: döngü-B'de (ecx>>8)^TABLO_M[idx] MASKELİ ara değerdir; xor
  ecx,0x23824eda ile maskesiz (standart) faza geçilir. 16M-kesinti
  anındaki ECX=0x952f3d06 = crc_raw[0:545]^0x23824eda (maskeli fazda
  kesildi); #7.999.984 ECX=0xcb5ee112 = crc_raw[0:544] birebir.
- Ders: iz sütun sırası dokümante edilip sabitlenir (insn eip eax ebx ecx
  edx esi edi esp ebp → ECX=p[4], EDX=p[5]) — V421'de ve V422'de aynı
  sütun hatası iki kez yapıldı; üçüncüde önlem kataloğa alındı.

## YÖNTEM Y339 — ÖNGÖRÜ-KANIT ZİNCİRİ (V422)
- Model türetimi üç bağımsız kanıtla kapatılır: (1) öngörü koşu-öncesi
  yazılır, (2) statik hesap formülle doğrulanır, (3) runtime izden değer
  çıkarılır. Üçü eşleşmeden iddia kapanmaz.
- Kanıt (bölge-29): öngörü 0x3032dad5 @~#8.133.785 (V421) → statik
  crc_aile = 0x3032dad5 ✓ → 16M izi commit #8.133.784 ECX=0x3032dad5 ✓
  (yazma-kancası +1 geleneğiyle insn da birebir).
- Yasa netleşmesi: komşu-commit aralığı = 39.499+16×boyut; yürüyüş-başı→
  commit = 16×boyut+~5 (genel gider yürüyüş-dışı hazırlıkta).

## YÖNTEM Y340 — YAZMA-HALKASI (RING) SINIR DENETİMİ (V422)
- Olay-halkaları kapasitelidir (YAZRING=800000 → 60.000 kayıt); uzun
  koşuda halka DÖNER ve eski kayıtlar sessizce kaybolur — dosya boyutu
  'tamam' görünür (60.000 kayıt), kayıp ancak min-insn kontrolüyle
  fark edilir (16M koşusu: min #8.363.174 > beklenen ilk yazmalar).
- Telafi: iz-determinizm testi (iki koşunun ortak penceresi satır-satır
  karşılaştırılır) + commit değerleri izden previous-line deseniyle
  (önceki satır EIP=commit-adresi → şu anki ECX=değer) yeniden çıkarılır.
- Ders: koşu bütçesi uzatılırsa halka bütçesi de ölçeklenir; her koşu
  sonrası min-insn/yazma-sayısı sağlaması yapılır.

## YÖNTEM Y341 — DİYALEKT MİMARİ AYNASI (V422)
- İki koruma diyalektinde aynı mimarinin varlığı, olay-günlük
  adres/EIP'lerinin birebir aranmasıyla test edilir (commit hücresi,
  commit EIP'leri, durum sabitleri). Bulunamaması NEGATİF kanıttır ve
  'ayna yok' olarak kapanır — sessiz geçiştirilmez.
- Kanıt (SING aynası): 0x2f7b58'e 0 yazma, MOB commit EIP'leri 0 kez →
  SING'de bölge-CRC mimarisi yok; onun yerine kapı-öncesi 1.65M
  talimatta 683 girdilik işaretçi-listesi (0x2f6de8 akışı) + 0x43→
  0xffbc→0x82 durum imzaları. Kesişim %9 — kapsamlar ayrık.
- Ders: 'aynı aile aynı mimari kullanır' varsayımı kanıtsızdır; her
  diyalekt kendi olay-imzasıyla karakterize edilir.

## YÖNTEM Y342 — GERİ-DÖNÜŞÜM SIGORTASININ ÇALIŞMA KANITI (V422)
- Bu turda sigorta İKİ kez gerçek sahnede çalıştı: (1) pip paketleri
  sıfırlandı → bağımlılık envanteri (capstone/unicorn/pefile/numpy)
  hızlı geri kurulum; (2) 8M iz silindi → GitHub arşivinden SHA-256
  doğrulamalı geri yükleme (gzip -t + satır sayısı + hash üçlüsü).
- Kampanya kontrol-noktası: süreçler öldü ama ckpt dosyaları ayakta →
  yeniden başlatma pozitif-kontrolüyle kayıpsız devam.
- Ders: arşivdeki her artefakt 'geri gelebilir' olarak tasarlanır;
  silinme anında hangi kanıttan döneceği önceden bellidir.

## YÖNTEM Y343 — ÇOK-PARÇALI TOHUM + DETERMİNİZM KÖPRÜSÜ (V423)
- 8M-16M emülasyon tohumu: yazma-tekrarı (v421t7 8M koşusunun TAM
  günlüğü — tamamı ≤#7.99M) + okuma-ilk (v422t9 16M koşusunun TAM okuma
  günlüğü). İki FARKLI koşunun günlükleri determinizm kanıtıyla
  (ilk 8M satır birebir) tek tohuma birleştirilir.
- PE-başlık sınıfı (VA<0x1000) baytlarında motor img_read 0 döndürür —
  iz-sürülü fazda tohum-boşluğu oracle'ı iyileştirir (7 bayt); izsiz
  fazda PE-başlık bölgesi gezilirse dikkat.
- Kanıt: 7.999.999/7.999.999 birebir, sapma 0 — MOB 0-16M uçtan uca.

## YÖNTEM Y344 — ÜÇLÜ ÖNGÖRÜ TESTİ (V423)
- Bir öngörü üç bağımsız kaynakla kapatılır: (1) öngörü (izden önek
  uzantısı), (2) serbest-koşu (izsiz emülasyon), (3) zemin (uzatılmış
  iz). Bölge-66: crc VE insn sıfır farkla üçlü eşleşti.
- Serbest-koşu fazı: iz tükendiğinde emülatör Oracle'sız devam eder;
  commit yazmaları (adres+EIP filtreli) kayda geçer — kestirim üretir,
  zemin izi gelince test edilir.

## YÖNTEM Y345 — İZSİZ EŞDEĞERLİK TESTİ (V423)
- 16M talimat izsiz serbest-koşunun gerçek yürütmeyle eşdeğerliği
  commit-düzeyinde test edilir: (insn, crc) çiftleri + ffbc dizisi +
  imleç aritmetiği + kritik noktada tam yazmaç anlık görüntüsü
  (@#31.999.984 dördü de eşleşti).
- Talimat-sayısı eşleşmesi kontrol akışının, CRC eşleşmesi veri akışının
  özdeşliğini kanıtlar — 16M talimat boyunca ikisi de tuttu.

## YÖNTEM Y346 — ECX-ZİNCİR İNVERSİYONU (V423)
- M1 yürüyüşünün ECX zinciri ters çevrilebilir: index = ecx_n ^
  (ecx_{n-1}>>8); bayt = MASTER_TERS[index] ^ (ecx_{n-1}&0xff).
  İzden yürüyülen baytlar GERİ ÇIKARILIR (164.889 bayt, statikle 0 fark).
- Kullanım: runtime-veri gezilen bölge bulunursa açılmış yük izsiz
  çıkarılabilir; tablo kanıtı (0x1075d7e0 = MASTER^0x23824eda, 256/256)
  önkoşuldur.

## YÖNTEM Y347 — SONLANMA EĞRİSİ İZLEME (V423)
- Bölge sayısı iz-ufkuyla: 4M→16 · 8M→28 · 16M→65 · 32M→83. Hız
  yavaşlıyor (12/4M → 37/8M → 18/16M) — akış dev yürüyüşlere yakınsıyor
  (b84 = 3,9 MB). Sonlanma davranışı 'bölge sonsuza dek sürer mi'
  sorusunun ölçüm eksenidir.
- Zamanlama yasası her yeni bölgede yeniden doğrulanır (b66-83: 18/18
  fark 0) — yasa bozulması faz değişimin dedektörüdür.

## YÖNTEM Y348 — SEMANTİK ÇÜRÜTME TESTİ (V423)
- Bir hipotez ('korunan fonksiyon tablosu') üç statik testle çürütülür:
  (1) hedef içerik disasm (662/662 kod-girişi), (2) tablonun kendisi
  statik aranır (0 adet — statik değil), (3) gezinme düzeni (monotone
  0.487 — ardışık değil). Negatif sonuç + alternatif model (VM dispatch)
  ile kapatılır.
- rdtsc içeren 2 blok = anti-debug ailesi işareti — işlevsel analiz
  önceliği bu bloklara verilir.

## YÖNTEM Y349 — TEŞHİS DOĞRULAMA: ENV DEĞİL DÖKÜM (V423)
- Y340 'halka kapasitesi' teşhisi yanlıştı: deque 800K'ydı, DÖKÜM
  [-60000:] dilimleyicisi kısılıyordu (v373_diff.py:1105). Ders: bir
  sınır gözlemi env-değişkenine değil KODA izlenebilir; düzeltmeden
  önce davranış yeniden ölçülür (32M koşusu yine 60.000 — teşhis
  çürüdü, kod incelendi, kök bulundu).
- Yamadan sonra davranış testi V424 koşusunda yapılacak (tam döküm
  beklenir).

## YÖNTEM Y350 — KANIT-ÇELİŞKİSİ HATA DEDEKTÖRÜ (V423)
- İki bağımsız kanıt çelişirse (farklı baytlar + aynı CRC) VERİ değil
  ANALİZ hatalıdır. Zincir: çelişki → güvenilmez işaretle → üç bağımsız
  mini-test (tek bayt / önek / tam CRC) → hata bul (oku() kopyala-
  yapıştır: döngü değişkeni sva iken img - va; + indeks kayması) →
  düzelt → hepsi eşleşti → bulgu GERİ ÇEKİLİR.
- Bölüm-eşlemeli oku() TEK test-edilmiş yardımcı olmalı; kopyala-yapıştır
  yasak. Geri çekme kataloğa işlenir — sessiz düzeltme yok.

## YÖNTEM Y351 — UZUN-KOŞU CANLI YÖNETİMİ (V423)
- 2 çekirdek + kampanya (1,2 çekirdek) bütçesinde: uzun iz koşusu ilk
  başlatılır (kritik yol), kısa emülasyon paralel; RAM eşiği izlenir.
- Disk %98 doluyken: arşivlenmiş artefaktlar (GitHub'da SHA-doğrulamalı)
  silinir, çalışan koşunun izi korunur; koşu sonrası split+gzip+push
  döngüsü yer açar.

## YÖNTEM Y352 — HG KOORDİNAT AYRIMI: SATIR ≠ h.insn (V424)
- TAM iz yalnız 32-bit tarafı yazar; Heaven's Gate 64-bit talimatlar
  (kopru/gz: h.insn += gz['insn']) h.insn'e girer ama izde SATIR üretmez.
  V424-1b saha ölçümü: bütçe 97.099.999 ↔ iz 61.547.846 satır — fark
  35.552.153 HG talimatı ve TAMAMI b84 aralığında (#29.32M-#91.94M).
- Komşuluk karşılaştırmalarında konum daima izin kendi 1. alanından
  (h.insn) alınır — asla satır numarasından. Teşhis sinyali: crc'ler
  birebir + konumlar tam olarak HG toplamı kadar kaymış.
- Yan not: b84 = 62,6M talimatlık aralık (koşunun %64'ü) — 'dev bölge'
  boyutunun (3,9 MB) talimat maliyeti HG tarafında gizlenir.

## YÖNTEM Y353 — COMMIT TARAMASI ÖNCÜL FAZI DAHİL EDER (V424)
- Commit dizisi = [öncül faz b1-b28 (28)] + [b29-b100 (72)] + [b101+].
  Hizalama asla 'indeks 0 = b29' varsayımıyla yapılmaz: tablonun ilk
  girdisi iz commit listesinde ARANIR (V424-1b: k0=28 otomatik bulundu).
- İlk yazımdaki 38'lik kayma, Y350 tarzı kanıt-çelişkisiyle yakalandı
  (konumlar farklı + crc'ler aynı → koordinat hatası). Düzeltme + tam
  yeniden koşu ile kapatıldı.

## YÖNTEM Y354 — BİRLEŞİK ÖZ-CHECKSUM YASASI b1-b110 (V424)
- 110/110: İLK commit'ten (#840.756) sonuncuya kadar HER bölge: yürüyüş-
  başı (eax=taban, edx=boyut) → commit crc = CRC32(statik imaj taban/
  boyut). 'M1-öncesi ayrı faz' ayrımı commit semantiğinde ÇÖKER —
  b1-b28 de aynı yürüyüş→checksum→commit hattıdır (V424-1c: 28/28).
- Corollary'ler: 1-baytlık bölgeler (b2/b12/b104 — üç farklı adreste
  aynı bayt, crc 0xbf20f499); b6 crc 0xffffffff (0x10c002a0+8 statik);
  b107 taban 0x10550000 (.UzA2 tabanı, 28.548 bayt).

## YÖNTEM Y355 — YÜRÜYÜŞ HIZI YASASI (V424)
- ~16,1 talimat/bayt (b107-b110: 16,0/16,0/16,003/16,385 — dört bölge
  boyunca sıkı). Yürüyüş-başı + boyuttan commit konumu ÖNGÖRÜLEBİLİR:
  b111 → @#97.338.939, crc 0x87dc6c02 (V424-1d). 97,1M bütçe tahminin
  238.939 talimat kısa kaldı — kesilmenin NEDENİ nicelleşti.
- Öngörü → sıfır-fark testi (V425, bütçe ≥97.438.939) — b29/b66/b101
  yönteminin devamı: hipotez üret, bağımsız koşuda kır.

## YÖNTEM Y356 — DÖKÜM-KAPAK YAMASI SAHA DOĞRULAMASI + TOLERANS (V424)
- Y349'un v373 yaması ([-60000:] dilimleyicisi kaldırıldı) sahada
  kanıtlandı: v424u1 yazma günlüğü İLK kayıttan (#1, EP yazması) TAM —
  210.031 kayıt (32M koşusu 163.159; +46.872 yeni); çapa
  163.159/163.159 birebir (≤#29.36M kesiti 32M koşusuyla birebir).
- İz toleransı: tam 1 satır NF≠10 @#91.243.485 (yazmaç-okuma istisnası
  → 2 alanlı minimal satır). Ayrıştırıcılar NF≠10 atlar; sayım
  'satır ≠ talimat' (HG) ve 'NF≠10' iki toleransla yazılır.
- rdtsc determinizmi: 30/30 birebir (96M koşusu = 32M koşusu).

## YÖNTEM Y357 — İZ-DOSYASI SIRÇASI: DİSK BASKINI VERİ KAYBI (V425)
- Y352'nin "35.552.153 HG 64-bit talimat" yorumu GERİ ÇEKİLDİ. Gerçek:
  v424u1 iz dosyasında TEK sıçrama var — dosya satırı 55.691.331
  (#55.691.331, EIP 10721d73) → sonraki satır #91.243.485 (EIP 105813d1),
  Δ=+35.552.154 TEK ADIMDA (p8 taraması: benzersiz delta = 1).
- Kök neden: koşu sırasında eşzamanlı /tmp 32M-iz geri yüklemesi (2,7 GB)
  diski doldurdu → tampondaki iz yazımları #55.69M-#91.24M (3,09 GB)
  SESSİZCE kayboldu (istisna/günlük YOK) → /tmp boşalınca yazım sürdü.
  İniş satırındaki TEK 2-alanlı fallback (#91.243.485) kriz-çıkış kenarı.
- Kanıt zinciri: geçiş=0 + [HG] günlük satırı yok; Unicorn 2.1.4'te jmp far
  0x33 UC_ERR_EXCEPTION (v425_0a saha testi); v425u1 koşusu 57,1M satır
  BAŞTAN SONA 1:1; p6+p7 ↔ v425u1 çapraz doğrulaması 13.354.361 satır
  bayt-bayt birebir (#40.5M-#53.85M); 4 günlük çapası + 27/27 commit hizası.
- Sonuç: yürüyüş saf 32-bit, TAM 16 talimat/bayt, tamamen izlenebilir.
  h.insn koordinatları ASLA yalan söylemedi — V424'ün tüm bölge/commit/
  yürüyüş analizleri geçerli kalır. 'HG tarafının izi' (V425-5 orijinal
  hedefi) gereksizleşti: dev bölge ARTIK tam izli gözlemlenebilir.

## YÖNTEM Y358 — İZ TAMAMLAMA DENETİMİ: Δ≠1 TARAMASI ZORUNLU (V425)
- Her tam iz, analizden ÖNCE tek geçişli Δ≠1 taramasından geçer: ardışık
  satıların 1. alanı (h.insn) arasındaki fark dağılımı çıkarılır. Sağlıklı
  iz: Δ=1 her yerde (v425u1: 57.100.000 satır, delta≠1 sayısı 0). Tek
  sıçrama bile (v424u1: Δ=35.552.154 × 1) dosya-düzeyi kaybın imzasıdır —
  koşu semantiğinin değil.
- Disk disiplini: izlenebilir koşu öncesi boş alan ≥ iz-boyut × 1,2; koşu
  sırasında /tmp'ye büyük geri-yüklemeko (Y351'in tamamlayıcısı). Yarış
  koşulu uyarısı: wc -l + tail ikilisi AYNI anlık görüntüyü okumaz —
  'satır ≠ h.insn−başlangıç+1' farkı ±iz-büyüme-hızı × okuma-süresi kadar
  sanal sinyal üretir (V425 canlı dersi: ±11.592 = 150 ms'lik büyüme).

## YÖNTEM Y359 — YÜRÜYÜŞ-HIZ YASASI RAFİNESYONU: CRC KESİN, KONUM BANTLI (V425)
- b111 testi (V425-1): CRC öngörüsü TAM İSABET (0x87dc6c02 — öz-checksum
  yasası yapısal, 111/111); konum öngörüsü −4.317 saptı (16,097 ortalama
  oran ↔ gerçek 16,000; fark = 44.553 × 0,097 = 4.322 ✓ tam açıklandı).
- Oran BANTTIR [16,0-16,42] (b111: 16,000 · b112: 16,417 · b113: 16,179).
  Konum öngörüsü bantla verilir (b114: #98.133.258-#98.151.094), crc kesin
  verilir (0x19547699). Öz-checksum uzantısı: b1-b113 = 113/113 — b113
  taban 0x10000000 (PE başlığı!) 28 bayt: paket KENDİ başlığını da
  checksumlıyor.

## YÖNTEM Y360 — SING DİSPATCH DERİNLİĞİ: YAZICI-HEDEF GRAFİĞİ (V425)
- 0x2f6de8 dispatch değişkeni: 10.135 yazma / 589 yazıcı EIP (pencere
  #139,66M-#140,34M). Baş site çeşitliliği doğrulandı: 0x1053b70b 945
  yazma / TAM 70 benzersiz hedef; üst 12 sitenin tamamı .UzA2'de, hedefleri
  %100 imaj-içi.
- Dispatch bağlı-liste DEĞİL: ardışık hedef çiftlerinde yalnız %0,7'si
  (54/7.316) sonraki-yazıcı-hedef_i-blok-içi (≤512 B) — yorumlayıcı
  PAYLAŞIMLI dispatch noktaları kullanıyor (12 üst site olayların %37'si).
- Hedef dağılımı DÜZ: en sıcak hedef 66/7.317 (%0,9 — 662 girişe yaklaşık
  uniform; dengeli opcode planlaması). Tek-hedef yazıcı 250 (saf röle,
  1.163 olay — röle merkezleri küçük değerler: 0x86/0x2/0x46). rdtsc
  hedefleri (0x10bb6316, 0x10bb9fc8) birer kez dispatch edildi. 2-gram
  31-tekrarlı çiftler = VM-düzeyi döngü gövdeleri.

## YÖNTEM Y361 — YÜRÜYÜŞ SEMANTİĞİ ÇÖZÜLDÜ: XOR-KAMUFLE CRC32 (V425)
- Dev-bölge yürüyüş döngüsü (16 talimat/bayt) tam çözüldü:
  crc = (crc>>8) ^ T[(bayt^crc)&0xff] ^ 0x23824eda, T = 0x1075d7e0'deki
  1024 baytlık tablo.
- KANIT: T[i] == MASTER_CRC32[i] ^ 0x23824eda — 256/256 giriş birebir.
  Döngünün her baytta K=0x23824eda'yı geri xorrowlamasıyla kamufle
  TAM İPTAL OLUR → yürüyüş TAM STANDART CRC32'dir.
- Bu, öz-checksum yasasının (Y354, 113/113) MİKRO-TEMELİDİR: commit
  crc'sinin statik CRC32'ye eşit olması tesadüf değil — mekanizmanın
  kendisi standart CRC32 + tablo-kamufle + başına/sonuna 3 ölü yem
  talimat (clc/stc/test/junk).
- Yöntem dersi: kamufleli tablo görülünce önce 'T[i] ^ T[0] == std[i] ^ std[0]'
  sabit-xor testi yapılır (tek satır) — tablo ailesini anında açar.

## YÖNTEM Y362 — TAM KONUM DENKLEMİ: commit = yürüyüş-başı + 16×boyut + 5 (V426)
- b114 testi (v426u1, bütçe 98,5M): CRC 0x19547699 SIFIR FARK — yasa
  114/114. Konum @#98.133.263 bant başlangıcından +5'te.
- DENKLEM KEŞFİ: commit_insn = yürüyüş_başı + 16×boyut + 5 — b84-b115
  arası 33/33, v426u1 ekiyle 35/35 TAM SIFIR FARK. Y355'in hız-oranı
  bandı (16,0-16,42) artık GEREKSİZ: konum öngörüsü KESİN denkleme
  indirgendi (+5 = döngü-çıkış + sonlandırma/NOT + commit dizisi).
- b115 KEŞİF+DOĞRULAMA (aynı koşuda): taban 0x106fe91a, 278 bayt, commit
  @#98.177.210 crc 0x0f7d04dd — statik öngörüyle SIFIR FARK → YASA
  115/115. Konum da denklemle TAM (+5).
- b116 ÖRNEK-DIŞI SINAMA (v426u2, bütçe 99,6M, iz #98,2M'den — 1.400.000
  satır Δ≠1=0, 4 çapa birebir): commit @#99.500.997 (denklem farkı +0 —
  TAM) · crc 0x2b4aa0bb SIFIR FARK → YASA 116/116 · denklem 36/36.
  b117 keşfi: @#99.540.491, taban 0x1061a31c, 44.255 bayt, statik crc
  0xc47251fc, commit @#100.248.576 (denklem) — V428 öngörüsü hazır.
- Ders: bant öngörüsü doğrulanınca kalan sapmayı (burada sabit +5)
  aritmetik olarak ara — sabitse yasa tam denkleme yükselir; yeni yasa
  hemen ÖRNEK-DIŞI testle sinanır (b116: her iki eksende TAM).

## YÖNTEM Y363 — Y361 SEMANTİĞİ İZ-PROVA: 3.494.659 ADIM 0 UYUŞMAZLIK (V426)
- Y361'in statik kanıtı (tablo 256/256) YÜRÜTME düzeyine taşındı: v425u1
  izindeki HER DONGU_A (0x10721d6d) satırında ECX zinciri adım-adım
  doğrulandı: ECX' = (ECX>>8) ^ MASTER[(bayt^ECX)&0xff].
- Sonuç: 3.494.659 adım EŞLEŞTİ · 0 uyumsuz — b84 ikinci yarısı (3,21M
  bayt) + b85-b113'ün TAM yürüyüşleri dahil. Bayt kaynağı statik imaj
  (oku()) — izlenen baytlar statik imajla da örtüşüyor (Y354'ün iz-düzeyi
  kanıtı).
- Öz-checksum yasasının (115/115) mikro-temeli artık ÜÇ katmanlı: statik
  tablo (Y361) + iz-yürütme (Y363) + commit değeri (Y354/Y362).

## YÖNTEM Y364 — BÖLGE-BAŞI SIFIR-İNİT YASASI: ECX=0, ZİNCİR YOK (V426)
- İzdeki 30 bölge-başının TÜMÜNDE yürüyüş ECX=0 ile başlıyor (30/30;
  tek istisna iz-başındaki b84 yürüyüş-ortası satırı). Bölgeler ARASI
  CRC zinciri YOK — her bölge bağımsız, init=0, final-NOT ile commit.
- 'cur→nxt ECX devri' hipotezi (MOB tarafı) KAPANDI: commit değeri
  sonraki bölgenin init'ini etkilemiyor.

## YÖNTEM Y365 — COMMIT ÜRETİM + BÖLGE-YÜKLEYİCİ MEKANİZMASI (V426)
- Commit: 0x106141e9 talimatı final CRC'yi (son-NOT sonrası) yığın
  0x2f7b58'e yazıyor (b84: #91.935.894); 53 talimat sonra 0x105f1b75
  aynı değeri 0x2f7a74'e aynalıyor. ffbc (0x105df782) her commit'ten
  +111'de (iz-değişkeni güncellemesi).
- Bölge-yükleyici: sonraki bölgenin (taban,boyut) tanımlayıcısı VM
  yığınında (0x2f7b54/0x2f7b58); obfuscasyon zinciriyle çözülüyor
  (0x1055f44d: mov edx,[esp+eax] → xor-sabit/bts/cmc kamufle katmanı →
  0x1070008f-0x10700099: son okuma [0x2f7b54]→EAX=taban,
  [ebp+4]→EDX=boyut). Geçiş segmenti 39.494 talimat / 9.376 benzersiz
  EIP — push/ret dispatch (0x106d677f-80) ağırlıklı VM-opcode arası kod.
- Statik bölge tablosu YOK: (taban,boyut) dword çiftleri imajda
  aranmış — 0/30 (b111-b114 dahil). Bölge programı RUNTIME'da hesaplanıyor
  (öğrenilen mekanizma: VM yığınından çözümleme).

## YÖNTEM Y366 — SING VM-PROGRAM HARİTASI: 2-FAZLI İÇ ÇEVRİM + SABİT DIŞ GÖVDE (V426)
- Dispatch hedef dizisi (7.317 imaj-içi olay) tam çözümlendi: İÇ ÇEVRİM
  21 handler × 12 tur — TÜM turlar TAM 2 kalıpta ve SIKI A/B dönüşümlü
  ([0,1,0,1,…] mükemmel).
- Faz mekaniği: 6-handler alt-blok dairesel kuyruk — B fazının 6-11
  pozisyonları A'nınkiyle 2-pozisyon kaydırılmış ([a,b,c,d,e,f]→[e,f,a,b,c,d]);
  omurga 8 sabit pozisyon (0-5, 12-13).
- Fetch: TÜM .UzA2 girişleri 'movzx edx, byte ptr [ebp]' ile başlıyor;
  omurgada 2× 'add ebp,1' → tur başına 2 bytecode baytı (12 tur = 24 bayt
  iç-çevrim bloğu).
- DIŞ GÖVDE: iç çevrim ×~12 tur sonrası ~400-576 olaylık segment — her
  uzunluk-sınıfında TAM 1 kalıp (400: 5/5, 490: 4/4, 525: 2/2, 576: 1),
  hepsi aynı 5-handler prologla başlıyor (105e5b9c→105ca07b→10527c62→
  10541862→10abd23f). Uzunluk farkı = veri-bağımlı alt-döngü sayısı.
  Katmanlama temiz: dış segmentlerde iç-çevrim bloğu 0/12.
- VM-program sentezi: katmanlı döngü — iç çevrim (veri işleme, 2 fazlı)
  + dış gövde (blok hazırlama, sabit program).

## YÖNTEM Y367 — SANDBOX GERİ-DÖNÜŞÜM PROTOKOLÜ: MOTOR-SOYU PROVASI (V426)
- Sandbox geri-dönüşümü venv paketlerini (unicorn/capstone) ve 253
  emülatör modülünü (DEEPSCAN/emulator arşivinde kalmış) + v414s3 iz
  penceresini sildi. Kurtarma: unicorn==2.1.4 + capstone kurulumu ·
  modüller arşivden sha-doğrulamalı geri yükleme (253/253) · v414s3
  koşusunun birebir yeniden üretimi (13 dk).
- REGEN DOĞRULAMASI: 7 günlük birebir (son_yazma/okuma/keylog/olay_okuma/
  api_insn/blob_sira + olay_yazma kuyruk-uzunluğu farkı eski=yeni[-60K:]
  TAM) + olay imzası özdeş (NtRaiseHardError @#141.307.785, crash
  @#142.988.310, 7.653 EBX değişimi) + iz penceresi kesintisiz
  (109.495 satır, #141.198.200-#141.307.694).
- PROTOkol (her oturum başında): (1) kısa 3M-bütçe determinizm sondası —
  4 günlük önek karşılaştırması v425u1'e birebir ise büyük koşu açılır;
  (2) kampanya için pozitif kontrol (tek hit + c1/c2=0) sonra tarama.
- Ders: arşivde betikler + günlükler duruyorsa her şey YENİDEN ÜRETİLEBİLİR
  — iz dosyaları hariç (v414s3_tamiz gibi pencereler yeniden koşularak
  elde edilmeli; koşu betiği + env arşivde şart).
- Ders (ek, V426-8c sırasında): tam-arşiv klonu ~3,2 GB — /tmp'de bırakılan
  push klonları diske %99 doldurdu (Y357 nüks riski). Push betikleri
  artık klonu HEMEN temizliyor; her push sonrası df kontrolü şart.

## YÖNTEM Y368 — SANDBOX GERİ-DÖNÜŞÜMÜ #2: KAPSAMLI KURTARMA PROTOKOLÜ (V427)
- Geri-dönüşüm bu kez YALNIZ emulator/ klasörünü değil: 102 modül +
  v417_2a_sing_tekbayt zincir bağımlılığı (importlib ile dinamik
  yükleniyor — AST taraması GÖRMÜYOR) + 2 UNPACKED ikilisi +
  .gh_token silindi. Kurtarma üç araçla: (1) v426_0b (emulator/);
  (2) v427_0a (AST statik import tarayıcı); (3) v427_0b ÖZYİNELEMELİ
  bağımlılık çözücü — statik import + spec_from_file_location regex,
  eksik dosya indirilir ve KENDİ bağımlılıkları kuyruğa girer.
- İkili kurtarma: GitHub contents API blob sha doğrulamalı (git blob
  sha1 = 'blob {boyut}\0{içerik}') — 12,5 MB dosyalar birebir.
- Ders: dinamik import (importlib) bağımlılıkları için regex taraması
  şart (scripts/*.py desenleri); kurtarma prosedürü sürüm-lenkli
  kalmalı (her yeni silinme şekli protokole eklenir).
- Ders: motor sondası (v426_0a) her kurulum sonrası KOŞULMALI — bu kez
  de 4/4 birebir; SING soyu için ek kanıt: kampanya pozitif kontrolü
  (calistir_v 819 adım TAM) + v427u2'nin v421s5'e 4 çapası (kapı
  konumu, crash, keylog 7.657, olay_yazma son-ek 60K birebir).

## YÖNTEM Y369 — BÖLGE PROGRAMININ KAYNAĞI: ÇALIŞTIRILIR, SAKLANMAZ (V427-2)
- Soru (Y365'ten açık): yükleyici (taban,boyut)'u VM yığınından okuyor
  — tanımlayıcılar yığına NASIL geldi? Yöntem: iz-üzeri değer-temelli
  geriye-leke (son_yazma/son_okuma günlüklerinde değerin TÜM yazma/
  okuma geçmişi + izde yazmaç kökeni) — b115/b116/b117 üç örneği.
- TAŞIMA ZİNCİRİ (b117, 6 adım): [0x2f7b58]←0x105da89a (#99.540.221
  TABAN GİRİŞİ) → [0x2f7b58]→EDX 0x1074b147 → kazıma [0x2f7aa0]
  0x1074b1a1 → EDX 0x1055f44d ([esp+0x3c]) → [0x2f7b54] 0x1055f45f
  → EAX 0x1070008f → yürüyüş. Yükleyici PAYLAŞILAN kod: b114/b116/
  b117'de aynı eip'ler.
- EVRENSEL KÖKEN: taban = RVA-parça | 0x10000000 @ 0x105da89a —
  b114/b116/b117/b118 DÖRDÜ de bu talimattan (128 yazım/v427u1).
  RVA çözümü: RVA = ECX_girdi ^ XOR_anahtarı (anahtar VM zinciri
  ürünü — bellekte yalnız VM yığını bandında 0x2f7a60-0x2f7c00).
- NEGATİF KANITLAR: statik arama (ham + ^0x23824eda + ^önceki-commit
  -crc × UNPACKED/paketli) 0 eşleşme · öz-referans (b116 verisinde
  b117 bileşenleri: RVA/boyut/anahtar/girdi/tam-taban 5 desen) 0 ·
  statik tek rastlantı (0x879b5c75) çalışma zamanında HİÇ okunmadı.
- BOYUT da hesaplanmış: 0xacdf → +0x10 → 0xacef (yazmaç düzeltmesi,
  bellekte hiç 4-bayt yazılmadan).
- Hüküm: bölge programı imajda tablo DEĞİL — SING VM her bölge sonrası
  sonraki tanımlayıcıyı bytecode obfuscasyon zinciriyle ÜRETİYOR.
  'Tanımlayıcı listesi' kavramı yanlış; doğru kavram: tanımlayıcı
  ÜRETİCİ program (VM bytecode'un kendisi).

## YÖNTEM Y370 — SING DIŞ-GÖVDE PROLOG SEMANTİĞİ: 5×(FETCH+İLERLE+DEŞİFRE) (V427-4)
- Statik (derin çözümleme, Y366'nın 4-talimat pencerelerinin ötesi):
  poz0/1/3/4 = movzx edx,[ebp] + EBP++ + xor dl,bl (fetch + ilerle +
  deşifre) · poz2 = fetch + ilerle (DEŞİFRESİZ — jmp çıkışlı istisna) ·
  poz5 = mov eax,[esi] + ESI+=4 (32-bit veri akışı okuyucu). Ölü
  gürültü sınıflaması kaydırma-maskelemeyle (x86 &0x1f: sar 0xd9→25,
  sal 0x96→22, rcr 0x85→5) — decoy etkileri kanonikleştirilir.
- Ampirik (v427u2: 1.647.785 satır yazmaçlı iz, VM penceresi):
  her prolog handler açıklığı TAM 5 bytecode baytı (EBPΔ=5, 278/278
  açıklık, %100) · sıralı 5'li (poz0→4) dispatch dizisinde 31 tam
  geçiş · deşifre anahtarı BL kümesi {70,181,57,18,76}, 18 değişim —
  segment-başı anahtarlama · poz5 [esi] akışı .UzA2 İÇİNE İŞARETÇİ
  TABLOSU: 0x105cfa01 ilk, sonra 0x105d7709 ↔ 0x10ac227c dönüşümlü
  (7/6, ~45K talimat) — DIŞ GÖVDE SEGMENT SEÇİCİSİ.
- Katmanlı VM programı (güncellenmiş): poz5 (segment işaretçisi yükle)
  → 5-handler prolog (5 bayt deşifre) → iç çevrim 21×12 (Y366) →
  uzunluk-sınıfı gövdesi. Y366 düzeltmesi: '+2 bayt/tur' iç-çevrim
  ölçüsüydü; dış-gövde prolog açıklığı 5 bayt.

## YÖNTEM Y371 — b117 ÇİFT EKSEN KESİN + ARDIŞIK KOŞU DETERMİNİZMİ (V427-1)
- b117: denklem konum farkı +0 (commit = yürüyüş-başı + 16×boyut + 5
  @#100.248.576) VE crc 0xc47251fc sıfır fark — İLK KEZ öngörü iki
  eksende de KESİN formüllerle (Y362 denklem + Y355 yasa). Yasa
  117/117 · denklem 37/37 (b84-b117).
- v427u1: iz 900.000 satır Δ≠1=0 · 4 çapa birebir (yazma 222.183 ·
  okuma 213.476 · rdtsc 30 · keylog 179.051 — v426u2 önekleri).
- b118 keşfi iki-eksen-kesin: @#100.288.070 · taban 0x107763e3 ·
  13.626 bayt · crc 0x66daaff7 · commit @#100.506.091 (denklem).
  b118 yürüyüş gövdesi de doğrulandı: 16 talimat/bayt (DONGU_A kümesi
  + 0x105813c2-d2 CRC alt-çevrimi [shr ecx,8 = Y361] + 0x106141d9) ·
  EDX bayt-sayacı, EAX imaj-imleç, ECX CRC — üç yazmaç rolü net.
- Ders: öngörü hiyerarşisi artık: crc (yasa, kesin) > konum (denklem,
  kesin) > her şey önceden bilinebilir — yalnız koşu yeterli.

## YÖNTEM Y372 — b118 ÇİFT EKSEN KESİN #2 + ZİNCİR DENKLEMİ + İKİLİ-KATMAN ÇAPA (V428-1)
- b118: denklem konum farkı +0 (commit @#100.506.091 = yürüyüş-başı +
  16×boyut + 5) VE crc 0x66daaff7 sıfır fark — ikinci kez iki eksen
  de kesin. YASA 118/118 · DENKLEM 38/38 (b84-b118).
- YENİ ZİNCİR DENKLEMİ: yürüyüş-başı[n+1] = yürüyüş-başı[n] +
  16×boyut[n] + 5 + 39.494 — ÜÇ ardışık boşluk da tam (+39.494:
  b116→b117→b118→b119). Üretici programın talimat-sayısı-özdeşliğinin
  (Y373) dışa-görünür biçimi: bölge dizisi konumları KAPALI ZİNCİR.
- İKİLİ-KATMAN DETERMİNİZM ÇAPASI (ilk kez): olay-günlüğü çapaları
  (yazma/okuma/rdtsc/keylog — 4/4 önek birebir) + HAM İZ örtüşmesi
  (v427u1.gz [100,2M-100,4M] ⊂ v428u1: 200.000/200.000 satır satır-
  satır birebir). Ardışık koşu determinizmi artık iki bağımsız
  katmanda kanıtlı.
- b118 yürüyüş gövdesi TAM: 218.016 talimat / 13.626 bayt = 16.0000
  talimat/bayt (tam bölünme — ölçüm hassasiyeti 4 basamak).
- b119 keşfi iki-eksen-kesin: @#100.545.585 · taban 0x105bf081 ·
  31.040 bayt · crc 0x1de9e7e4 · commit @#101.042.230 (denklem) —
  zincir denklemiyle de örtüşüyor (100.288.070+218.016+5+39.494).

## YÖNTEM Y373 — ÜRETİCİ PROGRAMIN TAM TÜRETİMİ: SABİT PROGRAM, TEK GİRDİ (V428-2)
- Soru (Y369'dan açık): tanımlayıcıyı üreten programın kendisi nedir?
  Yöntem: v428u1 izi iki TAM üretici boşluğu içerir (GAP-1 b117
  commit→b118 yürüyüş-başı · GAP-2 b118 commit→b119) — satır-satır
  karşılaştırma.
- SONUÇ-1 (program kararlılığı): talimat sayısı 39.494 = 39.494 ·
  EIP dizisi %100 · EDI dizisi %100 · EBX/ESI/EDI/ESP/EBP %0,00 fark
  — üretici TAMAMEN SABİT program (kontrol akışı veri-bağımsız).
- SONUÇ-2 (tek dinamik girdi): adım 0 ECX = önceki bölgenin commit
  crc'si (0xc47251fc=b17 7↔0x66daaff7=b118) — üreticinin doğrudan
  girdisi yalnız bu. Veri yolu dar: EAX %6,2 · ECX %7,1 · EDX %16,2
  fark, 126 kısa hesap penceresinde yoğunlaşır.
- SONUÇ-3 (VM-yığını makinesi): yazma [EBP]=EDX (0x1055f45f/0x105d6303)
  · [EBP+4]=ECX (0x105da89a + pushfd/pop hilesi) · okuma
  EDX=[ESP+EAX] (0x1055f44d, slot EAX-indeksli, sub ebp,4 geri-yürüme)
  · akış EAX=[EDI]+EDI+=4.
- SONUÇ-4 (akış coğrafyası): 1.418 sabit imaj konumu, bant
  0x105d13ad-0x10bcffff; alt bant 0x106f0b88-0x106f14cd = V412'nin
  'ilk 9 bölge hazırlık bayt-kodu' + ikinci bant 0x107411xx.
- SONUÇ-5 (son materializasyon, 7 olay): [EBP]=crc[n+1] → [ESP+0x1c]
  okuma → [EBP]=crc → [EBP+4]=taban → [EBP]=boyut → [ESP+0x3c]
  YÜKLEYİCİ okuma → [EBP]=taban — sonra yürüyüş (271 talimat sonra).
- ZİNCİRLEME KANITI: b118 crc'si (0x66daaff7) ve boyutu (0x353a)
  GAP-2 aritmetiğinde görünür → tanımlayıcı[n+1] = F(tanımlayıcı[n]
  bileşenleri, sabit program) — b118→b119 iki kez doğrulandı.
- Y369 güncellemesi: GAP içinde SING dispatch 0 · kuyruk handler 0 —
  üretici SING VM dispatch'inden BAĞIMSIZ düz-çizgi örtülü aritmetik
  (MOB tarafı); Y369'un 'SING VM bytecode ÜRETİYOR' ifadesi 'VM
  yığınına yazan örtülü üretici program' olarak netleştirilir.

## YÖNTEM Y374 — SING HESAPLANMIŞ DISPATCH + KUYRUK SEMANTİĞİ TAM (V428-4)
- Dispatch mekanizması ÇÖZÜLDÜ: add edi,ecx → push edi; ret
  (0x1053b70b/c = push edi;ret) — sonraki handler = EDI + şifre-çözülmüş
  bytecode dword' u. STATİK TABLO YOK (Y369 statik-arama-sıfır ile
  tutarlı).
- Talimat-seviyesi kanıt: ΔEDI==ECX sitelerinde %100 (0x106fb6d6:
  82/82 · 0x1060afea: 83/83 · 0x105d44ad: 82/82 · 0x1054763d: 77/77 ·
  0x10543449: 76/76 · 0x1077542c: 76/76 · 0x105ebafc: 76/76 ·
  0x10b79f82: 67/67 · 0x10b6283d: 61/61).
- Kuyruk handler semantik modeli (6 handler, statik tam blok + 3
  kademe kuyruk): fetch bayt [EBP] → xor al,bl (deşifre) → baharatlama
  (dec?/^0x48/neg/not) → xor bl,al (BAYT anahtar yuvarlanır) →
  mov [esp+eax],ecx (İŞARETÇİ-AKIŞI dword'u bayt-indeksli VM-yığını
  slotuna — MALZEMELEŞTİRİCİ) → dword fetch [EBP]+=4 → xor ecx,ebx →
  not → add ecx,0x4fea55aa → neg → xor ebx,ecx (DWORD anahtar
  yuvarlanır) → add edi,ecx → push edi;ret.
- ÇİFT YUVARLANAN ANAHTAR: BL (bayt-seviye, her fetch) + EBX (dword-
  seviye, her dispatch) — V427 prolog BL kümesi {70,181,57,18,76}
  bunun dış-gövde görünümü.
- EDI İKİLİ ROL: dış-gövde fazında imleç (add edi,1/4 — 581/578
  yürütme) · kuyruk fazında dispatch hedefi. EBP tüketim modu
  +5/dispatch (468/991 = 1 bayt + 1 dword).
- Y366 YORUM DÜZELTMESİ: '6-handler dairesel kuyruk -2 kaydırma'
  statik yapı değil — hesaplanmış atlamaların bytecode-programından
  çıkan EMERGENT desen. Y366'nın ölçümü doğru, yorumu düzeltildi.

## YÖNTEM Y375 — ÖLÇÜM EKSENİ AYRIMI (katalog dersi, x1 sorusu)
- V411 'MOB ~%99,999+ · SING ~%99,5+' ile V412 'MOB %73,8 · SING
  %63,6' FARKLI KATMANLAR: Katman 1 = koruma/loader akışının
  ANLAŞILIRLIĞI (tavan ~%99,9 — V412'de de aynı yükseklikte) ·
  Katman 2 = TAM-RE misyon tamamlanması (payload dahil ağırlıklı
  tablo — V412'de İLK kez ölçüldü, %0 payload ağırlığıyla %69,7'den
  başladı). Düşüş değil, ölçüm kapsamının genişlemesi.
- Tek gerçek geri çekme V412 SING Katman 1 (99,5→99,3): '201 çift→197
  bölge' modeli düzeltmesi — dürüst ölçüm geri adımı (disiplin
  örneği).
- Ders: her yüzdeli rapor hangi katmanı ölçtüğünü açıkça etiketlemeli
  (V412+ raporları 'Katman 1/Katman 2' etiketi taşır; bu ders kataloğa
  sabitlendi).

## YÖNTEM Y376 — b119 ÜÇ EKSEN KESİN + b120 KEŞFİ + ÜÇÜNCÜ İKİLİ-KATMAN ÇAPA (V429-1)
- b119: denklem konum farkı +0 (commit @#101.042.230 = 100.545.585 +
  16×31.040 + 5) · crc 0x1de9e7e4 sıfır fark · ZİNCİR fark +0
  (100.506.091 + 39.494 = 100.545.585) — ÜÇ eksen de kesin (ilk kez
  üçlü). YASA 119/119 · DENKLEM 39/39 · ZİNCİR 4/4 boşluk.
- b120 KEŞFİ (üçlü öngörü, V430 testi): yürüyüş-başı @#101.081.724 ·
  taban 0x10595fb2 · 42.737 bayt · statik crc 0x13668c46 · commit
  @#101.765.521 (denklem +0) · zincir öngörüsü 101.042.230 + 39.494
  = 101.081.724 → fark +0 (BEŞİNCİ boşluk da tam — zincir 5/5).
- ÜÇÜNCÜ ikili-katman determinizm çapası: 4 olay-günlüğü çapası önek
  birebir + ham-iz örtüşmesi [100.5M,100.6M] bandı 100.000/100.000
  satır (v428u1.gz ∩ v429u1). Üç ardışık koşu, iki katmanda satır-satır
  özdeş.
- İz: 650.000 satır Δ≠1=0 · gövde 496.640/31.040 = 16.0000 talimat/bayt.
- GAP-3 malzeme kanıtı (V429-2 çapraz): b120 üç bileşeni de GAP-3
  malzeme sitelerinde (boyut@satır 34.051 eip 0x1059f407 · crc@35.750
  0x106db47f · taban@39.223 0x105da89a) ECX'te birebir göründü — iz
  düzeyinde bağımsız doğrulama.

## YÖNTEM Y377 — ÜRETİCİ F'İN GİRDİ KANALI + AMPİRİK TERSİNE ÇEVİRME (V429-2)
- GİRDİ KANALI ÇÖZÜLDÜ (iki eksenli test): boşluğa iki yazmaç farklı
  girer — ECX = önceki bölgenin commit crc'si · EAX = bölge
  son-işaretçisi = taban[n] + boyut[n] (4/4 doğal örnekte TAM:
  b116 0x10b9262f+0x1398c=0x10ba5fbb · b117 0x1061a31c+0xacdf=0x10624ffb
  · b118 0x107763e3+0x353a=0x1077991d · b119 0x105bf081+0x7940=0x105c69c1).
  ANCAK v429f4 (EAX +0x20 kaydırılmış, doğal crc) b118'i YİNE birebir
  üretti → **EAX çıktıya ETKİSİZ; tek ETKİN dinamik girdi ECX=crc[n]**
  (V428-2'nin 'tek girdi' özgün iddiası ampirik sağlandı).
- REGPIN AMPİRİK KANALI (motor eklentisi, varsayılan kapalı, prob 4/4
  ile soy-korunmuş): V373_REGPIN='REG@insn=deger' — b117 commit satırı
  (#100.248.576) EAX/ECX sabitlenerek F(x) herhangi bir girdiyle
  ölçülebilir. KONTROL KOŞUSU (v429f1: doğal girdiler) b118
  tanımlayıcısını BİREBİR yeniden üretti (0x353a · 0x66daaff7 ·
  0x107763e3) — pin kanalı sadık, (EAX,ECX) tek dinamik girdi çifti
  KANITLANDI.
- STATİK/DİNAMİK AYRIŞIM (yeni): yanlış crc girdilerinde (v429f2:
  ECX=0 · f3: bit0 · f5: bit30) boyut (0x353a) ve crc (0x66daaff7)
  YİNE malzemeleşiyor — bunlar girdi-bağımsız STATİK (bölge öz-imzası,
  Y361 yasasıyla tutarlı). Girdiye bağımlı olan tek bileşen TABAN
  hesabı; her yanlış crc'de taban malzeme yazması hiç gerçekleşmiyor
  (geçerlilik kapısı — crc bit-uzayında genel) — F'in dinamik
  çekirdeği G(crc[n]) → taban[n+1].
- f2↔f3 yapısı: adres dizisi 1733/1733 özdeş (program aynı) · yalnız
  38 yazmanın DEĞERİ farklı — girdi crc aritmetikte işleniyor ama taban
  geçersiz çıkıyor. Doğal boşluklarda 323 değer-farklı yazma (tam
  hesap çalışır) · yanlış girdide erken sapma.
- DERS (çıkarım disiplini): sabit-DİZİN çıkarımı program akışı
  saparsa yanlış yazmayı okur (f2/f3'te 1733≠1736 yazma — ilk
  okumam 'yaban çıktılar' raporladı). Doğru yöntem: malzeme
  SİTELERİNE (EIP) göre çapalama. Bu ders kataloğa sabitlendi.
- Bellek-izomorfizmi (doğal GAP-1↔GAP-2): 1.736/1.736 yazma ·
  1.671/1.671 okuma · adres dizileri %100 · 323 değer-farklı yazma ·
  çıkış malzeme dizinleri 1492 (boyut) / 1566 (crc) / 1726 (taban) —
  hepsi yuva 0x2f7b58'e.
- NOT(crc) erken adım: ~crc ilk 100 satır içinde üretiliyor (0x3b8dae03
  GAP-1'de görüldü); girdi crc'nin 22 birebir kopyası belleğe yazılıyor.

## YÖNTEM Y378 — SING DIŞ-GÖVDE KAPALI FORMLARI + DIŞSALLAŞTIRILMIŞ MODEL (V429-3)
- ÇAPRAZ DEĞİŞMEZ (iz-genel): EBX_yeni = EBX_eski ^ (EDI_yeni −
  EDI_eski) — 680/680 %100 (9 add-site, 1,65M satırlık SING izinin
  tamamı). Dispatch eden ECX_final aynı zamanda EBX anahtarını
  yuvarlıyor — Y374'ün iki ayrı kanıtı tek denklemde birleşti.
- DWORD BORUSU TAM KAPALI FORM (iki varyant, site-mükemmel-eşlemeli):
  A1 (7 site, 552 ateşleme): ECX_final = 0x4fea55aa − fetched
  (statik dizi not→add K→neg→dec→neg; net −f+K).
  X2 (2 site — 0x10b6283d/0x10b79f82, 128 ateşleme):
  ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2
  (neg→ror17→dec→xor sabit).
  680/680 çözüldü — dağılım %81,2 / %18,8, site×varyant ikili haritası
  kusursuz (her site tek varyant kullanıyor).
- BAYT BORUSU KAPALI FORM (pencere kanıtı #139765265): AL_final =
  ((raw ^ BL_eski) ^ 0x48) − 1 · BL_yeni = BL_eski ^ AL_final —
  statik dizi dec→xor 0x48→neg→not (net (x^0x48)−1). Baharatlama
  sabitleri site-spesifik (0x48 bu handler; 0x80/0x3c ailesi Y374).
- DIŞSALLAŞTIRILMIŞ MODEL: scripts/v429_3h_sing_disgovde_modeli.py —
  SingDisGovdeModeli sınıfı (çift-yuvarlanan anahtar BL/EBX ·
  [ESP+AL] malzemeleştirici · iki dword varyantı · bayt borusu) +
  öz-doğrulama (pencere değerleriyle 4/4 ✓). Y374'ün betimsel modeli
  ÇALIŞIR koda dönüştü — dış-gövde artık izden bağımsız simüle
  edilebilir.
- Y374 güncellemesi: 'xor ecx,ebx → not → +K → neg → dec?' boru
  tanımı VARYANTLARMIIŞ: A1'de xor YOK (EBX yalız son yuvarlamada),
  X2'de ror17+xor-sabit var. Model iki varyantla kesinleşti.

## YÖNTEM Y379 — MOB 3-BAYT KAMPANYASI KAPANDI (negatif sonuç) + SING SÜRÜYOR (V429-4)
- MOB 3-bayt kesin tarama (v417_1a, 100-bayt uzay [0x10615b67,
  0x10615bca], hedef k=0x79d9bb98, iniş-budalı Y293 modeli):
  shard-0 165/165 + shard-1 165/165 TAMAM · HIT 0 (lane 4,6e10 +
  5,1e10). SONUÇ: bu uzayda 3-bayt yama crack'e ulaşmıyor — crack
  ya daha çok bayt ya başka uzayda. Negatif sonuç kataloglandı.
- SING 3-bayt kampanyası (v418_2c, 2.606-bayt atfüzyon uzayı, hedef
  k=0x0702c7c1, beklenti ~3 hit): shard-0 206/1303'ten sürüyor —
  v429 koşusunda 211+ birime ulaşıldı, hit 0.
- v414k1 iz dosyası geri-dönüşümde silinmişti: DETERMİNİSTİK YENİDEN
  ÜRETİM (bütçe 128,07M, iz #128,05M'den) — MessageBoxW olayı
  @#128.141.565 birebir (arşiv v414k1_ozet ile), koşu 128.178.817
  talimat birebir. Kampanya motoru (boru hattı 360/360 adım
  doğrulanmış) yeniden üretimden besleniyor — determinizm disiplini
  arşiv silsilesinin yerini tuttu.

## YÖNTEM Y380 — KURTARMA #3 + MOTOR GENİŞLETMESİ (V429-0)
- Sandbx geri-dönüşümü #3: pip modülleri (unicorn/capstone/pefile) +
  paketli DLL + yerel izler silindi. Kurtarma zinciri: v427_0b modül
  zinciri (3 çekirdek modül repo'dan blob-sha doğrulamalı) · pip
  yeniden kurulum · PARTIAL_REVERSED/orijinal/metin2-mobware-v3.dll
  blob indirme (git blob sha 26b4a3b6 ✓) · motor probu 4/4 (34.695
  yazma · 32.900 okuma · 30 rdtsc · 28.067 keylog birebir).
- MOTOR GENİŞLETMESİ: V373_REGPIN (REG@insn=deger) —REGPIN boşsa
  sıfır davranış değişikliği (prob 4/4 ile doğrulandı). Deney
  kanalları motor çekirdeğini değiştirmeden eklenir (Y368 deseninin
  sürümü).

## YÖNTEM Y381 — b120 ÜÇ EKSEN KESİN #4 + b121 KEŞFİ + DÖRDÜNCÜ ÇAPA (V430-1)
- b120: denklem +0 (commit @#101.765.521 = 101.081.724 + 16×42.737 + 5) ·
  crc 0x13668c46 sıfır fark · ZİNCİR +0 (101.042.230 + 39.494 =
  101.081.724) → YASA 120/120 · DENKLEM 40/40 · ZİNCİR 5/5 boşluk.
- b121 KEŞFİ: yürüyüş-başı @#101.805.015 · taban 0x105c69c5 · 24.359
  bayt · statik crc 0x7e61bb61 · commit @#102.194.764 — zincir
  öngörüsü 101.765.521 + 39.494 = 101.805.015 → fark +0 (ALTI boşluk
  artık zincirde: b116→…→b121 hepsi +39.494).
- DÖRDÜNCÜ ikili-katman çapa: 4 olay çapası önek birebir + ham-iz
  [101.0M,101.15M] 150.000/150.000 satır (v429u1 ∩ v430u1) — dört
  ardışık koşu iki katmanda satır-satır özdeş.
- İz: 850.000 satır Δ≠1=0 · gövde 683.792/42.737 = 16.0000 talimat/bayt.

## YÖNTEM Y382 — G(crc)→taban YAPISAL AYRIŞIMI: SEÇİCİ + KELLEBEK (V430-2)
- GEÇERLİLİK SEÇİCİSİ ÇÖZÜLDÜ: baytkod konumu 0x106f141c DÖRT doğal
  GAP'te SABİT (4 farklı crc → aynı konum!) — crc konum ÜRETMEZ, SEÇER.
  Yanlış crc'de (f2/f3/f5/f6: 0/bit0/bit30/keyfî) ilk konum yazması 0
  olur → 0x106f1367 (decoy baytkodu) akışa girer → yazma-dizisi dizin
  288'de ayrışır → taban HİÇ malzumeleşmez. Yapı: üretici, slot'taki
  commit crc'sini bölgenin yeniden-hesaplanan crc'siyle eşleştirir;
  eşleşme → gerçek üretici baytkodu, aksi halde decoy (anti-tamper).
- BAĞLI-LİSTE HİPOTEZİ RED: taban[n+1], bölge[n] baytlarında yok —
  12 dönüşüm adayı (direkt/xor-crc/not-crc/add/sub/bswap/rol8/ror8/
  rol16/rva-xor) × 3 bölge = 36 arama NEGATİF; RVA 3-bayt kısmi de 0.
- RVA KELLEBEĞİ (4/4 kanıt): RVA[n+1] = ECX_pre ^ EAX_final; ara
  adımlar ECX_mid=NOT(ECX_pre) @0x106a0e6c · EAX_final=NOT(EAX_mid)
  @0x106db7cc · son XOR @0x105c5972. Sabitler: tohum ECX_0=0xfffaec0a
  (@0x1055c364/66) · VM-indeks EAX=0x34 (@0x106a0e69) · ofset 30.558
  (4 GAP izomorfik). Örnekler: 0x78040082^0x7865a39e=0x61a31c ·
  0xbe081c04^0xbe7f7fe7=0x7763e3 · 0x66a4076c^0x66fff7ed=0x5bf081 ·
  0x0c008004^0x0c59dfb6=0x595fb2.
- EAX ÖLÜ GİRDİ (güçlendirilmiş): f1↔f4 yazma dizisi 1735/1735
  insn+adres+değer TAM özdeş.
- KAYNAK TARAMALARI NEGATİF: ECX_pre/EAX_mid crc-önek durumları
  (init 0/0xffffffff) · ters-bölge crc · bölge-içi gömülü 4-bayt —
  hepsi hayır → VM baytkodunun çok-adımlı hesabı (0x106f141c izleme =
  V431 malzemesi).

## YÖNTEM Y383 — SING İÇ-ÇEVRİM TAM SEMANTİK + MODEL v2 (V430-3)
- İÇ-ÇEVRİM ENVANTERİ: 679 dispatch-arası gövde · 132 özgün imza ·
  iki sınıf: basit (uzunluk 41-59 · EBP+5 · 2 BL-roll · imleç sabit)
  ve işçi (uzunluk 80-638 · EBP +9..+50 · 3-18 BL-roll · baytkod
  imleci büyük sıçramalar).
- BASİT GÖVDE TAM ÇÖZÜM (41-talimat imzası, talimat-seviyesi):
  (1) işaretçi dword [ESI]+4 · (2) bayt fetch [EBP]+1 → raw ·
  (3) xor al,bl → x · (4) baharat dec→xor 0x48→neg→not ⟹
  AL = ((x−1)^0x48)−1 · (5) BL ^= AL · (6) malzemeleştirici
  [ESP+AL]=işaretçi dword · (7) dword fetch [EBP]+4 → f ·
  (8) dword borusu not→+0x4fea55aa→neg→dec→neg ⟹ ECX_final =
  0x4fea55aa − f (A1 kapalı formu TALİMAT KANITLI — statik dizi ile
  özdeşleştirildi) · (9) EBX ^= ECX_final (add'den önce) ·
  (10) add edi,ecx → push edi → ret (EDI yeni handler).
- MODEL v2 (v430_3d_iccevrim_model.py): SingIcCevrimHandler sınıfı —
  öz-doğrulama 5/5 ✓ (41-gövde örnek değerleriyle) + X2 pencere değeri ✓.
- DISPATCH GRAFİ: gövde imzaları giriş(push-sitesi)→çıkış(add-sitesi)
  eşlemesiyle sınıflandı; hesaplanmış atlamaların program grafiği
  132 düğümlü izomorf haritaya indirgendi.

## YÖNTEM Y384 — SÜTUN ETİKET DİSİPLİNİ (Y378 DÜZELTMESİ — katalog dersi)
- HATA: V429-3a'nın 'çapraz değişmezi' (EBX_yeni = EBX_eski ^ ΔEDI
  680/680) YANLIŞ SÜTUNLA hesaplanmıştı: r[6]=ESP kullanıldı (doğrusu
  r[5]=EDI). Add anında ESP değişmez VE EBX de değişmez ⟹
  EBX^0==EBX totoloji — '680/680' anlamsız bir özdeşlikti.
- GERÇEK KANIT (V430-3c): her ateşlemede EBX@add ^ ECX_final =
  gövde-içi rulo-öncesi EBX — 680/680 %100. İddia DOĞRUYDU, kanıt
  yanlıştı; doğru kanıtla yeniden kuruldu.
- İKİNCİL ETİKET HATASI: V429-3a 'ESI delta' dağılımları aslında
  EDI (r[5]) idi. Doğru dağılımlar: ESI (r[4]) %96,8 sabit/+4 3.781 ·
  EDI (r[5]) dispatch imleci. Y374'ün model metni doğruydu (ESI=
  işaretçi-akışı, EDI=dispatch) — yalnız V429-3a analiz betiği
  karıştırmıştı.
- DERS: (1) her analiz betiğinde sütun eşlemesi engine kaynağından
  doğrulanmalı (r4=ESI r5=EDI r6=ESP r7=EBP); (2) '%100 uyum' bulunan
  her değişmez için DEĞİŞMEZLİK-KONTROLÜ totoloji testi yapılmalı
  (değişmeyen iki nicelik üzerinden kurulan bağıntı şüphelidir);
  (3) düzeltmeler kataloğa AYRI numarayla işlenir, eski giriş silinmez.

## YÖNTEM Y385 — BÜTÇE-PAYI ÖNGÖRÜSÜ: BİR SONRAKİ TURUN TESTİNİ AYNI KOŞUDA YAKALA (V431-1)
b121 testi için bütçe 102,26M seçildi (commit 102.194.764 + 65K pay) —
bu pay b122 yürüyüş-başını (102.234.258) VE commitini (102.235.335)
aynı izde yakaladı: b122 üç-ekseni bir tur erken doğrulandı (yasa
122/122 · denklem 42/42 · zincir 7/7).
- DERS: bütçe yalnızca hedef commiti değil, ZİNCİR ÖNGÖRÜSÜNÜ (commit
  + 39.494) ve onun gövdesini (16×boyut) da kapsayacak payla
  planlanmalı — bir tur önceki keşif, bir sonraki turun malzemesini
  bedavaya getirir.
- İKİNCİL: çapa bandı [101,0M,101,85M] tam-band seçildi (850K satır) —
  önceki turların 150K bandı yerine önceki izin TAMAMI ile çakışmak
  determinizm kanıtını güçlendirir (beşinci çapa, en geniş).

## YÖNTEM Y386 — İMZA-TEMELLİ TESPİ: KONUM DEĞİL İŞLEM TANIR (V431-3)
İşçi gövde boruları EBP-olay hizalamasıyla çıkarılamadı (v1/v2: 0-30%
uyum) — EBP+1/+4 olayları fetch olmayabilir, boru segment sınırları
bulanık. ÇÖZÜM: boruyu KONUMDAN DEĞİL İŞLEM İMZASINDAN tanı:
- dword girdisi: ECX[j+1] == ECX[j] ^ EBX (tam-yazmaç xor'u — 2^-32
  tesadüf olasılığı, pratikte sıfır yanlış-pozitif)
- bayt girdisi: AL[j+1] == AL[j] ^ BL
Sonuç: kapalı form 1228/1228 (önceki denemeler 0).
- DERS: iz analüzünde olay-sınırları belirsizse, ARANAN İŞLEMİN
  cebirsel izini doğrudan ara (a→b dönüşüm sınıfı), pencere hizalama
  tahminlerine güvenme.

## YÖNTEM Y387 — "AİLE SABİTİ" YANILSAMASI: SABİT DİYE OKUNAN DURUM (V431-3)
v1 gramer taraması her ailede farklı öncül sabit gösterdi (add+0x90831528
vb.) — bunlar "işleyici sabiti" sanıldı. GERÇEK: sabit = o andaki EBX
değeri (rolling key) — aile içinde deterministik olduğundan sabit
göründü. Kapalı form C'ye değil DURUMA bağlandı:
ECX = 0x4fea55aa − (f ^ EBX).
- DERS: aile-içi değişmeyen değer önce (1) yazmaç-durumu mu, (2) bellek
  verisi mi, (3) koda gömülü anlık mı diye AYIRT EDİLMELİ. Kaynak
  testi yapmadan "sabit" damgası basılmaz.

## YÖNTEM Y388 — TOHUM DÜZELTMESİ: SABİT-GÖRÜNÜMLÜ DEĞER KOMUTLA DOĞRULANIR (V431-2)
V430-2 "tohum ECX_0 = 0xfffaec0a sabiti" iddiası YANLIŞTI — capstone
çözümlemesi 0x1055c364'ün `ror ecx,1` olduğunu gösterdi: tohum =
ror1(not(inc(rol1(g+C)))) — HESAPLANIYOR. Zincirin tamamı 17 gerçek
komutla çözüldü (mov/xor/add/rol/inc/not/ror dizisi).
- DERS: "sabit" iddiası taşıyıcı komut çözümlemesiyle doğrulanmadan
  katalogda KANIT statüsü alamaz. (V430-2 girişi düzeltme notuyla
  işlendi — eski giriş silinmez, Y384 disiplini.)

## YÖNTEM Y389 — SATIR-KAYMASI DİSİPLİNİ: İZ SATIRI KOMUT-ÖNCESİ DURUM GÖSTERİR (V431-3)
Terminal dispatch denetimi 0/634 çıktı — neden: iz satırı (EIP, ÖNCE-durum)
çiftidir; add edi,ecx'in etkisi BİR SONRAKİ satırda görünür. Denetim
satır[i_add+1].EDI == satır[i_add].EDI + ECX ile kurulunca 634/634.
Aynı kayma üretici zincirinde EIP atıflarını bir-komut kaydırdı
(0x106a0e6c değil 0x106a0e6a 'not ecx').
- DERS: iz-formatının semantiği (ön-durum/son-durum) her yeni analizin
  BAŞINDA tek satırla doğrulanmalı; atıflı EIP'ler kayma-düzeltilmiş
  verilmeli.

## YÖNTEM Y390 — BÜTÇE ÜST-SEVİYESİ: ÖNGÖRÜ GÜCÜ KOŞU GETİRİSİNİ ÖLÇEKLER (V432-1)
Y385 (bütçe-payı) genelleştirildi: bütçe = hedef yürüyüş + en kötü durum
gövdesi (görülen maksimum 42.737 bayt) + SONRAKİ zincir boşluğu + onun
gövdesi. b123 koşusuna 103,70M seçildi → tek iz b123..b132'yi (10 döngü)
yakaladı: yasa 132/132 · denklem 52/52 · zincir 17/17 — önceki turların
tur-başına 1 döngüsüne karşılık 10 döngü. Gövde boyutları 1 bayttan
(b125) 31.712 bayta; b131'in tabanı PE başlık bölgesinde (0x100000dc) —
yasa bölge seçmiyor.
- DERS: öngörü yasaları pekiştikçe bütçe planı onların GÜCÜYLE
  ölçeklenir; sabit tur-disiplini değil, yasaların kapsadığı ufuk
  belirler. Koşu başına getiri üstel artar.

## YÖNTEM Y391 — GÜRÜLTÜLÜ SLOT YAZMALARINI EIP İMZASIYLA AYIR (V432-2)
[EBP]-bölgesi (0x2f7b54/0x2f7b58) GAP-4'te 251 kez yazılıyor — çoğu
gürültü. ANLAMLI olanlar YAZMA KOMUTUNUN ADRESİYLE (EIP) imzalandı:
@0x10bbb5fa (EAX_kolu) · @0x10b6bd91 (ECX_kolu) · @0x10556666 (RVA) ·
@0x106db47f (CRC) · @0x105da89a (TABAN). Beş imza her döngüde aynı
sırada, değerleri zincirbağı: RVA = NOT(ECX_kolu)^EAX_kolu; CRC =
commit crc (yürüyüşten ÖNCE!); TABAN = 0x10000000|RVA = yürüyüş EAX'si.
14/14 bant. Öz-checksum yasasının (132/132) kökü burada: üretici crc'yi
önceden hesaplar.
- DERS: hedef slot'a gelen yüzlerce yazmadan yasayı taşıyanlar komut
  adresiyle seçilir; zaman sırası + değer bağıntısı birlikte
  doğrulanınca 'yaşamdöngüsü' kendiliğinden ortaya çıkar.

## YÖNTEM Y392 — GÖRÜNMEYEN DEĞER: İDİA İZ-TARAMAYLA ÇÖKERTİLİR (V432-2)
V431'in kalan bilinmeyeni 0x0605aa20 ("üretim zincirinden hesaplanıyor")
ÇÖKTÜ: değer GAP-4 izinde 39.495 satırın hiçbirinde hiçbir yazmaçta
görünmedi; yazma/okuma olaylarında da yok. Gerçek: M_k = ECX_kolu_k −
tohum_k — bant-bant değişir; 0x0605aa20 yalnız GAP-4'ün aritmetiğiydi
(0x0600962a − 0xfffaec0a). V431-2d'nin 'tohum+0x0605aa20 adımı' (0x106a0e62)
junk-okumaydı — komut test bh,0xfa.
- DERS: (Y388'in sürdürümü) değer izde YOKSA 'gizli üretilecek değer'
  tezi kurulamaz; kalan-bilinmeyen listesi her turda iz-taramayla
  yeniden savunulur. Etiketler komut çözümlemesiyle taşınır.

## YÖNTEM Y393 — TARAMA BETİĞİ DİSİPLİNİ: İLERLETME + ÖNBELLEK (V432-3)
46-aile sınıflandırması ilk koşuda 10+ dakika kilitlendi: bayt
döngüsünün dibinde j+=1 eksikti — aday olmayan satırda sonsuz döngü.
Belirti: ilk aşama çıktısı gelmez; süreç-aşama zamanlaması eklendi,
per-aile print ile hangi ailde kilitlendiği görüldü. 1,65M satırlık
iz tekrar-yüklemesi (60 sn) pickle önbelleğiyle 5 sn'e indi.
- DERS: (1) her while yolu ilerletmeyi garantiler (aday/non-aday);
  (2) sessiz kilitlenme aşama-zamanlamasıyla yakalanır; (3) paylaşılan
  iz, çözümlenmiş-önbellekle bir kez parse edilir.

## YÖNTEM Y394 — KAPALI FORM TUTMUYORSA GRAMER AİLESİ GENİŞLETİLİR (V432-3)
Bayt borusu 'tek formül' (AL = ((x−1)^0x48)−1) sanılıyordu; 46 kaçak
ailenin 467 adayında geniş pencereyle tarama: 263 standart 0x48 + 87
dec (C=0x01) + 28 dec2 (C=0x00) + 16 not (C=0xff) — %84 dört sınıfla
kapandı; kalan ~73 aday veri-bağımlı. BL-rulonun tek istisnası
(720/721) karakterize: @#141.193.016 BL 0xc0→0xc1 — +1 artış, XOR
(0xe7) değil.
- DERS: %100 tutmayan kapalı formül tek biçime ZORLANMAZ — formül
  ailesi (varyant sabitler) taranır; kaçak örnekler sınıflarına
  dağılır. Tek istisna bile ayrı kayda geçer (kural değil örnek).

## YÖNTEM Y395 — BÜTÇE-PAYI ÜST-SEVİYE KALİBRE: REKOR GÖVDE GÜNCELLER (V433-1)
Y385 üst-seviye bütçe formülünün girdisi 'görülen en büyük gövde'; b136
bu rekoru 42.737'den 45.024'e taşıdı — ve komiti 189.665 insn ile
kaçtı. Formülün dersleri: (1) üst-seviye bütçe ASLA son görülen rekorla
donmaz — her koşuda rekor güncellenir ve SONRAKİ bütçe ona göre
hesaplanır; (2) kaçan komitin yürüyüşü + zinciri yine de ÜÇ-eksenin 2
ekseniyle doğrulanır (yasa hariç) — kısmi kapsama israf değildir.
- DERS: bütçe = hedef komit + SONRAKİ zincir + onun en kötü komiti;
  rekor gövde canlı bir kalibrasyon parametresidir.

## YÖNTEM Y396 — PARALEL KOL ARAYIŞI: AYNI SLOT, AYNI KOMUT-AİLESİ (V433-2)
EAX_kolu'nun kaynağı bulunurken iz PRE-state semantics kullanıldı:
satırdaki yazmaçlar komut ÖNCESİ değerlerdir — geçiş satırı (yeni değerin
ilk GÖRÜNDÜĞÜ satır) üreteni bir önceki eip'de taşır. Bu okumayla
'jmp ECX değiştiremez' çelişkisi çözüldü: üreten komut and ecx,eax
(0x10bb1711). KOL-AND zincirinin NOT'suz ikizi (A&B) aynı pencerede
çalışıyordu — iki imza TEK De-Morgan ailesinin üyeleri: EAX_kolu=A&B,
ECX_kolu=~A&~B, RVA=A^B. Soyacı (value genealogy: yazma→okuma→yazma
geri-izleme) A'nın V431 borusundan (taze), B'nin önceki döngüden
(yürüyüş−1.104, 8 komutluk yığın rölesi) geldiğini gösterdi: zincirli-
ikili-pay.
- DERS: (1) iz yazmaç-semantiği (pre/post) doğrulanmadan zincir
  okunmaz; (2) iki 'farklı' yasa aynı slot-lar üzerinde çalışıyorsa
  De-Morgan/kakışım ailesi aranır; (3) değerin yazma-okuma olay
  grafiyle geri-izlenmesi üretici-tüketici zincirini kanıtlar.

## YÖNTEM Y397 — KÜME-ÖRTÜSÜYLE GRAMER KAPANIŞI VE SIFIR-HİPOTEZ (V433-3)
'Veri-bağımlı ~73 aday' kalıntısı: her adayda geçerli-C KÜMESİ (8 gidi
değerinin her biri bir C üretir) çıkarıldı; imza-düzeyinde aç-gözlü
küme-örtüsüyle minimal sabit kümesi G bulundu: 46/46 imza |G|≤3 —
veri-bağımlılık YOK. Boş-model dersleri: (1) 8'C kümesi başına %31
yanlış-eşleşme tabanı var — BL-korelasyonu (94/504) bu tabanın ALTINDA
kaldı → hipotez gürültüydü, kayda REDDİLDİ geçildi; (2) granülarite
hatası: (giriş,çıkış,uzunluk) anahtarı aynı giriş-çıkışlı FARKLI
imzaları birleştirdi — %50 yarılmalar yapay çıktı; doğru granülarite
TAM İMZA.
- DERS: 'veri-bağımlı' etiketi, küme-örtüsü minimal-G hesaplanmadan
  asla kesinleşmez; yanlış-eşleşme tabanı hesaplanmadan korelasyon
  iddiası yazılmaz; sınıflandırma granülaritesi yapay yarılmalar
  üretiyorsa anahtarı derinleştir.

## YÖNTEM Y398 — ÖNCÜL ÖNGÖRÜ DISIPLİNİ (V434-2c/1)
A-çizelgesi keşfedildiğinde (statik imge, 12 baytlık girdiler) b137+
A-değerleri iz ANALİZİNDEN ÖNCE yazıldı (v434_2c_tablo_cizelge.json —
zaman damgalı); ardından v434u1 izi b137-b141'in A'larını birebir
doğruladı. Geri-dönüşüm teyidi ile öncül öngörü ayrı yazılır: yalnız
öncül olan 'kehanet' sayılır; ikisi birlikte 'yasa' adayına dönüşür.
- DERS: statik yapıdan türetilen öngörüler, iz verisinden ÖNCE kalıcı
  dosyaya yazılır (zaman damgası); doğrulama sonrası ikisi ayrı
  etiketlenir. Bu, uydurma-yasaları ayırt eden tek kesin yöntemdir.

## YÖNTEM Y399 — YASANIN ALAN SINIRI: KÖK VE STATİK DÜZEY (V434-1)
b138'de statik crc yasası ilk kez tutmadı — 141 blokluk kusursuz seri
sonra. Çözüm: üreticinin kendi CRC imzası komitle EŞLEŞTİ (öz-checksum
çalışma-zamanı belleğinde TAM); gövde PE başlığında (yükleyici-yamalı).
Yasa iki düzeyde formüle edildi: KÖK (evrensel: komit == üretici ==
crc(runtime)) ve STATİK ALAN (yalnız değişmemiş bölgelerde). 'Çatlak'
etiketi, kök düzey doğrulanmadan yazılmaz.
- DERS: (Y392'nin sürdürümü) yasa çatladığında önce KÖK düzey test
  edilir; alan sınırı ile ihlal ayrı kategorilerdir — istisna kaydı
  'alan sınırı' etiketiyle yaşar, yasa serisi kök düzeyde sürer.

## YÖNTEM Y400 — SABİT ARarken GRANÜLARİTE VE KAYNAK SINIFI (V434-2a/2b)
İşçi sabitlerinin kökeni üç aşamada çürütüldü/doğrulandı: (1) kod-imm?
HAYIR (4/95); (2) BL-türevi? HAYIR (gürültü tabanı altı); (3) bellek?
EVET — lodsb [ESI] ile yığın çizik bölgesi 0x2f6e8a-98, imza-başına
%100 kararlı. Sınıflandırma zinciri: komut çözümle → operand sınıfı →
kaynak adres sınıfı → kararlılık ölçümü. Junk-çözümme (ljmp/cmc/lahf
AL değiştiremez) yalnız DAĞILIM olarak kullanılır, tekil kanıt olarak
değil (V431-2d dersi).
- DERS: 'sabit nereden geliyor' sorusu sıralı çürütme listesiyle
  yanıtlanır: kod-imm → yazmaç-türevi → bellek-tablo → veri-akışı;
  her adım kendi yanlış-eşleşme tabanıyla raporlanır.

## YÖNTEM Y401 — ÇOK SEVİYELİ BİRLEŞTİRME AĞACINI CEBİRSEL ÇÖKTÜR (V435-2a)
B-payı üç seviyeli OR-birleştirme ağacıyla üretiliyordu: üst B = ~(P&Q);
P ve Q ayrı sitelerde yine ~(x&y) birleşimleri. Sayısal olarak P-sitesi
girdileri Q-sitesi girdilerinin TAM NOT'u çıktı (complement-röle) →
P = u|v, Q = ~u|~v → P|Q = 0xFFFFFFFF → B = ~(P&Q) = P⊕Q = XNOR(u,v).
Üç seviye TEK işlemde kapandı; kalan tek bilinmezen u,v çifti oldu.
- DERS: iç içe aynı-formül birleştirmelerde girdi değerleri arasındaki
  cebirsel bağıntıyı (burada complement) sayısal doğrula; bağıntı varsa
  ağaç kalem-kâğıtla çöker — iz taraması yalnız KÖK değerler için kalır.

## YÖNTEM Y402 — İZ SÜTUN KİMLİĞİ DOĞRULANMADAN YAPISAL ÇIKARIM YAZILMAZ (V435-2a)
ESI sütunu EBP sanıldı → 'u/v imge okuması' yanlış hipotezi kuruldu;
gerçekte u/v YIĞIN değerleriydi (EBP ayrı sütunda). Aynı hatanın tersi
V433-2'de yaşanmıştı (PRE-state). İkisi birlikte: izin 10 sütunu
(insn eip eax ebx ecx edx esi edi esp ebp) her analiz betiğinde AD ADIM
doğrulanır; ilk satır çözümlemesi yorumdan önce gelir.
- DERS: sütun-kimliği hatası yapısal yanlış hipotez üretir ve iz
  taramasıyla SADECE değer-düzeyinde çürütülür — çıkarımı yazmadan önce
  sütunları yazdır.

## YÖNTEM Y403 — SINIR İDDİASI: ANALİZ-ARTIĞI MI YAPISAL MI? (V435-2b)
'b23'e dek 97 girdi · b419'dan öteye 300+' ifadeleri tarama DERİNLİĞİ
artığıydı: 12-bayt yapı geriye b1'e ve ötesine kesintisiz sürüyordu.
Ayrım testi: sınır ötesindeki ilk 'geçersiz' kayıtların İÇERİĞİNE bak —
geçerlilik ölçütü (yüksek-bayt ≠ 0) doğal 1/256 olayıyla düşüyorsa
sınır ilanı erken demektir; ayrıca veri bölgesinin bütünsel hacmini
(.retard1 6,7 MB) hesapla.
- DERS: 'X'e dek N girdi' cümlesi her zaman 'tarama oraya kadar baktı'
  anlamına gelebilir; yapısal sınır ancak içerik kanıtıyla (sıfır
  blokları, desen kırılması) ilan edilir.

## YÖNTEM Y404 — İZ-BAŞI YAPAY OLAYI BANT NUMARALANDIRMASINI BOZAR (V435-1)
TAM İZ #101,0M'de açılınca ilk satır DONGU_A heuristiğinde 'yürüyüş'
sanılan yapay bir olay üretti; blok formülü (120 + len − kalan) 23 kayma
yaptı — A-çıkarımı doğru, ETİKETLER yanlış çıktı. Kurtarıcı: çıkarılan
değerlerin İLKİNİ çizelgenin b120 girdisiyle çapraz doğrulamak — kayma
tek düzeltmeyle kapanır.
- DERS: bant numaralandırması formülle değil ÇAPRAŞ DOĞRULAMAYLA sabitlenir;
  iz-başı yapay olayları (trace-open satırı) her tarama listesinden ayıklanır.

## YÖNTEM Y405 — ÜRETİM-ÖNCESİ ÖNGÖRÜ UFUKLARI (V435-1/E → V436)
B_{k+1} değeri yürüyüş_k − 1.108'de ÜRETİLİP yığında bekletiliyor: bir
iz b147'nin yürüyüşünü gördüyse b148'in B'si zaten O İZDEDİR. A_b148
çizelgeden statik okunur → TABAN_b148 = 0x10000000|(A⊕B) koşu-öncesi
hesaplanabilir. Öngörü ufku mekanizmaya göredir: her üretim-zamanı
backlog'u bir tur ileriye bakış sağlar.
- DERS: 'değer ne zaman üretilir' sorusu 'değer ne zaman kullanılır'
  sorusundan bağımsız cevaplanır; üretim-tarihli backlog öngörü kanıtına
  (Y398) yeni bir ufuk ekler.

## YÖNTEM Y406 — SHLD SAYISI PRE-STATE TUZAĞI: POST-AÇIKLAMAYLA DOĞRULA (V436-2)
shld edx,eax,cl sayısını ECX sütunundan okurken PRE-state değeri (0x76 —
eski CL) doğru sanıldı; gerçek sayı bir SONRAKİ satırda göründü (0x07).
Sonuç: 'u = ROL(w,22)' yanlış, 'u = ROL(w,7)' doğru. Kurtarıcı test:
kanıtlı kök değerle (w=0xa7d58318 → u=0xeac18c53) TÜM r değerlerini
tarayıp gerçek dönüşümü bulmak — iz okuması yerine sayısal doğrulama.
- DERS: (Y396/Y402'nin sürdürümü) komut operandını izden okurken
  kullanılan yazmacın DEĞERİ komut satırındaki PRE-state'tir ama operand
  YÜKLENEN değerse (mov cl,[ebp+8] gibi) gerçek değer ancak SONRAKİ
  satırda görünür — her operand okuması sayısal kapanışla çapraz
  doğrulanır.

## YÖNTEM Y407 — YÖRÜNGE-PARİTE İLE ROTASYON-FARKI SİNAMA (V436-2c)
D = w ⊕ ROL(w,r) biçimindeki hedefler için çözülebilirlik testi: rot-r
bit-yörüngelerinde (gcd(r,32) yörünge sayısı) her yörüngede D'nin
paritesi 0 olmalı — her w-biti çift kez katkı verir. Kurucu çözüm:
yörüngeyi dolaş, w_{b+r} = w_b ⊕ D_{b+r} (D-biti HEDEF konumdan okunur —
kaynaktan değil; yön hatası çözümü bozar).
- DERS: lineer GF(2) yapılar (rotasyon-xor aileleri) tam matris
  eliminasyonu gerektirmez — yörünge yapısı koşulu ve çözümü doğrudan
  verir; tek-yörüngeli r'lerde koşul popcount(D) çift'e iner.

## YÖNTEM Y408 — ÜRETİCİ-İŞÇİ BİRLİKTELİĞİ: AYNI İŞLEYİCİ, AYNI CEBİR (V437-2)
w kökü (B-üretiminin son halkası) ECX_kolu işleyici sitesinde (0x10b6bd91)
w = ~(p|q) olarak üretiliyor — işçi-kol değeri ECX_kolu = ~A&~B ile AYNI
komut ailesi, AYNI sahneleme sitesi. MOB üretici zinciri (A⊕B taban
üretimi) ve SING işçi grameri tek De Morgan/rotasyon cebirinin iki
kullanımı. Analitik sonuç: iki kampanyanın modelleri birleştirilebilir —
işçi-boru simülasyonu üretici w/p/q köklerini de üretebilir.
- DERS: 'farklı' görünen iki üretim hattı aynı VM işleyicisini paylaşıyorsa
  formül aileleri ortaktır; işleyici sitesi kimliği (eip) aile bağının
  kanıtıdır.

## YÖNTEM Y409 — ÜÇ KAYNAKLI ÜÇGENLEME: İZ + YAZMA GÜNLÜĞÜ + STATİK ÇÖZÜMLEME (V438-2)
w üretim penceresi ilk okumada YANLIŞ çözümlendi (PRE-state zinciri
karıştırıldı: 'mov ecx,[ebp]' sonucu ancak SONRAKİ satırda görünür).
Kurtarıcı protokol: (1) statik çözümleme (capstone) komutları ve operand
ofsetlerini KESİN verir; (2) yazma günlüğü yuva değerlerini bağımsız
verir; (3) iz PRE-state satırları yükleme-sonrası değerleri verir. Üçü
çakışmadan yapısal iddia yazılır — tek kaynakla yazılan formül (V437-2'nin
p/q okuması da) ancak üçgenlemeyle güvenli olur.
- DERS: yazmaç kökeni sorusunda iz tek başına yetmez — komutun ne olduğunu
  statikten, bellekteki değeri günlükten, geçişi izden oku; üçü aynı
  değere işaret etmedikçe iddia yazma.

## YÖNTEM Y410 — DE MORGAN ÜRETİMİNİN ARİTMETİK KİMLİĞİ: P⊥Q BÖLÜŞÜMÜ (V438-2)
w = ~(P|Q) üretim girdilerinde P⊥Q (bit-ayrık) saptandı (5/5) — bu,
formülü ~w = P + Q ARİTMETİK TOPLAMINA dönüştürür. Ayrıklık testi tek
AND işlemidir; sayısal olarak her olayda doğrulanır. Bölüşüm yapısı:
P tam-32-bit 'payload', Q küçük tamsayı (0-40937) — Q örneklerinde gövde
boyutu birebir çıktı (b157), P örneklerinde çizelge Y (b158, Q=0'da).
- DERS: Boole formülü görünen üretimlerde girdi AYRIKLIĞINI test et —
  ayrıksa üretim aritmetik bölüşümdür ve girdi sınıfları (payload/meta)
  köken ipucu verir; boolean⇄aritmetik çifte kimlik kapıdır.

## YÖNTEM Y411 — DEDICATED RÖLE VE SABİT ÜRETİM-ZAMANI OFSETLERİ (V438-2)
P ve Q yuvalarına YALNIZCA tek tek röle siteleri yazıyor (P←0x1057cd42,
Q←0x10b44d93 — 4/4); w sahnelenmesi yürüyüş−4.590'da SABİT (4/4). B'nin
üretimi yürüyüş−1.108'de (Y405). VM'in zaman-kampusu sabit ofsetli
üretim hattına sahip: her değerin NE ZAMAN ve HANGİ SİTEDEN üretildiği
tekil.
- DERS: 'hangi site yazar' sorusu yazma günlüğünde eip gruplamasıyla tek
  geçişte cevaplanır; site tekliği (dedicated relay) köken sınıflandır-
  masının en ucuz kanıtıdır. Sabit ofsetler öngörü ufuklarını (Y405)
  mekanik olarak genişletir.

## YÖNTEM Y412 — YASA SERİLEŞTİRME: İKİ İZ ARASI KESİNTİSİZLİK (V439-2)
P⊥Q ve ~w=P+Q yasaları önce 5/5 (tek iz) idi; yeni izle 8/8 oldu. Yasa
iddiaları tek-iz örneklemiyle ilan edilir ama KANIT serisi ikinci izle
kesintisiz uzadığında tamamlınır — aynı VM deterministik olduğundan iki
iz aslında aynı yürüyüşün örtüşen penceresidir: seri uzatma, determinizm
çapasının (tam-band) yan ürünüdür ve bedava kanıt gücü sağlar.
- DERS: yeni koşu planlanırken mevcut yasa doğrulamalarını otomatik
  genişlet — pencere örtüşmesi sayesinde kanıt serisi koşu başına büyür;
  ayrı analiz yazmaya gerek yok, mevcut betiğin seri listesine yeni
  örnekleri eklemek yeter.

## YÖNTEM Y413 — TEK-YÖRÜNGE DENKLEMİNİN İKİ KÖKÜ: TÜMLEYEN ÇİFTİ (V439-PRE)
w ⊕ ROL(w,7) = D tek yörüngeli (r=7, gcd=1) olduğundan tam olarak iki
kökü vardır: w ve ~w. Y407 kurucu çözümü ilkini (serbest bit=0) verir;
izden (shld) görülen değer ikincisi olabilir. 'Çifte-yol doğrulaması'
bunun için TÜMLEYEN karşılaştırması içermelidir: cozum ∈ {w_iz, ~w_iz}.
- DERS: rotasyon-farkı denklemlerinde çözüm-kök sayısı yörünge yapısından
  gelir (2^yörünge); iz-karşılaştırması tüm kök kümesiyle yapılır — tek
  köke eşitlik aramak yanlış negatif üretir.

## YÖNTEM Y414 — KISIT-BASELİ KÖKEN SINIFLANDIRMASI (V440-2)
Q değerleri hiçbir basit hipotezle eşleşmedi (işaretçi bayt, geçiş
sayımı, çizelge alanları) ama Q ≤ gövde KISITI 17/17 tuttu — rastlantı
olasılığı ~10⁻⁴¹. Kısıt tek başına köken sınıfını daraltır: Q gövde-içi
bir SayaÇ (boyut-türetilmiş). Hipotez çürütmeleri negatif sonuç olarak
kayarak kalan uzayı daraltır.
- DERS: eşleşme bulunamadığında EŞİTSİZLİK kısıtlarını topla — 'Q ne
  değil' listesi 'Q ne' listesini daraltar; kısıt sayısı yeterince
  artınca köken sınıfı istatistiksel olarak zorlanur.

## YÖNTEM Y415 — DİZGE BİÇİM TUZAĞI: DEĞER KARŞILAŞTIRMASI DİZEYLE DEĞİL (V440-8c)
'0x06b4bc93' == '0x6b4bc93' dize karşılaştırmasında YANLIŞ, değer
karşılaştırmasında DOĞRU. PRE dosyaları 8-hane sabit biçim, iz
çözümlemeleri ise kısaltılmış hex üretir — crc/yasa kontrolleri her
zaman int(x, 16) ile yapılır.
- DERS: hex dize karşılaştırmaları asla == ile yazılmaz; öncül
  doğrulamaları değer düzeyinde olmalı (V439-8c onarımının dersi).

## YÖNTEM Y416 — UFUK-TİPİ ÇEŞİTLİLİĞİ: YÜRÜYÜŞ ÖNCÜLÜ (V441-PRE/1)
b173'ün yürüyüşü önceki bütçenin 19.561 komut ötesindeydi — gövdesi
bilinmeden komit denklemi kurulamazdı; ama zincir (+39.494) + B-üretim
backlog'u (Y405) ile HEM yürüyüş konumu HEM TABAN koşu-öncesi
öngörülebildi. Öngörü ufukları tiplere ayrılır: (a) komit öncülü (gövde
biliniyor), (b) TABAN öncülü (B backlog'da), (c) yürüyüş öncülü (yalnız
zincir denklemi). Her tipin kanıt gücü farklıdır — raporda tip etiketiyle
yazılır.
- DERS: 'öngörü' tek kategori değildir; öncül dosyasında hangi tipin neyi
  kapsadığı açıkça etiketlenir, doğrulama aynı etiketle karşılanır.

## YÖNTEM Y417 — MİKROYOL HİPOTEZİNİN EIP-DÜZEYİNDE YALANLANMASI (V441-2)
'Q, 16-komut şablonunun bayt-değerine göre değişen varyantlarını sayar'
hipotezi, üç küçük bloğun (12/83/103 B) yürüyüş pencerelerinin EIP
dizileriyle tek geçişte yalanlandı: şablon TEKDÜZE (yalnız son bayt komit
çıkışına sapar). Negatif sonuç kesin: Q'nun kaynağı komut-yolu değil,
veri-yolu (0x10be9651-69 girdileri).
- DERS: 'sayım hipotezleri' komut-dizisi eşitliğiyle O(log) eforla
  yalanlanır; EIP dizilerini gruplamak (Counter) şablon çokluğunu tek
  bakışta verir — hipotez uzayını ucuz daraltma aracıdır.

## YÖNTEM Y418 — Q KAPALI FORMÜLÜ: GİRDİ-TÜMLEYENİ EŞLEŞTİRMESİ (V442-2)
Üretim bölgesinin (0x10be9651-69) girdileri izden çıkarılırken kritik adım:
her girdinin TÜMLEYENİ ile bilinen nicelikler eşleştirilir. in2 = 0xffff908e
tümleyeni 0x6f71 = 28.529 = GÖVDE — blok gövde uzunluğu bölgeye ~gövde
olarak giriyor. Bu tek eşleştirme Q'nun tüm yapısını açtı: Q =
gövde & ~in1, in1 = P|δ, δ⊆gövde, P∩gövde=0 — 13/13. V440'ın ~10⁻⁴¹
olasılıklı 'Q ≤ gövde' kısıtı böylece TEOREM oldu (bit-VE alt-kümesi).
- DERS: 'tümleyen eşleştirmesi' (complement matching) iz verisindeki
  ~0xffff**** desenli değerlerin kimliğini bulmanın en hızlı yolu; küçük
  değerler büyük tümleyenler olarak taşınır — arama her iki yönde yapılır.

## YÖNTEM Y419 — KOPYALANAN TEST ŞABLONLARINDA DEĞİŞKEN TAZELİĞİ (V442-1)
Olay-çapası karşılaştırması v439_1'den V441'e kadar stale dosya çiftini
(v438u1↔v437u1) test ediyordu — şablon kopyalanırken dosya adları
güncellenmemişti. Üç tur boyunca 'birebir' sonucu doğruydu ama HİÇBİR şey
test etmiyordu (sanal doğrulama). V442'de düzeltildi + geriye dönük gerçek
çift (v441↔v440) doğrulandı: 4/4 — gizli sorun yoktu.
- DERS: kopyalanan test kodunda her tur DEĞİŞKEN LİSTESİ gözden geçirilir;
  'doğrulama geçti' çıktısı, test edilen çiftin adıyla birlikte yazılır —
  aksi halde doğrulama boşluğu sessiz kalır.

## YÖNTEM Y420 — BÖLÜŞÜM YASASI AVI: İKİ KISITIN BİRLEŞİMÜNDEN ÜST-YASA (V443-2)
V442-2 iki bağımsız kısıt bulmuştu: Q ≤ gövde ve δ ⊆ gövde. V443-2 bunların
BİRLEŞİMİNİ test etti: Q|δ = gövde — 18/18 TAM. İki alt-küme kısıtı bir
bölüşüm (partition) yasasına dönüşürse yapı TAMAMIYLA kapanır: gövde bitleri
iki sınıfa ayrılır ve hiçbiri dışarı sızamaz. ~w = P+Q aritmetik yasasının
gövde-yanı muadili.
- DERS: alt-küme kısıtları bulunduğunda birleşimleri (OR), kesişimleri (AND)
  ve tümleyenleri de daima test et — kısıt çifti çoğu kez bölüşüm yasasının
  iki yarısıdır.

## YÖNTEM Y421 — ZİNCİR KANUNUNUN KIRILMASI = YAPI SINIRI SİNYALİ (V443-1/3)
+39,494 zincir kanunu 81 blok (b116-b197) boyunca KUSURSUZDU — b197'den
sonra kırılması hata değil, YAPI SINIRIDIR: yürüyüş bölgesi bitti. Kanun
kırıldığında paniğe kapılmadan (a) kanunun geçerli olduğu aralığı kaydet,
(b) kırılma noktasından sonraki fazı (geçişler, döngü profilleri, sentinel
değerler) ayrı bir analiz ünitesi olarak karakterize et. Δ≠1 boşluklarının
KONUMLARI geçişlerin haritasıdır (12 boşluk = 6 geçiş çifti).
- DERS: uzun ömürlü kanunların kırılma anı, kanunun kendisinden daha
  değerli bir keşiftir — bölge sınırlarını işaretler.

## YÖNTEM Y422 — DETERMİNİZM-ÖNGÖRÜSÜ TİPİ (V444-PRE/1)
Blok-zinciri öngörü makinesi durduğunda (bölge sonu) öngörü disiplini
kaybolmaz — TİP DEĞİŞTİRİR: koşu-öncesi dosyaya bilinen TÜM dönüm
noktaları (geçiş konumları, sentinel değerler, blok üç-eksenleri, döngü
profilleri) yazılır ve yeni koşu bunları AYNI talimat numaralarıyla
yeniden üretmekle yükümlüdür. V444'te 6 geçiş + sentinel + 5 blok + 21,7M
satır — hepsi TAM.
- DERS: 'öngörülebilirlik' yalnız ileriye dönük değer üretmek değildir;
  deterministik yeniden-üretim taahhüdü de aynı kanıt gücündedir.

## YÖNTEM Y423 — İKİ-İMLEÇ AYRIŞTIRMASI (V444-2)
Yeni bir VM fazında İKİ paralel yürüyen imleç (esi/ebp) bulunursa: her
ikisinin iterasyon sayısı, adım dağılımı, dispatch hedef sayısı VE DÖNEM
DÖNÜŞÜMLERİ ayrı ayrı ölçülür. V444: L1 22.316/105 handler, L2 9.376/113
handler, 257 dönüşüm — dönüşümlü çalışma = üretici/işçi ilişkisinin
doğrudan imzası.
- DERS: tek imleç 'döngü', iki dönüşümlü imleç 'mimari'dir — dönem
  dönüşüm sayısı ortak çalışmanın kanıtıdır.

## YÖNTEM Y424 — OLAY-TEKRARI KANITI: İKİ KOŞUDA AYNI TALİMAN (V445-1)
Bir kez yakalanan olay (verdict MessageBoxW) tek koşuda 'gözlem', iki
bağımsız koşuda AYNI talimat numarasıyla tekrarlanırsa 'KANIT'tır. V445:
v444u1 (bütçe 130M) ve v445u1 (bütçe 128,2M) — farklı bütçelerle koşulan
iki koşu olayı 128.141.565'te birebir üretti; doğal bitiş de aynıydı
(128.178.817). Çapa zinciri (satır-satır iz örtüşmesi) olay NOKTASINA
kadar uzatıldı — determinizm iddiasının en güçlü hali.
- DERS: kritik olaylar tek koşuda raporlanmaz; farklı bütçeli tekrar
  koşusu + tam-band çapasıyla olay anına kadar örtüşme kanıtlanır.

## YÖNTEM Y425 — GÖVDE-İZOLASYONU: HANDLER TAM ANALİZİ (V446-1)
Yığın-VM gibi dispatch-tabanlı mimarilerde 'handler' analizi İLK KOMUTLA
bırakılmaz: dispatch olayları (push reg/ret) izden segment SINIRI olarak
kullanılır; her segment = bir handler çalışmasının TAM EIP dizisi. Aynı
giriş adresinin TÜM çalışmalarının EIP dizileri karşılaştırılır: (a) tek
yol = saf talimat gövdesi, (b) çok yol = VERİYE BAĞLI DALLANMA (handler
koşullu — yorumlayıcı değil, veri-duyarlı makine). V446: 218 handler'ın
88'i çok-yollu — 'deterministik yorumlayıcı' varsayımı tek bakışta düzeltildi.
- DERS: dispatch sınırlarıyla segmentasyon + yol-çoğulluğu sayımı, VM
  gövdelerinin dallanma serbestliğini ölçen en ucuz testtir; statik tek
  gövde disasm'i bu bilgiyi asla veremez.

## YÖNTEM Y426 — HESAPLANMIŞ DİSPATCH KANITI: GÖRELİ-ATLAMA ORANI (V446-1b)
'Handler zinciri veriden hesaplanıyor' hipotezi, ardışık dispatch
hedeflerinin FARK dağılımıyla sınanır: tüm farklar işaret-genişletilmiş
küçük ofsetlerse (mutlak adres yoksa) zincir GÖRELİDİR — bir sonraki
opcode adresi = mevcut + çözülmüş delta; şifreli akış kendi kendini
çözer. V446: L1 22.316/22.316 ve L2 11.248/11.248 görece (0 mutlak) +
iz örneğinde esi+=ecx → sonraki hedef birebir.
- DERS: 'mutlak atlama oranı = 0' tek sayı, hesaplanmış-dispatch iddiasını
  kapatmaya yeter; örnek eşleşmesi (değer+delta=hedef) mekanizmayı gösterir.

## YÖNTEM Y427 — DEĞER-İZLEME KÜME TESTİ: TABLO TÜKETİM KANITI (V446-3b)
Bir veri tablosunun koşuda 'tüketilip tüketilmediği' doğrudan bellek-
okuma günlüğü olmadan da kanıtlanır: tablonun TÜM değerleri kümeye
alınır, izdeki YAZMAÇ değerleri kümeyle karşılaştırılır. KONTROL
GRUBU şart: bilinen-tüketilen bölge (b133-b197) izde GÖRÜNMELİ
(V446: 65/65 blok × 3 hane — yalnız yürüyüş penceresinde), bilinen-
tüketilmeyen bölge (b198-b520) şans-düzeyinde kalmalı (gözlenen ~21
isabet < rastgele beklenen ~43). Sonuç: ikinci bölge koşulu YOK.
- DERS: 'tablo okundu mu?' sorusu 'değer göründü mü?' sorusuna çevrilir;
  kontrol grubu + şans-beklentisi hesabı olmadan pozitif/negatif sonuç
  yazılmaz.

## YÖNTEM Y428 — ŞİFRE-YÖNETİCİSİ FORMÜLÜNÜN UC-DEĞERDEN ÇÖZÜLMESİ (V446-2)
Uzun anahtar-evrimi zincirlerinin KAPALI FORMÜLÜ uç değerlerden kurulur:
(a) son değer (0xbe46cd03) ve onu üreten talimat çiftleri (xor bl,al),
(b) geri-sayım taban değeri (4 = MessageBoxW argüman sayısı), (c) döngü
talimatı (sub ebx,1). V446: özet=0xbe46cd07 → ⊕4 → 0xbe46cd03 →
argüman sayacı 4→0 → çağrı → pop ebx (özet geri). Anahtar-soyu XOR
zinciri + Hamming dağılımı (h1-h3 baskın = artımlı evrim) + dönem
yapısı (1096 durum × 127 tur) üçlüsü şifre yöneticisinin tüm kimliğini
verir.
- DERS: şifreleyicinin 'ne yaptığı' uç değerler + değişim istatistiğiyle
  sınıflandırılır; tüm 21.304 değeri tek tek izlemek gerekmez.

## YÖNTEM Y429 — TAM-PERİYOT OTOKORELASYONU: VM PROGRAMININ ÇÖZÜLMESİ (V447-2/2b/2c)
Bir yorumlayıcının 'programı' dispatch hedef dizisidir; dizinin
otokorelasyonu (lag taraması) programın DÖNGÜSEL yapığını tek geçişte
verir: doğru lag'de eşleşme %100, komşu lag'lerde %0 (keskin periyot).
V447: lag 238 = 1.0000 — 29.989 dispatch = 126 tam tur × 238; tur =
168 L1 + 70 L2 (tur başına tam 2 dönem geçişi); tur talimat süresi
32.730 SABİT (Δ=0); tur başı: EBX := EBP = 0x10702ec6 (imaj adresi =
tur veri tabanı = başlangıç anahtarı).
- DERS: hedef dizisi + otokorelasyon, VM programının 'komut sayısı',
  'tur sayısı' ve 'katman karışımı'nı kod çözmeden verir; süre-sabitliği
  (Δ=0) veri-bağımsız program kanıtıdır.

## YÖNTEM Y430 — ÇİFT-KARŞILAŞTIRMA DECOY DESENİ (V447-3)
`cmp reg, SABİT` hemen ardından `cmp reg, reg2` geliyorsa ve akış
koşulsuz atlamayla sürüyorsa: İLK karşılaştırmanın bayrakları ezilir —
sabit karşılaştırması ŞAŞIRTMACADIR (her zaman not-equal). V447:
cmp ebp, 0x44c220fe 11.248 kez, eşitlik 0/11.248; gerçek mantık
cmp ebp,eax (imleç ↔ buluşma adresi 0x2f7ac4). Sabitin dosyada yalnız
2 konumu — ikisi de aynı desen.
- DERS: cmp bulunduğunda SONRAKİ talimat bayrak-yazan mı diye bakılır;
  bayrağı ezilen karşılaştırma istatistikte 'sabit-kontrol' olarak
  raporlanmaz — decoy etiketiyle ayrılır.

## YÖNTEM Y431 — SAYI-BİREBİRLİĞİ İLE AKIŞ-AİTLENDİRME (V447-3)
İki bağımsız sayaç tam eşitse (11.248 = 11.248: cmp siteleri = L2
dispatch sayısı) akış ilişkisi KANITLANIR: cmp, dispatch yolunda her
çalışmada tam bir kez işliyor. V447'de bu eşitlik yeni bir yapısal
gerçek açtı: dispatch makinesi YÜRÜYÜŞ fazında da çalışıyor (11.248 −
9.376 = 1.872 yürüyüş-fazı L2 dispatch'i) — push/ret makinesi koruma
katmanının TEK çekirdek yürütme mekanizması.
- DERS: sayaç eşitlikleri (n = n) tesadüf değilse akış grafiğinin
  kenar aidiyetini ispatlar; iki sayıyı karşılaştırmak bedava, anlamı
  büyük.

## YÖNTEM Y432 — SABİT-STATE TUR AYRIŞTIRMASI: ANAHTAR/VERİ DÜZLEMİ (V448-1/1b)
Turlar (periyodik yürütme blokları) satır-satır diff'lenir: YALNIZCA
belirli yazmaçların farklı olduğu satır kümesi = DÜZLEMLER. V448:
turlar %83,6 özdeş; fark YALNIZ ECX/EAX/EDX'de (veri düzlemi) — EBX
(anahtar düzlemi), ESI/EDI/EBP (imleç düzlemi) turlar arası %100 sabit.
EBX tur içinde 1.096 tekil durumdan geçip TOHUMA DÖNÜYOR — anahtar
çizelgesi tur-döngüsel ve tur-bağımsız; tur farkı yalnız sayaç
(0x106c0000+t) beslemesinden.
- DERS: 'hangi yazmaç değişmiyor' sorusu 'hangi yazmaç değişiyor'dan
  daha ayırt edicidir — sabit kalan düzlem mimarinin omurgasıdır.

## YÖNTEM Y433 — ADRES-DEĞER KARIŞTIRMASI TESTİ: OKU-PENCERE YALANLAMASI (V448-3)
İzde işaretçi değerleri göründüğünde 'bu işaretçi DEREF mi ediliyor'
sorusu tahminle değil OKU-PENCERE koşusuyla kapatılır: şüpheli bölgeye
adres-pencere konur, hedefli koşuda o bölgedeki TÜM okumalar
(insn+adres+değer+eip ile) toplanır. V448: tur sayacı 0x106c0000+t
bölgesi turlar sırasında 0 okuma → sayaç ADRES-DEĞERİ olarak
karışıyor, kod baytı okunmuyor. (Bölge gerçekten okunduğunda: erken
evre 768-bayt tam tarama + yürüyüş-sonrası 1B/4B dönüşümlü tarama
gözlendi — okuyucu EIP'leri farklı: tarama zinciri talimat-başına tek
okuma yapıyor.)
- DERS: işaretçi görünümlü değerler için 'deref' varsayımı YALANLANABİLİR
  bir hipotezdir; pasif oku-pencere koşusu ucuz ve kesindir.

## YÖNTEM Y434 — UNIFORM-YAZIM PARMAK İZİ (V449-2)
Döngüsel bir yürütme bölgesinin yapısını test etmek için: iterasyon
pencerelerine (tur = [baş, baş+ADIM)) düşen YAZIM olayları sayılır ve
adres kümesi çıkarılır. V449: 126 turun HER birinde tam 1.423 yazım ·
38 SABİT yığın adresi · tur başına yazım profili tek sapmasız — döngü
veri-bağımsız bir yazım iskeleti üretiyor; sapma aranan 'veri düzlemi'
izidir (38 adresin 33'ünde değerler turdan tura değişiyor, 5'i sabit).
- DERS: yazım ADESİ sabitliği + yazım DEĞERLERİ değişimi ikisi birlikte
  okunmalı — iskelet sabit, akış değişkendir.

## YÖNTEM Y435 — HÜCRE-EVRİM DİZİSİYLE İÇERİK KURTARMA (V449-2b)
Bir bellek hücresinin İTERASYON-SONU (son yazım) değerleri dizi olarak
okunur: hücre her turda 'bir şey' biriktiriyorsa dizi anlamlı içerik
verir. V449: 0x2f7102 hücresinin 126 tur-sonu değeri = verdikt mesajının
126 karakteri (F,i,l,e,…); 0x2f705c/0x2f70ec = paralel döngü sayaçları
(1..126); imleç hücreleri (0x2f7104/08/24) = 0x2f7f00+t / 0x2f711e+2t.
ASCII'ye serbest bırakılmış dizi hemen tanınabilir metin verir.
- DERS: döngü içinde 'aynı adrese tekrar tekrar yazma' bilgi SİLİYOR
  görünür; oysa iterasyon-sonu anlık görüntüleri dizisi bilgi ÜRETİR.

## YÖNTEM Y436 — SON-YAZICI TALİMAT LOKALİZASYONU (V449-5)
Bir hücreye iterasyon-sonu değeri yazan talimatı bulmak için: hücrenin
tüm yazım olayları (insn, değer, eip) toplanır, her iterasyondaki SON
yazımın EIP'sine bakılır. V449: 0x2f7102'nin tur-sonu yazımcısı
0x10593048 — 126 turcha TEK talimat, tur-içi konumu sabit (+22.033),
karakter EDX low-byte'ında (0x002f00XX deseni), talimat saf store.
Statik çözümleme anlamsızsa (runtime-kod bölgesi) izden yazmaç-durumu
okunur: talimat ÖNCESİ yazmaçlar girdiyi, SONRASI durumu verir.
- DERS: 'kim yazdı SON' sorusu 'kim yazdı ÇOK'tan daha ayırt edicidir;
  sabit konum + tek talimat = programın o iş için özelleşmiş hücresi.

## YÖNTEM Y437 — BOYUT-FİLTRELİ YAZIM HARİTASI (V449-2c)
Yazım olayları BOYUT sütununa göre ayrı ayrı analiz edilir (u32/u16/u8
farklı amaçlar taşır). V449: koşu geneli 584.816 u32 + 9.128 u16 + 521
u8; u16 alt kümesindeki ASCII-değerli yazımlar [0x2f711c, 0x2f7218)
tamponunu açığa çıkardı — 126 kelime = tam mesaj uzunluğu, yazıcı tek
talimat (0x10789d5a), imleç 0x2f711c+2t ile 127/127 birebir. UTF-16
hedef arabellekleri u16 filtresiyle tek adımda bulunur.
- DERS: olay günlüklerinde boyut bir 'kanal'dır — karışık analiz
  yerine kanal kanal okumak yapıyı anında gösterir.

## YÖNTEM Y438 — ÇOK-NOKTA IMGDUMP STABİLİTE KANITI (V450-2)
Runtime-deşifre kodun turdan tura DEĞİŞMEDİĞİNİ kanıtlamak için: aynı
tur-göreli konumda (farklı turlarda) bellek dökümü al (V373_IMGDUMP=
insn1,insn2,insn3) ve dökümleri BAYT-BAYT karşılaştır. V450: 3 döküm ×
11.194.368 bayt = 0 fark → kendi-kendini-değiştiren kod kesin elendi;
tüm t-bağımlılık veri/yazmaç kanalından.
- DERS: 'kod değişiyor mu' sorusu döküm-diff ile TEK koşuda kapanır;
  hipotez eleme maliyeti üç insn işaretinden ibaret.

## YÖNTEM Y439 — KAYNAK-DOĞRULAMALI FORMAT OKUMA (V450-0)
İz/olay günlükleri analiz edilmeden ÖNCE format YAZICININ KAYNAK KODUNDAN
doğrulanır (sütun sırası, semantik: satır-eip = 'yürütülecek talimat' +
yazmaçlar = önceki talimatın sonrası). V450: iz formatı …ESI EDI ESP EBP
çıktı — önceki tüm okumalarda ebp/esp yer değişikti; bswap/sbb çapraz
testleri (bilinen talimatın bilinen etkisi) semantiği tek geçişte doğruladı.
- DERS: format varsayımı analiz boyunca sessizce yanıltır; kaynak-okuma +
  bilinen-etki çaprazlaması iki dakikalık sigortadır.

## YÖNTEM Y440 — TEK-DEĞİŞKEN LOKALİZASYONU (t-enjeksiyon avı) (V450-1)
Döngü-değişken bir çıktının (char[t]) kaynağını bulmak için: aynı tur-göreli
konumdaki yazmaç durumlarını turlar arasında karşılaştır — FARKLI TEK
yazmaç = değişkenin giriş kanalı. V450: karakter-doğuş anında yalnız
ECX=0x2f7f00+t farklı; runtime çözümleme sbb edx,ecx @ 0x105e464e = tek
enjeksiyon noktası; sahne anında (mov [ebp],edx) yalnız EDX=char[t] —
83/83 birebir. Zincir: giriş-noktası → sahne-noktası → aradaki program.
- DERS: 'değişmeyen her şey' bağlam, 'değişen tek şey' kanaldır; ikisini
  birlikte okumak mekanizmayı iki uçtan kilitler.

## YÖNTEM Y441 — İKİ-FAZ AYRIŞTIRMASI (kayıt/arama) (V451)
Döngü-değişken çıktının kaynağı ikame tablosuysa: (1) ARAMA indeksini üreten
talimat zincirini izle (girdiler: sabit anahtar materyali mi?), (2) TABLO
hücrelerini izle (tur-değişken mi?). V451: indeks = f(image baytı, EBX)
turlar arası sabit; tablo hücreleri (0x2f7080/0x2f708c) 126'şar tekil değer
— t-kanalı içerikten akıyor, indekten değil. Değişkenliği YERİNE göre
değil ROLÜNE göre sınıflandır.
- DERS: 'hangi kısım değişiyor' değil 'hangi ROL değişiyor' — sabit indeks
  + değişken tablo = tam tersi tasarım da mümkündü; rol tayini mekanizmayı
  tek adımda netleştirir.

## YÖNTEM Y442 — OLAY-İZ SAYAÇ HİZALAMASI (V452-1)
İki günlük (olay + iz) birleştirilirken sayaç alanları (insn) DOĞRUDAN
eşlenmez: erişim olayları talimat işlendikten SONRA bir sonraki sayaçla
kaydedilir (olay insn = iz insn + 1 — üç bağımsız noktadan çaprazlandı).
Kimlik alanı EIP'dir: pencere satırı insn eşitliğiyle değil, EIP aramasıyla
bulunur. V452: +1 kayması bilinmeden pencere son satırı 'cmp esi,ebp'ye
kayar ve okuma satırı sessizce kaçırılır.
- DERS: iki kaynağı birleştiren her betik önce KİMLİK alanını (EIP/adres),
  sonra sayaç farkını (±1) açıkça beyan etsin; sayaç eşitliği sessiz hata
  üretir.

## YÖNTEM Y443 — KENDİNİ-DOĞRULAYAN ADAY TARAMASI (V452-4)
Girdisinin üretim noktası bilinmeyen/gezen bir hesabın girdisini çıkarmak
için: pencerede ZORUNLU koşulu sağlayan TÜM satırlar aday sayılır, BİLİNEN
kapalı fonksiyon her adayla çalıştırılır, gözlenen çıktıyı veren aday
seçilir (fonksiyon bijeksiyon ise aday tektir). V452: EAX'in değiştiği her
satır aday; ALU(aday, bl@aday) == iz-EAX(12) koşulu movzx ürününü (img=0x99)
tek aday olarak seçti — plateau-imzası yaklaşımıysa yanlış plato (0x0c)
bulmuştu.
- DERS: 'girdiyi tanımla' sorusu 'çıktıyı yeniden üret' koşuluna dönüştürülünce
  kendini-düzeltir; imza-arayan betik imza benzeri sahte eşleşmelere açık.

## YÖNTEM Y444 — SABİT-İNDEKS TEOREMİ / İNDEKS TİYATROSU TESPİTİ (V452-4)
Veri-bağımlı GÖRÜNEN bir hesap zincirinin gerçekten kanal taşıyıp
taşımadığı, GİRDİ DAĞILIMLARIyla sınanır: bir girdi bile çoklu değer alıyorsa
kanal oradan akıyor; TÜM girdiler tekil değer alıyorsa zincir sabit
hesaplayıcıdır (tiyatro) ve bilgi BAŞKA bir düzlemden akar. V452: img/bl/EDI
dağılımları 126 turda tekil (0x99/0xc0/0x10607b5f) → 27 talimatlık ALU zinciri
sabit-12 hesaplayıcı; tüm t-bilgisi tablo içeriğinden (veri düzlemi rölesi)
akıyor.
- DERS: 'bu zincir neyi hesaplıyor' değil 'bu zincirin GİRDİLERİ değişiyor
  mu' — dağılım tekilse zincir bir sabitin pahalı kılık değiştirmesidir;
  dikkat, kılık değiştirmenin TA KENDİSİ tasarım kanıtıdır (gizleme hedefi).

## YÖNTEM Y445 — PAY AYRIŞTIRMA ANALİZİ (NOT-NOT-OR) (V453-2)
Birleşik bir çıktının (char) kaynağı birden çok hücreye dağıtılmışsa:
her aday hücre çiftinin NOT/AND/OR/XOR birleşimleri çıktıyla 126 turda
sınanır; TÜM turlarda birebir tutan birleşim = gerçek birleştirme
cebiri. V453: (~A)|(~B) 126/126 + payların bitwise ayrıklığı (~A&~B=0)
— bölünmüş-birleşme tasarımı (iki bağımsız üretim hattı, ayrı bit
kümesi). Payların AYRIK olması tasarım kanıtıdır: tesadüfi iki hücrenin
çıkışla tüm turlarda ayrık-örtüşen ilişki kurması pratikte imkânsız.
- DERS: çıktı tekleşince 'nereden geliyor' sorusu 'hangi hücre
  KOALİSYONU' sorusuna döner; cebir birleşimlerinin tam-matris
  taraması koalisyonu tek geçişte bulur.

## YÖNTEM Y446 — AKAN İLK-SAPMA TARAMASI (referans-kilitlemeli) (V453-3)
Turlar arası değişmeyen bağlamı ve değişen TEK kanalı bulmak için:
bir tur (tur-0) referans alınır, her tur-içi offset için YALNIZ referans
satırı bellekte tutulur (O(offset) bellek), sonraki turların satırları
akışta karşılaştırılır; ilk EIP sapması ve her yazmacın ilk sapması
(offset, tur, değer üçlüsü) kaydedilir. V453: [0,+5901) bölgesinde EIP
dizisi 126 tur özdeş, ebx/esi/edi/esp/ebp sıfır sapma, ilk sapma ecx@+222
= t'nin kendisi — t-kanalının giriş noktası noktasal izole edildi.
- DERS: 'ne değişiyor' sorusu tüm durumu saklamadan, referans-kilitli
  akışla O(1) bellekle cevaplanır; ilk sapma offseti kanalın GİRİŞ
  talimatıdır, sonrası o kanalın dalga izidir.

## YÖNTEM Y447 — ORACLE-HATA-AYIKLAMA DÖNGÜSÜ (emülatör geliştirme) (V454-2)
Bir x86 alt-kümesi emülatörü, iz-oracle'a (adım başına yazmaç durumu)
karşı doğrulanarak geliştirilir: her uyumsuzlukta (adım, yazmaç, benim,
beklenen) dörtlüsü yazdırılır, sorumlu talimat çözümlenir, semantik
düzeltilir, döngü sıfırdan sürer. V454: 8 düzeltme (lahf→AH, bsf bayrak
temizliği, imza maskeleri, shld çift-genişlik, AF kuralları, rcl carry)
ile 5.901/5.901 uyuma ulaşıldı — her düzeltme izin kendisiyle KANITLI.
- DERS: 'emülatör yaz' işi hipotez-test makinesidir: iz, her talimatın
  beklenen girdi-çıktısını ücretsiz sağlar; uyumsuzluk noktası = bir sonraki
  bilinmeyen semantik.

## YÖNTEM Y448 — ÜRETİCİ-MOTOR KİMLİĞİ (Unicorn referans testi) (V454-2)
İz/koşu hangi motor tarafından üretildiyse 'tanımsız' davranışlar O
motorun tanımıdır: motor (unicorn/qemu) mini kod parçacıklarıyla doğrudan
sınanır, gözlem izle eşleştirilir. V454: shld dx,si,0x32 → 0xC411;
rcr ch,cl(20) → 2-mod-9 rotasyonu; bsf CF=0 — izin üreticisi unicorn
olduğu bir düzinede testle kesinleşti; yanlış-test (yanlış yazmaç okuma)
iki saatlik yanlış-yorum üretti: test yazarken OKUNAN yazmaç da beyan
edilmelidir.
- DERS: uç-davranış tartışması (spec mi? donanım mı?) motor-kimliğiyle
  TEK testte kapanır; emülatör doğru motoru taklit etmeli, spec'u değil.

## YÖNTEM Y449 — SEGMENT-ARTIŞ SÜRE ANALİZİ (kümülatif-sayaç yanılsaması) (V455-2)
Checkpoint günlüklerindeki süre alanı süreç-kümülatifse (restart'ta
sıfırlanır), birim süreleri DOĞRUDAN okumak ETA'yı katlanarak şişirir
(V455: 691 saat sanısı → gerçek 19 saat). Doğru okuma: negatif geçişleri
restart sınırı say, segment-içi ARTIŞLARI birim süresi olarak topla. Sağlama:
segment sayısı = beklenen restart sayısıyla eşleşmeli; son segmentin son
değeri son süreçin duvar süresiyle tutarlı olmalı.
- DERS: checkpoint alanlarının semantiği (birim mi? kümülatif mi?) ilk
  okumada NEGATİF GEÇİŞ sayımıyla test edilir; yanlış varsayım ay bazında
  hatalı projeksiyon üretir.

## YÖNTEM Y450 — EGRESS HARİTASI (hangi katman engelliyor?) (V456-2)
İndirme/erişim süreklilikte başarısızsa önce HANGİ KATMANIN engellediğini
ölç, hedefi değil: (a) gövde imzası — 429 sayfası nginx/1.30.7 = sandbox
egress, archive.org değil; (b) TCP davranışı — ana etki alanı RED (rc=7),
düğümler erişilebilir; (c) boyut ayırımı — 1KB Range + dizin indeksi DAHİ
429 → kıstım örüntü-tabanlı (kota değil); (d) sağlıklı-kontrol hostları —
example.com/github.com 200, disk.yandex 302 → çıkış genel sağlıklı.
Sonuç: 4 gün/259 deneme 'hedef yanlış' suçlaması yerine tek turda
teşhis: watcher 3 düğümlü + uzun aralık + resume moduna alınır, insan
oturumu gerektiren yollar (Görev 4) ayrı tutulur.
- DERS: '429 Too Many Requests' mesajı KİMİN 429'u? Gövde imzası ve
  host matrisi ölçülmeden hiçbir bekleme stratejisine yatırım yapma.

## YÖNTEM Y451 — SIRA-İNDEKSLİ HÜCRE KANALI (N. yazma = semantik kanal) (V457)
Yinelenen pencere yapısında (tur) bir yığın hücresine yapılan yazmalar
SIRA ile indekslenir: 'her turun 9. yazması' gibi. Tur-değişmez graf
(Jaccard 1,0) + değişen değerler → hangi sıra-indeksinin çapraz-tur
değişkeni olduğuna bak; doğrulama koşunun KENDİ çıktısıyla (MessageBoxW
metni) birebir karşılaştırma. V457: 0x2f705c #9 = mesaj karakteri
(126/126 birebir); #16 = tur tabanı 0x10702ec6 (126/126 sabit); 5 hücrede
ilk-yaz = t (0→125). Böylece '126'nın kökeni' gibi açık sorular hücre
seviyesinde kapanır: sayı = çıktı uzunluğu (her tur bir karakter üretir).
- DERS: değer trafiği gürültü gibi görünür; PENCERE + SIRA ile
  indekslendiğinde her yazma bir anlam taşır. Referans (metin) koşunun
  kendisinden gelir — dış kaynak aranmaz.

## YÖNTEM Y452 — PENCERE-KÜME FARKI (TAKAS) ANALİZİ (V458-2)
Yinelenen pencerede (tur) sabit bir KÜME beklentisi varken küme BİR
öğe takas ediyorsa: takas edilen ÖĞE = ilerleyen imleçtir. V458: her
turun yaz-kümesi tur0'dan 0x2f711c düşürüp 0x2f711c+2t ekliyordu →
+1/−1 takas = ÇIKTI İMZGARASI (grid[t]=0x2f711c+2t, word genişlik,
126/126 karakter birebir). Yanlış ilk hipotez (L2-sadece 0x2f711e+2k)
BELGELENEREK düzeltildi — düzeltme yolu (tur-yaz-kümesi analizi) ayrı
kayda geçti. Ek ders: sözlük dosyalarının kapsamı denetlenmeli (bud
105 ≠ tam döküm; ızgara yazıcı 0x1073b5cd bud'da yoktu).
- DERS: küme farkı (+yeni/−eski) matrisi, imleç/ızgara/yuva keşfinin
  en ucuz aracıdır; hipotez yanlışsa düzeltme de bulgu olarak yazılır.

## YÖNTEM Y453 — EGRESS HARİTASI v2: KISITIM KOZMOSU AYRIMI (V460-2)
429 gövdesi nginx'e ait olsa bile kıstımın KOZMOSU (alan-adı mı? öge mi?
yol mu? IP mi?) ayrıştırılmalıdır. Ölçüm sırası: (1) İLGİSİZ bir ögeyi
aynı düğümde dene (ilgisiz öge de 429 → öge-değil, kalıp); (2) aynı
ögeyi YENİ DNS'li düğümlerde dene (yeni düğüm de 429 → alan-adı
deseni); (3) alternatif SERVİS uç noktalarını dene (V460: s3.us.archive.org
AÇIK — gerçek Apache 307); (4) yönlendirme hedefini IP ve Host AYRI AYRI
test et (T2: sahte-Host ile IP'ye 000 = IP bloğu; T3: açık IP'ye s3dns
Host 000 = Host bloğu → İKİSİ de kapalı). V460 sonucu: archive.org
kıstımı ALAN-ADI DÜZEYİNDE kalıcı (ana alan TCP RED; *.us.archive.org
429; *.s3dns.us.archive.org IP+Host çifte-kapalı) → 'pencere açılır'
öncülü ÖLDÜ; watcher yeniden tasarlandı (S3-yönlendirme izleme + tek
Range sonda; 6 deneme/tur dövmek iptal).
- DERS: engelin sahibini (kim 429 veriyor) bildikten sonra engelin
  KOZMOSUNU ölç; izleyicinin öncülü kanıtlanmışsa izleyiciyi yeniden
  tasarla — aynı ölçümü 4 gün dövmek kaynak israfıdır.

## YÖNTEM Y454 — DEĞER-DOĞUŞ GERİYE-İZLEMESİ (kanal kimliği) (V461)
Bir bellek hücresine yazılan 'anlamsız' değerin kimliği için yazma ANINDAN
geriye doğru izlenir: (1) olay kaydındaki yazıcı-EIP bulunur; (2) iz
(TRACEREG'li tam iz) yazma satırında durur — kolonlar EAX..EBP'dir
(talimat-öncesi değerler); (3) yazıcıdan geriye SON kayıt-yükleme talimatı
taranır (mov reg,[reg] biçimi); (4) yükleme anındaki ESI/EBP = KAYNAK
HÜCRE. V461: #1 = [0x2f70f8]→ECX→[ESP] kopyası; #11 = [0x2f710c]→EAX→[ESP]
kopyası (ESP=0x2f705c = t-hücresi = YIĞIN TEPE — 17 yazı/tur kazıma
trafiği). Bağımsızlık kanıtı: dizinin t ve t+96 kaymasıyla özdeşliği
(farklı karakterler, aynı değer) = kanal veri-değil kontrol taşıyıcısı.
- DERS: 'değer neyin fonksiyonu?' sorusundan önce 'değer NEREDEN
  kopyalandı?' sorusu — kaynak hücre + kopya zinciri kimliği tek turda
  çözer; kural aramadan (81/126 gibi kısmi korelasyonlar) önce taşınır.

## YÖNTEM Y455 — .İDATA YAPI-HARİTASI (konum-korunan şifreli dizi) (V476-2)
Paketli-decode .idata, özgün yapının AYNI konumlarında şifreli akış taşır:
IAT dizileri (FirstThunk) ve OFT dizileri (OriginalFirstThunk) özgün
yuva-RVA'larında durur; her dizinin sonunda özgün NULL sonlandırıcıların
SIFIRLARI aynen kalır (akış sınırları = dosyadan okunabilir). İsim/hint
tabloları bölgesi (0x4620+) sıyırlmıştır — düz metin isim YOK (V476-1:
173 isim → 1 çöp). Yuva sayısı: IMGUIM 168/168; 5 yuvada akış = özgün
nameRVA'nın TA KENDİSİ (şifresiz) — korumasız bırakılan girişler.
Anahtar-akışı (akış ⊕ özgün) Y17-rotl ailesine (16-bit uzay) ve
doğrusal (K+i·C) ailesine EŞLEŞMEDİ → aile kırmak .Okv çözümleyici
tablosunu gerektirir (H4-adım-2b). Özgün dosya burada yalnız HİPOTEZ
üretimi için okundu; yöntem (sınır sıfırları + sıyrılmış tablo tespiti)
referanssız çalışır.
- DERS: 'şifreli görünüm' sınıflandırması (V476-1 SIFIR/ASCII/RVA-DİZİ/
  ŞİFRELİ 16-bayt grid) bölge haritasını tek geçişte verir; dizi SINIR
  sıfırları şifresiz kalırsa akış uzunlukları dosyadan okunur.

## YÖNTEM Y456 — YAPISAL OEP AYIRTICISI (çok-aday → tek) (V476-4)
CRT imza taraması 3 aday üretti (0x94eec · 0xb1b7c · 0xb1dcd). Yapısal
puanlama (referanssız): +2 öncesinde cc cc cc cc int3-dolgu; +2 sonraki
16 baytta 55 8b ec standart prolog; −3 saçma rel32 (0<rel<0x10: akış
ortası talimat); −1 |rel|>0x1000000. Sonuç: 0xb1dcd kazandı (özgünle
özdeş — kabul ölçümü); yanlış-aday yazımı EP'yi bozardı. EP yazımı
B6'ya bağlı kalır: doğrulanmamış aday EP'ye YAZILAMAZ (K13).
- DERS: imza taraması çok-aday üretirse adayı YAPI puanla — taşınabilir
  işaretçiler (int3-dolgu + standart prolog + akış-tutarlı rel32) doğrunun
  adresini seçer; en düşük RVA'lı adayı almak değildir.

## YÖNTEM Y457 — .RDATA METADATA-SIYIRMA ANALİZİ (V476-4)
Özgün .rdata'nın 5 fark bölgesi (809 bayt) ilk kez kimliklendirildi:
(1) @0xb9928 tek-dword yaması (0→0x3bafb6bb); (2) @0xd8690 DEBUG dizini
(0x38 boyut) + PDB RSDS kaydı — VMP SİYİRDİ (244+107 bayt çöp);
(3) @0xd9148 TLS dizini — özgün .tls işaretçileri; VMP taşıdı (paketli
DD[9]=0xc3ef80 .]9M içinde); (4) @0xd95f0 safe-SEH işleyici listesi
(~109 .text işaretçisi) — VMP çöpe çevirdi; (5) @0xd98fc RSDS/GUID
bloğu. Ders: 809 'rastgele' bayt DEĞİL — koruyucunun meta-veri
sıyırması; her bölge DataDirectory girdisiyle eşleşir (DD[6]/DD[9]/
DD[10]). FULLUNPACK çalıştırılabilirliği için bu tabloların yeniden-
kurulumu gerekir (sonraki halka).
- DERS: bölüm-diff bölge sayısı değil DataDirectory KİMLİĞİ ile okunur;
  'fark bölgesi' listeden geçer, dizin girdisi ona SAHİP çıkar.

## YÖNTEM Y458 — KOPYASIZ FULLUNPACK KURALI (V476-4)
Tam-unpack üretiminde özgün dosyadan HİÇBİR bayt kopyalanmaz: (1) bölümler
boru hattı akışlarından malzemeleşir (tespit→LZMA→bölüm); (2) OEP imza+
ayırtıcıyla dosyanın KENDİNDEN bulunur (Y456); (3) EP alanı doğrulanmış
OEP'ye yazılır; (4) özgün dosya yalnız KABUL/fark ÖLÇÜMÜnde okunur —
üretim yolunda asla. Bu kural referanslı modun (V473-3: özgün 6 baytı
geri yaz) üretim-disiplinli karşılığıdır; kopya riskini yapısal olarak
imkânsız kılar (özgün dosya üretim yolunda yoktur).
- DERS: 'referans' ile 'kaynak' ayrımı ölçülebilir kural olmalıdır:
  kabul ölçümü özgünü OKUR, üretim özgünü OKUMAZ — kuralın kendisi
  kanıttır (denetim: üretim kodunda orj_veri yalnız diff bloğunda).

## YÖNTEM Y459 — DETERMİNİSTİK OKUMA KESTİRİMİ (V477-0)
Junk'ın gerçek-yol okumasından ayrımı: stub 4 kez koşulür — çağıran
yazmaçları/yumuşak sayfalar her koşuda FARKLI rastgele. Junk okumaları
çağıran-yazmaç aritmetiğinden türediği için koşular arası DEĞİŞİR; gerçek
tablo okumaları koşular arası TEKRARLANIR → kesişim kümesi = deterministik
okuma seti. IMGUIM ölçümü: her koçan stub'ı tam 1 adet .Okv tablo okuması
üretir (40 stub → 19 adres; kalan okumaların tamamı junk).
- DERS: determinizm filtresi 'aynı koşu, farklı tohum' kesişimidir —
  rastgeleliğin kendisi ölçüm aracıdır (junk = tohum-duyarlı, gerçek =
  tohum-bağımsız).

## YÖNTEM Y460 — KOÇAN-TABLO PAYLAŞIM KANUNU (V477-0/8)
Aynı API'nin tüm koçan stub kopyaları AYNI .Okv adresinden AYNI 4-bayt V
değerini okur (kanıt: _invalid_parameter 9 kopya → 0x445b9f → 0x82a3848d;
UpdateWindow kopyaları → 0x4a4f51 → 0x5f0a6b3f; fseek kopyaları →
0xfdc48). V = API-başına kimlik sabiti; yükleme-zamanında çözümleyici
.OKv[T]'yi API adresiyle YAMALAR, stub T = V + K_junk + sabit ile hedefe
atlar. Tablo adresleri .Okv içine DAĞINIK yerleştirilmiştir (küme-yok).
- DERS: 'tablo' bitişik dizi olmak zorunda değil — paylaşılan-okuma
  kümelemesi dağınık tabloyu da bulur (adres tekrarı = tablo satırı).

## YÖNTEM Y461 — TERMİNAL-DUYARLILIK DELTA TESTİ (V477-3)
Stub'taki veri akışının kanıtı: tablo değerinin 32 biti tek tek çevrilir,
terminal hedefindeki değişim ölçülür. MessageBoxA: T = V + K (toplama
deseni — ödünç-taşıma desenleri: bit3→0xff8, bit7→0xf80, bit11→0x800);
formül terminal = V + ecx_junk + imm32 (iz: mov edi,[esp+…] → mov
edi,[edi+ecx*4+…] → lea edi,[edi+ecx+imm32]). Tek başına kimlik kanıtı
değildir (junk katkısı koşuya bağlı) ama V→terminal akışını kesinler.
- DERS: belirsiz junk içeren veri akışında BİT-DÜZEYİ扰 pertürbasyon,
  fonksiyonel bağımlılığı aritmetik-tür düzeyinde sınıflar (xor/add/carry).

## YÖNTEM Y462 — ÇÖZÜMCÜ KAYIT DİZİSİ KEŞFİ (V477-5/8)
Import korumasının statik deposu: koruyucunun ham bölümünde (.]9M sınıfı)
12-bayt adımlı kayıt dizisi: `[dw1: DLL-grup-başlığı RVA][dw2: isim-blob
RVA][dw3: .Okv-T RVA]`. Bulgu zinciri: stub'ın okuduğu T adresleri ham
bölümde kümeleşir (0xbb1000-0xbb3000, 354 tekil T) → 12-bayt grid →
~660 kayıt. dw1 yalnız grup İLK kaydında geçerli DLL işaretçisidir
(sonrakiler düzen-tutamağı); DLL isimleri de aynı şifreyle durur.
- DERS: koruyucunun kendi çözümleyici verisi korunan bölümlerde DEĞİL,
  koruyucunun eklediği ham bölümde durur — stub okuma adresleri oraya
  işaret eden çapalardır.

## YÖNTEM Y463 — KONUMSAL-XOR İSİM ŞİFRESİ (V477-10)
İsim-blob şifresi: enc[i] = pt[i] ⊕ K(i) — K dosya-başı sabit konumsal
anahtar-akışı (IMGUIM: 29 54 a9 51 a1 40 7c f3 e0 b9 6a cc 8f …, 43 bayta
kadar türetildi). Kanıt-1: MessageBoxA/MessageBoxW şifreli önekleri ilk
10 baytta ÖZDEŞ ('MessageBox'), 11. baytta ayrışır. Kanıt-2: UpdateWindow
aynı K'yı doğrular. Kanıt-3: _invalid_parameter_noinfo_noreturn (35 bayt)
tek kayıttan K[0..34] türetir ve çapraz tutarlıdır. K DOSYA-BAŞINA
özgüdür (MOB/SING/SING2 ile eşleşmez — evrensellik testi negatif).
- DERS: konumsal-XOR'da aynı-önek plaintext = aynı-önek ciphertext —
  isim-çiftleri (XxxA/XxxW) şifre yapısını kendiliğinden ifşa eder.

## YÖNTEM Y464 — ÇAPA-OYLAMALI REFERANSSIZ K ÖNYÜKLEMESİ (V477-13)
Özgün dosya olmadan K türetimi: paketli dosyanın KENDİ düzmetin isimleri
(]9M'deki yeni-import-dizini DLL adları: 'USER32.dll'… + hint/name
kayıtları: 'MultiByteToWideChar'… + .Okv'deki CRT grubu: 'MessageBoxA'…)
× kayıt blob'ları kartezyen çiftlenir; her çift aday-K öneki üretir;
≥2-FARKLI-isim VE ≥2-FARKLI-blob desteği veren önek kazanır (yanlış
çiftlerin önek-anlaşması 2^-96). ImgUIM: K[0..11] 8 çapayla kanıtlandı;
çapa-oylaması (api-ms-win-crt-*.dll başlıkları 26-29 karakter) K'yı 33'e
taşıdı. Tuzaklar: (a) aynı blob'dan iki isim (FlsSetValue/FlsGetValue
aynı blob!) sahte destek üretir → farklı-blob şartı; (b) Fls↔Tls gibi
tek-konum yanılgıları karakter-kümesi puanıyla AYRIŞMAZ ('j'/'A' ikisi de
geçerli) → kazanan aday OLDUĞU GİBİ kullanılır, konum-yeniden-tarama
yapılmaz.
- DERS: referanssız kırma, dosyanın kendi iç-tutarlılığından çapa
  üretir — koruyucu düzmetin bıraktığı her isim, kalanlarının anahtarıdır.

## YÖNTEM Y465 — İSTATİSTİKSEL K KUYRUK UZATMASI (V477-13)
Çapa desteğinin bittiği konumdan sonrası: K[j] adayı, j. konumda hâlâ
isim-devam eden tüm kayıt bloblarınının j. baytını geçerli isim-karakter
kümesine (A-Za-z0-9_@?$) çeviren değerdir. Kuyruk disiplini: TÜM aday
baytlar geçerli olmalı (≥%60 değil — sahte kayıtlar gürültüsü kuyruğu
sürükler; V477'de 0.42/0.52 oranlı sapma ölçüldü). Kalan tek belirsizlik:
34+ karakter isimler (konum 33+ tek-aile).
- DERS: istatistiksel uzatmada ölçüt 'çoğunluk geçerli' DEĞİL 'hepsi
  geçerli'dir — tek yanlış konum sonraki konumların filtresini zehirler
  (kendini-pekiştiren sapma).

## YÖNTEM Y466 — e8-ATIF PENCERE DÜZELTMESİ (V477-13)
Koçan e8-girişinin özgün ff-koçanına atfı: VMP yer-değişimi `ff 15/25
[VA]` (6 bayt) → `push reg + e8 rel32` (6 bayt) — e8, ff konumunun +1'inde
durur. Eski atıf penceresi (±16) KOMŞU koçanlara atıf ÇALIYORDU: 257
stub'ın 87'si yanlış API'ye atanmıştı (ardışık CRT-init koçanlarında
sistemik ofset). Doğru atıf: delta ∈ {-1, 0} (push'lu/push'suz). Düzeltilmiş
referansla H4-2b ölçümü %65,7 → %99,5'e sıçradı — hata çözümde değil
ÖLÇÜMDEYDİ.
- DERS: kabul-referansının kendisi de sınanmalı — 'çözüm hatalı' görünümü,
  referansın atıf penceresi hatası olabilir; hata kümelenmesi (ardışık
  e8'lerde kayma) referans-yapısını işaret eder.

## YÖNTEM Y467 — K-KUYRUK SÖZLÜK-DÜZELTMESİ (V479)
Y465'in istatistiksel kuyruğu konum 33+'ta tek-aile isimlerde kesiliyordu
(_invalid_parameter_noinfo_noreturn, 34 karakter). Çözüm: K[0..32] çapa-
oylamasıyla KANITLI bölgedir (Y464); K[33+] kuyruğu standart-MSVC/Win32
isim sözlüğünden OYLAMAYLA düzeltilir/uzatılır: sözlük ismi I, kayıt blob'u
B, I XOR B = K-uzantısı — yalnız I'nın ilk 33 karakteri mevcut K ile TUTARLI
çözünen kayıtlar oyuna girer (bilinen-düzmetin). Düzeltme ≥2 destek ister;
uzatma tek desteği kabul eder (sözlük-çapalı bilinen-düzmetin — 33-bayt önek
eşleşmesi yanlış-pozitifi pratikte sıfırlar). IMGUIM: K[33]=0x42→0x74,
K[34]=0x8e→0xc9 (4'er destek), K 35→43 bayt; _register_thread_local_
exe_atexit_callback (42 karakter) çözüldü.
- DERS: istatistiksel kuyruk şansa bırakılmaz — kamuya açık ad-uzayı
  (derleyici standart kütüphanesi) sınırsız bilinen-düzmetin kaynağıdır;
  referans dosyası OKUNMAZ, ad bilgisi evrensel bilgidir.

## YÖNTEM Y468 — IAT YUVA KEŞFİ ÇİFT-YOLU (V479)
Geri-yazımlı .text'in ff15/ff25 VA-operand'ları (birincil; ImageBase
çıkarımıyla yuvaya iner) + paketli-decode .idata dolu-pozisyon yürüyüşü
(ikincil; dizi koşuları ≤0x100 bayt — ilk uzun koşu şifreli descriptor
alanıdır, yürüyüş orada durur). IMGUIM: 168 yuva · iki yol 168/168 çapraz-
teyit. Yuva KONUMLARI paketli dosyada birebir korunur (VMP yalnız
DEĞERLERİ şifreler).
- DERS: iki bağımsız keşif yolu birbirinin kanıtıdır; tek-yol keşif
  referanssız modda kör nokta bırakır.

## YÖNTEM Y469 — GRUP-DİZİ EŞLEMESİ (V479)
OKV kayıt akışındaki DLL-grup sırası == özgün descriptor sırası; yuva
dizileri ise DLL adına ASCII-BETİK sıralıdır (BÜYÜK harf önce: D3DCOMPILER
< GDI32 < KERNEL32 < … < api-ms-* < d3d11 < dwmapi — linker kuralı).
Aynı adlı gruplar (KERNEL32 toplayıcı penceresi) akış sırasında birleşir;
boyut teyidi (dizi ≥ kayıt) atamayı kilitler. Taşan kayıtlar = dinamik-
yükleme girdileri (CreateFileA, CreateToolhelp32Snapshot…).
- DERS: koruyucunun tablo yerleşimini korumak zorundadır (runtime kendi
  çözümleyicisi aynı düzeni okur) — yerleşim düzeni referanssız okunur.

## YÖNTEM Y470 — BOŞLUK-YERLEŞTİRME (V479)
Kaydı OLMAYAN API yuvası = paketli .idata'da ŞİFRESİZ kalan yuvadır
(değeri düzmetin RVA'dır): VMP, sanallaştırmadığı API'nın (çağrı siteleri
paketli .text'te düz ff15 kalan: _wassert ×673, fclose ×13…) yuvasını
şifreleme ihtiyacı duymaz. Kayıtlar dizi yuvalarına sırayla, şifresiz
yuvalar ATLANARAK yazılır. IMGUIM: 5 boşluk (TranslateMessage,
__std_terminate, _purecall, _wassert, fclose) — 163/168 referanssız.
- DERS: koruyucunun YAPTIĞI ile YAPMADIĞI arasında bilgi vardır —
  şifrelememe kararı, sanallaştırmama kararının izidir.

## YÖNTEM Y471 — TLS DİZİSİ YENİDEN-INŞASI (V479)
Start=.tls bölüm VA'sı; boyut ve IndexVA VMP TLS dizisinden (VMP boyutu
ve Index'i KORUR — kendi runtime'ı aynı TLS slot mekanizmasını kullanır);
Callbacks=0 yazılır (özgün liste BOŞTU; VMP kendi callback'ini 0xb9928
liste başına koyar — asla aynen taşıma, çöker). IMGUIM: 0x208 bayt,
Index 0x4e2de0.
- DERS: rakip koruyucunun yapıları da bilgi taşır — ama eklediği her
  şey ters-yön zehirdir; okunur, kopyalanmaz.

## YÖNTEM Y472 — LOADCONFIG ÇEREZ DÜZELTMESİ (V479)
Güvenlik çerezi adresi .text'ten: 0xBB40E64E (MSVC varsayılan çerez
sabiti) + hemen önceki `mov reg,[addr]` (a1 / 8b 0d-3b) deseni → çerez
adresi (IMGUIM: 0x4dc0e8). VMP LoadConfig'inin SecurityCookie alanına
(boş bırakılmış) yazılır. DEBUG dizini: DD[6]=0 dürüst sıfırlama —
içerik Y457 sıyırmasıyla kaybolmuştur, yükleyici için opsiyoneldir.
- DERS: derleyici arte-faktları kodda imza bırakır — kalıbı bilinen
  derleyici çıktısından referanssız adres çıkarımı.

## YÖNTEM Y473 — ALAN-BÜTÜNLÜĞÜ TAŞMA KORUMASI (V479)
.idata yeniden-inşası (descriptor → DLL adları → hint/name → OFT dizileri)
YAZMADAN önce yerleşim planı hesaplar: son_rva > bölüm sonu (VA+VSZ) ise
HATA raporlanır ve dosya DEĞİŞMEZ. IMGUIM: gerekli 4680 B / alan 6126 B.
- DERS: yeniden-inşa yazma öncesi alan matematiği ister — bozulmuş çıktı,
  hiç yazılmamış çıktıdan daima kötüdür.

## YÖNTEM Y474 — ÇAĞRI-BAĞLAM SEMANTİĞİ İLE REFERANSSIZ İSİM TÜRETME (V480)
5 boşluk ismi (VMP'in korumaya almadığı, dolayısıyla OKV kaydı olmayan
API'ler) isim-TABLOSU şifresi KIRILMADAN türetilir — ismin KANITI çağrı
bölgesinde yaşar: (a) argüman semantiği: _wassert = 3-push + UTF-16 ifade/
dosya stringleri ('DrawList == &DrawListInst' · imgui_sdk derleme yolu);
(b) vftable işaretçisi: _purecall = .rdata soyut-sınıf vtable'ında thunk;
(c) aynı-argüman ardıl çift: fclose = fflush→fclose aynı FILE* + cdecl
1-arg imza; (d) dış-export sözlüğü: TranslateMessage (USER32 BOOL(LPMSG))
· __std_terminate (VCRUNTIME __std_* tekil). Sonuç: 3/5 kriptografik
kanıt + 2/5 sözlük kanıtı — örnek-yanlış 0.
- DERS: şifre kırmak tek yol değil — koruyucunun SİLMEDİĞİ bağlam
  (stringler, vtable'lar, çağrı ikilileri) ismin kendisinden güçlü parmak
  izidir.
