
## v0.10.0 — V488 (2026-12-13) · STRING MODELİ ÇÖZÜLDÜ: VA-bazlı XOR-CYCLE
### KIRILMA
- **Model keşfi (kanıtlı)**: `şifreli[VA] = S(düzmetin) ⊕ CYCLE[VA % 8]` —
  CYCLE = 32 16 14 06 22 26 34 36, S(0)=0. Çıpa: '%s, %.0fpx' @ 0x101be2c0
  (faz 0) + 's, %.0fpx' @ 0x101be281 (faz 1) — aynı sonek, aynı düzmetin.
- **V487 mono-F modeli ÇÜRÜTÜLDÜ**: Tohum-A yanlış hizalamaydı; kullanıcı 15'in
  '??????' çıktılarının nedeni model hatasıydı (S eksikliği değil).
- S-kutusu: 9 kanıtlı çift (kullanıcı 15'in %23'ü artık karakter-düzeyinde
  çözülüyor); 19 aday çift ayrı listede (SKHYNIXP31M2/fcmovnbe — doğrulanmadı).
- Tablo envanteri: 70 gerçek tablo (01xx00), 500 null-sonlu segment, 8636 karakter.
- string_sifre.py v0.10.0: coz_va/sval_oku/segmentlere_bol/tablolari_bul API;
  test_string_sifre.py yeniden yazıldı (9 test).
- Kalkan V488 (A7/A8): tarayıcı-HWBP izleyicisi + aralığa otomatik bahçe dikimi —
  derlendi; VMP anti-debug DR-denetimi nedeniyle süreç ölümü bulgusu (kanıtlı).
# CHANGELOG — vmp394 aracı

## V0.9.0 — AŞAMA STRINGS v2: MONO-F MODELİ (2026-12-13, V487)

İş-1 (V485-V487 dizisi): Singularity .data havuz şifresi — model mono-F
(tek-alfabetik ikame), F 18 kanıtlı çift; V481'in S⊕CYCLE modeli ÇÜRÜTÜLDÜ.

- **string_sifre.py YENİDEN YAZILDI (Aşama STRINGS v2)**: model
  `havuz[i] = F(düzmetin[i])` — konumdan bağımsız ikame. V485 kanıtları:
  Δ20/Δ194/Δ30 bayt-tekrarları 8'in katı değil (konum-XOR elenir); '14 06 2b 01'
  (Name) 8 hizanın tümünde 93 kez; en sık bayt 0x01 (2044×) = F('e').
  F_KANITLI 18 çift: Tohum-A 'Name: %s' (N,a,m,e,:,boşluk,%,s) + 'DriveName'
  (D,r,i,v) + 'generic' (g,n,c — r/i çapraz-doğrulama) + '3.11.3' (3,.,1).
  V481 S-kutusu ve 'ltE/ob/ET' okumaları GEÇERSİZ (faz-kirliliği) — kaldırıldı.
- **Şablon makinesi**: sablon_kalibi/sablon_esle (bilinen-bayt birebir eşleşme)
  + F_ogren (tüm konumlarda tutarlı + çelişkisiz aday kabulü — V486 dürüstlük
  kuralı koda gömüldü).
- **Yapı ölçümü (V487 dürüst düzeltme)**: satir_tekrar_analiz — tekrar satır
  kalıpları gerçek (≥460 grup; 'DriveName: %s' tarzı); V486 raporundaki
  '26-bayt sabit periyot' iddiası doğrulanamadı (aralıklar değişken: baskın
  64 ve 172-182). HWID alan-tablosu adresi düzeltildi: **0x10171934**
  (MachineGUID/DriveSerial/MACAddress/ProcessorID/DriveName/PCName +
  '...: %s' şablonları, hwid_data.json) — V486'daki 0xaa3940 yanlıştı.
- **CLI**: `--stage strings` artık mono-F sonucu döner (model anahtarı güncel).
- **Testler**: test_string_sifre.py 17 testle yeniden yazıldı (F enjektifliği,
  Tohum-A 18 konum, DriveName/generic imzaları, 112 sayfa, 15→2 sayfa eşleme,
  tekrar satır, uçtan uca + K13).
- **Kalan (dürüst)**: F'nin ~20 girişi; ?sName×16 / ??e :?ea?s×6 çok-dil menü
  satırları (fr/de/it/pt/ru/nl/ar kodları .rdata'da) — satır-satır şablon
  çözümü yöntem hazır; oyun-içi döküm F'yi tek geçişte tamamlar.

## V0.8.0 — AŞAMA STRINGS: .DATA PROGRAM-İÇİ STRING ŞİFRESİ (2026-12-11, V481)

İş-1 (V480 dizisi): Singularity .data menü sayfalarının şifresi — model
KANITLANDI, S-kutusu 20/74 karakter, kullanıcı 15'i sayfa-haritalı.
(**V487 notu**: bu sürümün S⊕CYCLE modeli V485'te çürütüldü — yukarıya bakın.)

- **string_sifre.py YENİ (Aşama STRINGS · `--stage strings`)**: Y481 model
  `havuz = S(P) ⊕ CYCLE[(i+φ)%8]` — CYCLE (32 16 14 06 22 26 34 36) literal
  koşuları null-dolgu kanıtı (S(0)=0; .data'da **2.336** ≥6B koşu) ·
  Y481-a sayfa ayrıştırıcı ([01][xx 00][ofset-dizisi][00 00][havuz][kuyruk];
  aile penceresi .data ilk 0xD000 → **112 sayfa**) · Y481-b faz türetimi
  (padding-skoru; dağılım {0:34, 4:20, ...}) · Y481-c S-kutusu 20 giriş
  (çapalar: Name/Mobs/ntdll/DESKTOP- ↔ .rdata sözlüğü; kelime-içi tekrar
  doğrulaması — ntdll'in çift 'l'si kendi-içi kanıt) · Y481-d kullanıcı 15
  stringi iki sayfaya eşlendi (havuz+126..244 → sayfa @+0x664; +25..218 →
  @+0x7b8) + kısmi çözüm (S %27 doluluk).
- **CLI**: `--stage strings` (V481); tespit-kapısı artık yalnız gerçek
  unpack aşamalarında zorlanır — strings UNPACKED girdide de koşar
  (Singularity.vmp.UNPACKED.dll üstünde uçtan uca).
- **pe32**: `bolum(ad)` yardımcısı.
- **ÖLÇÜM**: 112 sayfa · 2.336 CYCLE-koşu · faz {0:34,4:20,2:12,1:12,3:11,
  5:8,6:8,7:7} · S 20 giriş · düzmetin domain'i = HWID-spoofer veri tabanı
  (SSD modelleri, satıcı adları, ntdll, DESKTOP-, menü kelimeleri).
- **Testler**: 15 yeni (test_string_sifre.py) → **178/178 yeşil**.
- **Kalan (dürüst)**: S'nin ~54 karakteri (yöntem hazır — aynı tarama turu);
  padding'siz sayfalarda near-duplicate faz kısıtı; kullanıcı 15'in tam
  düzmetini S tamamlanınca tek geçişte çıkar.

## V0.7.0 — AŞAMA İDATA: FULLUNPACK ÇALIŞTIRİLABİLİRLİĞİ (2026-12-11, V479)

H4-2c dilim-1: FULLUNPACK_v2 PE yükleyicisinde AÇILABİLSİN diye eksik
yapılar referanssız yeniden-inşa edilir → **FULLUNPACK_v3**.

- **asama_idata.py YENİ (Aşama İDATA · `--stage idata`)**: Y467 K-kuyruk
  sözlük-düzeltmesi (K[33+] bilinen-düzmetin oylaması; IMGUIM: K
  35→43 B, _invalid_parameter_noinfo_noreturn +
  _register_thread_local_exe_atexit_callback çözüldü) · Y468 IAT yuva
  keşfi çift-yolu (ff15/ff25 VA-operand taraması + paketli .idata
  dolu-pozisyon yürüyüşü; 168/168 çapraz-teyit) · Y469 grup-dizi eşlemesi
  (yuva dizileri DLL adına ASCII-betik sıralı; aynı adlı gruplar birleşir)
  · Y470 boşluk-yerleştirme (şifresiz yuva = VMP'in sanallaştırmadığı API;
  5 boşluk: TranslateMessage ailesi) · Y471 TLS dizisi yeniden-inşası
  (boyut+Index VMP dizisinden; Callbacks=0 — VMP callback'i taşınmaz) ·
  Y472 LoadConfig çerez düzeltmesi (0xBB40E64E deseni; 0→0x4dc0e8) ·
  Y473 alan-bütünlüğü taşma koruması.
- **ÖLÇÜM**: .idata import yeniden-inşası **163/168 referanssız (%97) ·
  168/168 kabul (%100 — Y458 ölçüm kuralı)**; descriptor zinciri bağımsız
  çözümleyiciyle hatasız açılır (18 DLL · 168 API); DD[1]=0xe4620 ·
  DD[12]=0xe4000+0x5f4 · DD[6]=0 (dürüst) · TLS kuruldu.
- **K13 yumuşak davranış**: MOB/SING/SING2 (OKV+ IData sınıfı dışı ya da
  .idata'sız profiller) `durum: yok` ile raporlanır — boru hattı asla
  düşmez.
- **Test 146 → 163** (+17: Y467-Y473 birim + sentetik gidiş-dönüş + IMGUIM
  altın kabulü). Yöntem kataloğu 457 → **464/464** (Y467-Y473 'aracta').

## V0.6.0 — TEK PROJE (2026-12-11): tek klasör, tek komut, sıfır dış-bağımlılık

Kullanıcı talebiyle kurulan **TEK PROJE** klasörü: Project.py tek giriş
noktası + vmp394 paketi + knowledge/ + doc/ + tests/ + work/ (altın
ikililer) + download/ (V372-V477 arşivi) — "vXXX klasöründeki betiği
kullan" dönemi KAPALDI.

- **asama_okv.py YENİ (Aşama OKV)**: V476/V477 zinciri pakete taşındı —
  kayıt dizisi taraması (Y462) + konumsal-XOR isim şifresi (Y463) +
  çapraz-destekli K önyüklemesi (Y464/Y465) + referanssız import
  tablosu + FULLUNPACK (Y456/Y458) + --referans ile koçan geri-yazımı
  (V473-3). Entegrasyon kanıtı: **FULLUNPACK_v2.exe sha256 V477
  üretimiyle BAYT-ÖZDEŞ** (5fcef2e2…dae7a).
- **BERABERLİK ÇÖZÜCÜ**: çapa-oylamasındaki eşit-oy konumları (IMGUIM
  konum 30: 18-18) artık tam-geçerli-çözüm sayısıyla deterministik
  ayırt edilir (V477 koşusu set-sırası şansına dayanmıyordu artık).
- **Ö79 KEŞFİ (bu tur)**: OKV kayıt dizisi AİLE-GENELİ import
  korumasıdır — MOB (408 kayıt/298 girdi) · SING (472/308) · SING2
  (411/351) · IMGUIM (1031/262): 4/4 örnekte referanssız; PathStripPathA
  (V390 mini-IAT) ve d3dx9_43 (V376/V473 envanterleri) bağımsız teyit.
- **izleme.py YENİ**: İzleme-6 + λ=3,0 protokolü (K9/K10 — salt-okur;
  hit gelirse hazır komut bloğu, otomatik restart YOK).
- **CLI**: okv aşaması + izleme komutu; Project.py kök girişi +
  `Project.py test` (tüm paket).
- Test: 134 → **154** (test_okv 12 + 6 alt-test; sentetik fikstür +
  IMGUIM altın + aile envanteri Ö79). knowledge/okv.yaml YENİ.

## V477 (2026-12-11) — H4-2b KAPANIŞI: import isim şifresi referanssız kırıldı (2026-12-11) — H4-2b KAPANIŞI: import isim şifresi referanssız kırıldı

.Okv çözümleyici tablosunun statik kırığı (Ö69-Ö78): deterministik okuma
kestirimi (Y459) → koçan-tablo paylaşım kanunu (Y460) → terminal-duyarlılık
(Y461) → .]9M kayıt dizisi 12-bayt [dll][isim][.Okv-T] ~660 kayıt (Y462) →
konumsal-XOR isim şifresi blob=isim⊕K(i) (Y463) → çapa-oylamalı referanssız
K önyüklemesi (Y464: .]9M düzmetin DLL adları + hint/name + .Okv CRT grubu)
→ istatistiksel kuyruk (Y465) → e8-atıf pencere düzeltmesi (Y466: eski ±16
pencere 87/257 stub'ı komşuya atıyordu — hata ölçümdeymiş).
**Koçan↔API ad bağlaması: %94,5 REFERANSSIZ (205/217, ≥%90 kabulü ✅) ·
%99,5 tam-K (216/217)** · 266 girdilik referanssız import tablosu (DLL
grup başlıkları dahil) · FULLUNPACK v2 .text farkı 2284→53 bayt (%0,007).
K evrensel DEĞİL (dosya-başına; MOB/SING/SING2 testi negatif) — önyükleme
her dosyada çalışır. **GOD_SSS_TIER_REHBERI.md yeni teslimat** (dört-a
tanımı · M1-M12 ~%94 · MVP ~4-6 puan). SING2 .data:1075CD0E string
tablosu dürüstçe AÇIK kalem (basit şifre aileleri + VA-referans negatif;
Y42-kampanyası sıradaki). Yöntem kataloğu 449 → **457/457** (Y459-Y466).
Test 133+1s + test_yontem 7/7.

## V476 (2026-12-10) — H4-adım-2 keşif dilimi + kopyasız FULLUNPACK

H4-adım-2'nin yapısal keşfi: .idata yapı-haritası (IAT+OFT şifreli
diziler, sıyrılmış isim tabloları, 5 şifresiz yuva) + anahtar-akışı aile
testleri (Y17-rotl/doğrusal EŞLEŞMEDİ) + kalıcı-18 (.]9M/.x') + stub
erişim günlüğü (stub'lar .idata OKUMAZ; çözümleyici tablo .Okv'de) +
**kopyasız FULLUNPACK** (Y458: özgün dosya üretim yolunda asla) +
.rdata metadata-sıyırma (Y457: debug/PDB strip, TLS taşıma, safe-SEH).
Yöntem kataloğu 445 → **449/449** (Y455-Y458). Test 134/134.

## v0.5.0 — V475 (2026-12-10)

H4 adım-1: **x86-32 alt-küme emülatörü** + belirsizlik-izli çoklu-yol
gerçek-iz izleme (Ö61-Ö64) + **YÖNTEM KATALOĞU kapanışı** (445/445 Y) +
içine-bakma kampanyası (lisans/ImGui/paket/pattern envanteri).

### Eklenenler
- **`vmp394/emulatu.py` (yeni, ~1000 satır):** x86-32 alt-küme yürütücü —
  tam bayrak semantiği (inc/dec CF korur · imul taşması tam çarpımdan ·
  shift &31 · 16-bit üst-yarı · 8-bit yazmaç eşlemesi), SIB/disp32,
  pushfd/popfd, xadd/bt*/movzx/movsx/bswap/cmovcc/setcc, aam/aad/xlat,
  loop/jecxz; seyrek sayfalı Bellek (yumuşak mod + yazma günlüğü ile
  geri sarma); leke izi (retaddr tohumu + SABİT tohumu + bellek-yuvası
  lekeleri — Ö62); belirsizlik izi + `DalBelirsiz` çatal sinyali.
- **`coklu_yol_izle()`:** belirsiz koşullu dallarda İKİ yön de aranır
  (geri-sarmalı DFS); kod-içi dolaylı call/jmp zincir halkası olarak
  izlenir (yalnız dışsal/çalışma-zamanı hedef terminal); deterministik
  terminal (belirsizlik=0) = kimlik adayı.
- **`emulator_asamasi()` + CLI bağlantısı:** `--stage devirt`
  (referanssız) artık `emulator` bloğu üretir — durum dağılımı,
  deterministik terminal oranı, örnekler (kanıt alanlı).
- **`knowledge/yontem_endeksi.yaml`:** 445/445 Y-yöntemin tam kataloğu
  (başlık + kanıt + kategori + durum: 14 aracta · 13 belge · 418 arşiv);
  durum iddiaları kod-gözlemiyle doğrulanır (öz-atıf kirliliği engelli).
- **İçine bakma (scripts/v475_5):** üç hedefin decode+ham içeriğinde
  lisans/ImGui/CG-protokol/pattern envanteri — SING2 token formu
  (`[Singularity (Beta)] Enter your token:`), SING 72 HEADER_CG_* + 17
  hook + 18 pattern imzası + cheat-engine/scylla tespiti, MOB
  ActivationRequest sınıfları + imgui_impl_dx11, hepsi Dear ImGui 1.90.6.

### Kanıtlar
- IMGUIM canlı: 40-80 stub 0,5-2 sn; 14/80 deterministik dolaylı duruş;
  küme ayrışması 14/14 tekil; `fseek→0x70fad40e ≠ fseek→0x42026600`
  (kimlik koçan-başına — Ö64 dürüst kabul: ad-bağlama H4-2'de).
- SIB sabit-iptali canlı: `xchg esi,[esp+ebx+0x8e756a5e]` → [esp+0x10];
  `mov ebx,[esp+ecx+0x9dd9b30c]` → [esp+0xC] (V474-1 "hatalı erişim"
  sanılan erişim gerçek).
- Retaddr tiyatrosu çözüldü (Ö62): kimlik kanalı SABİTLERDE.

### Testler
- **134/134** (98 → 134): +24 test_emulatu (bayrak/SIB/decoy-yama/leke/
  duruş birim testleri) · +7 test_yontem (katalog bütünlüğü: kayıp yok,
  durum doğrulaması, çekirdek-14) · +5 test_devirt (emulator aşaması).

## v0.4.2 — V474 (2026-12-10)

Aşama H adım-3 ilk dilim: REFERANSSIZ devirt — e8→VM envanteri + stub
anatomisi + dinamik isim kayıtları (Ö56-Ö60) + SING2 tam statik unpack
çıktısı.

### Eklenenler
- **Referanssız envanter — `referanssız_envanter()`:** decode .text'te
  e8-rel32 → VM-bölümü taraması; hiçbir özgün dosya gerekmez. IMGUIM:
  437 aday = referanslı 411 girişin TAMAMI + 26 aday-operand (testle
  kapsam doğrulandı) · SING2: 1166 giriş (697 koçan-tarzı push+e8).
- **Stub anatomisi — `vm_stub_anatomi()`:** decode VM akışından prolog
  sınıfları (IMGUIM push/e8 · SING2 %99,6 NOP-öncülü — aile parmakizi),
  decoy-yama kanıtı (`9c 81 44 24 04` — dönüş adresi yaması, Ö56),
  derin imm32 benzersizlik ölçümü (IMGUIM 191/193 · SING2 560/581 →
  kimlik aritmetik zincirde, hash doğrudan gömülmez — Ö59),
  VIP=RETADDR deseni (`mov reg,[esp+4]`, Y34-Y35 kanunu — SING2'de
  görünür).
- **Dinamik isim kayıtları — `dinamik_isim_kayitlari()`:** paketli-ham
  bölümlerde `\x00\x00İsim\x00` hint/name kayıtları + DLL adları
  referanssız kurtarılır: IMGUIM 18 DLL (özgün import setinin tamamı) +
  23 kayıt (D3D11/D3DCompile/ShellExecuteA...) · SING2 21 DLL
  (WS2_32/bcrypt/d3dx9_43 — soy genişlemesi). Decode-hedefi bölümler
  atlanır (malzemeleşmiş .Okv yanlış-pozitifi 401→23).
- **CLI:** `--stage devirt` (referanssız) artık envanter+anatomi+isim
  üretir (eskiden yalnız bilgilendirme mesajı).
- **`vm_bolumu_bul()` max-VA kuralı:** VMP VM bölümünü özgün bölümlerin
  sonuna ekler — SING2'de max-vsz kuralı .data'yı (6,2 MB özgün veri)
  yanlış seçiyordu; düzeltildi (.fyb0).

### Düzeltmeler (dürüst rapor)
- **Ö60 — V473-2b anatomi düzeltmesi:** VM bölümü rsz=0 olduğundan
  baytları yalnız DECODE akıştan okunabilir; V473-2b/2c ham-yanlış-ofset
  okumuştu ("ilk-bayt düzgün-rastgele" bulgusu çöptü). Doğru ölçüm:
  ilk-bayt push/pop bandında YIĞINLIK (IMGUIM), NOP-öncülü (SING2).
- **decode .idata (IMGUIM):** orijinal import yapısı YOK (0/168 API adı,
  0 DLL adı) — 16-bayt şifreli kümeler (çalışma-zamanı import
  çalışma-alanı); "import dizini yok edildi" bulgusunun sınırları netleşti.

### Ölçüm kanıtları
- IMGUIM: 437 aday ⊇ 411 doğrulanmış (test: koçan-e8 alt kümesi).
- Derin imm32: basit hash aileleri (crc32 · rol/ror±add/xor ×7 girdi
  biçimi · çarpma P'leri) EŞLEŞMEDİ — emülatör (Y73 handler çözümü)
  sonraki halka.
- Testler: test_devirt 8 → 18 — toplam **98/98** (1 koşullu skip).
- SING2 tam unpack: `download/Singularity.vmp.UNPACKED.dll`
  (tespit 5/5 · 4 akış · 4 bölüm malzemeleşme · OEP tek aday 0xc81a0 ·
  tohum 2.719 site · referanssız devirt 1.166 giriş).

## v0.4.1 — V473 (2026-12-10)

Aşama H adım-1/2: import-koçan envanteri + referanslı IAT geri-yazım (asama_devirt)
+ SING2 profili (Singularity.vmp.dll — 5. matris örneği).

### Eklenenler
- **Aşama H adım-1/2 — asama_devirt.py:** koçan envanteri (ff25/ff15 →
  VA-operand düzeltmesi) + IAT dizini kurtarma (DataDirectory sıfırlı olsa
  bile .idata NameRVA işaretlerinden — Ö53) + referanslı geri-yazım:
  408/408 koçan + ikinci tur 13 bölge → IMGUIM .text 752128/752128
  BAYT-ÖZDEŞ (Ö54). CLI: `--stage devirt --referans <özgün>`.
- **SING2 profili (4. gerçek örnek):** Singularity.vmp.dll (.fyb ailesi) —
  tespit 5/5 (KB ad-ailelerine .fyb eklendi) · 4 LZMA akışı · kalıcı-IAT
  .fyb1 (32 hedef→.fyb2, .UzA1 rol paraleli) · reloc KORUNMUŞ (185 HIGHLOW,
  eski SING ile özdeş) · aynı yazılım soyu (xinput+sbiedll+metin2_map_c1)
  FARKLI bina (.text örtüşme 0/204 — Ö50) · OEP 0xc81a0 DllMain tek aday.
- **KB:** imzalar_v2.yaml v2 — SING2 profili + sing2_olcumler bloğu +
  motor sabiti dördüncü örnek (SING2 0x72c68e) · imzalar.yaml .fyb ailesi.
- **Ölçüm düzeltmeleri (Ö52):** IMGUIM gerçek değişim 421 nokta (V471'in
  162 kümeleşmiş bölge sayımı düzeltildi); VMP seçici koruma — 1179 ff'nin
  689'u bayt-aynı kalmış.
- **Testler:** test_devirt.py (8) + test_surum +8 → 25 — toplam **88/88**.

### Kanıtlar
- IMGUIM .text geri-yazım: tam_fark_bayt=0, 752128/752128 bayt-özdeş.
- Matris: 5 örnek · 4 tamam · 0 uyumsuz; universalAllver 2/12.
- VM girişleri (411 benzersiz) mutasyon-şifreli, gömülü API adı YOK —
  referanssız mod (handler hash çözümü) sonraki halka.

## v0.4.0 — V471+V472 (2026-12-10)

Sürüm matrisi (Aşama D) + EXE-OEP yolu + ilk aile-dışı canlı doğrulama (IMGUIM çifti)
+ BL_07/BL_08 yöntem-kataloğu belgeleri (Aşama E).

### Eklenenler
- **Aşama S — sürüm matrisi (V471):** asama_surum.py — profil parmak izi
  (11 yapısal alan) + sınıflama (MOB/SING/IMGUIM) + motor değişmezleri;
  `python3 -m vmp394 matris` tek komut; `--stage surum` unpack hattına gömülü.
- **IMGUIM profili (ilk aile-dışı canlı örnek):** kullanıcı teslimi çift
  (ImguimDemo.vmp.exe + ImguimDemo.exe) — tespit 3/5 doğru davranış;
  7 LZMA akışı decode; .data/.tls/.00cfg özgünle BAYT-ÖZDEŞ; .text %99,5
  özdeş (162 bölge: 153 import-koçanı); .idata %62,8 yok-edilmiş;
  CRT 0xb1dcd bayt-özdeş sağlam.
- **EXE-OEP yolu (Ö31/Ö40-41):** CRT kuyruk-zincir imzası
  (e8????????e9????????cccc) — 3 aday/0 yanlış-pozitif; sha-anahtarlı
  bilinen-dosya doğrulaması + thunk raporu (VM yönlendirmesi dürüst raporlanır).
- **KB:** imzalar_v2.yaml (profiller + parmak izi + motor değişmezleri +
  universalAllver 12 bekleyen slot) · oep.yaml EXE bölümü · altin.yaml
  IMGUIM çifti + bölüm-düzeyi kabul kuralı.
- **Belgeler (V472):** BL_07_Mutasyon.md (Y13/Y14/Y73 üçlüleri + Aşama H
  planı) · BL_08_ULTRA.md (Y15/Y31/Y32 + sürüm taşınmazlığı uyarısı).
- **Testler:** test_surum.py (17): matris 4 örnek · IMGUIM çift-doğrulama
  (dif sabitleri + CRT 32/32 + profil ayrıştırma + CLI duman) — toplam 72/72.

### Kanıtlar
- Matris: 3 gerçek örnek tamam / 0 uyumsuz; IMGUIM_orijinal TEMIZ.
- Çift: .data/.tls/.00cfg bayt-özdeş; .text dif 2.284 B / 162 bölge /
  4×ff25+149×ff15 (ölçülmüş sabitler, kalıcı regresyon).
- OEP: CRT 32/32 birebir; adaylar [0x94eec, 0xb1b7c, 0xb1dcd] gerçek dahil.
- Motor değişmezleri: props tekil × 3 örnek · tablo Src=RVA × 3 · decode ≠ ∅ × 3.

## v0.1.0 — V468 (2026-12-10)

İlk sürüm: tek-komut "dosya → teşhis → aç" hattı (KAPASITE_ENVANTERİ D-2 çekirdeği).

### Eklenenler
- **Aşama 1 — tespit:** S1-S5 yapısal imzalar + teşhis + parmak izi
  (V467 tespitçi davranış birebir; 7/7 test devamlılığı).
- **Aşama 2 — LZMA:** props → PACKER_INFO (Src=RVA yorumu önce, ham yedek) →
  FORMAT_RAW decode (LZMA1, dict 1<<24, lc3 lp0 pb2); sessiz-sıfır tuzağına
  karşı katı boş-çıktı denetimi (V335 dersi).
- **Aşama 3 — malzemeleştirme:** altın-düzen PE yeniden-inşası (RSZ=akış
  uzunluğu, sıralı append, EP dokunulmaz) — MOB+SING **sha256 altınla bayt-özdeş**.
- **Aşama 4 — import (çift-mod):** Mod A akış-içi düzmetin DLL taraması;
  Mod B Y17 known-plaintext (4-dilim + 3-dilim/zincir-filtre fallback).
- **Aşama 5 — OEP:** maskeli DllMain prolog taraması (6D/7D) + aile-bilinen
  değer + 32/32 doğrulama; EP yazımı yalnız --oep-duzurt ile, doğrulanmış
  adayla (insan-onay protokolü).
- **Bilgi tabanı:** knowledge/*.yaml (imzalar, lzma, bolumler, import, oep,
  altin) — mini-YAML ayrıştırıcı, sıfır bağımlılık; MD↔YAML↔kod çapraz testi.
- **Belgeler:** doc/BL_01..BL_05 + DEV_PROJECT_GUIDE.md (15 kilitli karar +
  yol haritası + 15 canlı ölçüm).
- **Güvenlik:** salt-okur girdi; out/<sha256>/ kum havuzu; 512MB decode üst
  sınırı; katı hata raporu (aranan/bakılan/bulunan/neden).

### Kanıtlar
- Altın: 2/2 sha256 bayt-özdeşlik (MOB 4bbc8e5c…, SING a5f7a7bf…).
- Tespit: 7/7 (V467 devamlılığı).
- Fikstür: sentetik packed-PE roundtrip; LZMA format roundtrip; Y17 4-dilim;
  3-dilim + zincir-filtre; kısa-kayıt belirsizliği olgusu; yanlış-metin
  yanlış-pozitif yokluğu.
- Toplam: 27/27 test yeşil.

### Bilimsel bulgular (bu sürümde)
- PACKER_INFO Src alanı RVA uzayındadır (Y16 netleştirmesi).
- Malzemeleştirme kuralı (Ö8) altın dosyalardan türetildi ve kanıtlandı.
- DllMain prologu iki varyanttır: 83 6D (sub) / 83 7D (cmp) — maskeli desen.
- Y17 çapa hatası: şifreli metin düz-metin baytıyla aranamaz.
- Y17 kısa-kayıt belirsizliği: <24 B kayıtlarda key[1] altı biti temelden
  belirsiz; ≥25 B tek kayıt yeterli.

## v0.2.0 — V469 (2026-12-10)

Aşama 6 — devirt tohum raporu: "saatler" katmanına (devirt) statik girdi üretimi.

### Eklenenler
- **Aşama 6 — tohum (`--stage tohum` / all):** Y158 süpürme+hizalı yürüyüş ·
  Y161 kararlanabilir-jcc kuyruk izleme · Y167 aile-profili bölüm seçimi
  (MOB .retard1 · SING .UzA0; bilinmeyen profilde otomatik).
- **x86mini:** sıfır-bağımlılık x86-32 çözücü (uzunluk tam alfabe + anlamsal
  alt küme; FPU/grup geçerlilik tabloları capstone 5.0.9'dan türetilmiş) —
  capstone küme-paritesi %99,3/%99,5 (4,1 M talimat); 7 MB bölüm ≈ 6 s.
- **Site envanteri:** MOB 2.970 (+%5,2) · SING 1.997 (−%5,2) — kabul bandı
  ±%6 (KB tohum.yaml'da gerekçeli: iki metodolojik varyant hedefi iki yönden
  sınıyor; V389 yürüyüş uygulamasının birebir kopyası arşivlenmemiş).
- **Tramplen kataloğu:** MOB 4 (Y161 bilinen 0x70aab2·0xbc5cd8 ✓ + 2 yeni) ·
  SING 3 (Y167 bilinen 0x45dd13 ✓ + 2 yeni).
- **L1/L2 adayları:** 57C3/56C3 konum listesi + KB-bilinen üyelik doğrulaması
  (MOB L1 0x56e150 ✓ · L2 0x74c9a0 ✓).
- **Çıktılar:** manifest `tohum` bölümü + kum havuzuna tam liste
  (`tohum_siteleri.json`: site + dispatch-sonu RVA'ları).
- **Bilgi tabanı:** knowledge/tohum.yaml (referans sayılar, kalibrasyon
  sabitleri, bilinen tramplen/L1L2, V462 L2 sözlüğü 41 adres).
- **Belgeler:** doc/BL_06_Devirt_Tohum.md · rehber Ö16-Ö20 ölçümleri.
- **Testler:** 12 yeni (altın bantlar · tramplen/L1L2 üyelik · sentetik
  mini-VM 3 sınıf + reddedilenler · x86mini semantiği · KB çapraz) → 39/39.

### Bilimsel bulgular (V469)
1. Süpürme alfabesi: lodsd dahil değilse SING −%8 (Y158'in 'TÜM yükleme'
   ifadesi harfiyen doğru).
2. Ret-iptal katı kuralı −%16 maliyetler — junk-ret geçişi doğru denge.
3. Jcc kararı yalnız işaretsiz koşullardan türetilebilir (jne/jg/jl
   stream>yığın değişmeziyle kararlanamaz — Y161 kümesinin ilkesel doğruluğu).
4. Yükleme-sınırı: yürüyüş son_rva hariç tutar — tramplen bölüm sonundaysa
   site kaybolur (sentetik fikstür dersi).

## v0.3.0 — V470 (2026-12-10)

Karşı-üretim kapsülü: kapalı döngü (Y24/Y25) — üret → tespit → aç → kanıtıyla
karşılaştır. Yeni dosya × 5 ayar: teşhis doğru + unpack tam.

### Eklenenler
- **uretici.py — motor-vekili fikstür üreticisi:** aile paketleme biçimini
  (props + PACKER_INFO + FORMAT_RAW akışları + rsz=0 bölümleri + .UzA1 IAT
  tablosu) birebir üretir; DETERMİNİSTİK (hashlib tohumları) → KB sha256'leri
  yeniden-üretimle çapraz denetlenir.
- **5 ayar kataloğu:** A MOB-temel (OEP 0x9EB0 + KB 32/32) · B SING/.UzA1 IAT
  (24 geçerli RVA dwordu, OEP 0x5F070) · C Y17-şifreli import (Mod B,
  key=0x7114E936, ham kopya = V333 düzeni) · D hizasız akış (0x1234→0x1400) +
  çoklu OEP (gerçek 0x24680 + yem 0xCF901) · E akışsız rsz=0 bölüm tuzağı +
  yerleşim varyasyonu.
- **7 halkalı kabul zinciri (×5):** tespit 5/5 · akış↔altın bayt-bayt · unpack
  sha256 ↔ BAĞIMSIZ altın kodlaması · import (Mod A isim / Mod B key) · OEP
  aday gerçekle eşit · tohum koşusu · altın ACILMIS — **5/5 TAM + CLI rc=0**.
- **Regresyon havuzu:** work/karsi_uretim/ (10 dosya, ~13 MB; yeniden
  üretilebilir) + knowledge/karsi_uretim.yaml + doc/BL_12_Kapali_Dongu.md.
- **Testler:** 16 yeni (test_karsi_uretim.py) → **55/55 yeşil**.

### Düzeltilen hatalar (kapsülün ilk koşuşta yakaladıkları — Ö22)
1. **asama_import Mod B ölü-yolu:** `_y17_fallback` KB'den yanlış yoldan okuyordu
   (`import.bilinen_metin_listesi` → doğru: `import.mod_b_sifreli_y17.…`);
   V468'in 27 testi Mod A hep dolu olduğundan bu yolu hiç koşmamıştı. Ayar C
   ilk koşuşta KeyError ile yakaladı → düzeltildi + uçtan uca kanıtlandı.
2. **x86mini tampon-ucu:** işlenenleri bölüm sonunu aşan talimat (son baytta
   jcc disp8'i) `buf[j-1]` IndexError üretirdi → `j > n` → 1-bayt skipdata
   koruması; süpürme artık her bölüm boyunda güvenli (V469'un 4,1 M talimatlık
   gerçek-bölüm süpürmeleri bu uç-duruma rastlamamıştı).

### Bilimsel bulgular (V470)
1. V468-0d malzemeleştirme kuralı İKİ bağımsız kodlamada 5/5 ayarda
   bayt-özdeş — kural metni belirsiz değil (Ö21).
2. Akışsız rsz=0 bölüm dokunulmazlığı ilk kez uçtan uca kanıtlandı (Ö23).
3. Hizasız akış yuvarlaması + sıfır-dolgu yolu canlı (risk tablosu maddesi
   artık kalıcı test, Ö24).
4. Çoklu-aday protokolü + `--oep-duzurt` RED kapısı canlı: doğrulanmamış adayla
   EP yazımı engellendi, unpack kendisi TAM kaldı (Ö25).
5. İsim-yapışması dersi: düzmetin isim bloğu öncesinde öncü NUL gerekli
   ('ud3d9.dll' yanılsaması — Ö26).

## V485 (2026-12-13) — string şifresi model kırılması
- Mono-F (tek-alfabetik ikame) kanıt zinciri: 3 farklı-hiza tekrar çifti + 8-hiza desen dağılımı
- V481 S⊕CYCLE modeli dürüstçe çürütüldü (pozisyon-bulaşık yaratık)
- 4 koşu-zamanı deneyi: +0x75361 canlı, kalkan-kanca/VMP çatışması (stealth=acik kuralı),
  ASLR-rebase ayrımı, string havuzlarının oyun-dışı çözülmediği kanıtı
- Yeni araçlar: dump_host.exe / dump_host2.exe (koşu-zamanı .data anlık-görüntüleme)
- Teslim: SIFRELI_STRINGLER_SINGULARITY_V485.md + STRING_SIFRE_COZUM_V485.md + DENETIM_VRAPOR_TARAMA_V485.md
- Metrik: GOD_SSS_TIER ~%97 · DEV_PROJECT_GUIDE ~%96

## V486 (2026-12-13)
- F: 8→18 kanıtlı çift (imza-eşleşme çapa yöntemi: DriveName/generic/3.11.3)
- 26-bayt tablo periyodu + .rdata HWID alan-tablosu bağlamı (0xaa3940)
- kalkan cikis_guard=acik modu (A4-only) — kalkan-önce sırası VMP yükleme bozmadı (kanıtlı)
- D3D panel: kal8/9/10; +0x75361 Event1003... Event1000 + VEH sessiz — dürüst rapor
