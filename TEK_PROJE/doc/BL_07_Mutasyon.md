# BL_07 — MUTATION (statik devirt: junk-ayıklama + birebir geri kazanım)

**Bileşen:** 07/12 · **Durum:** yöntem-kataloğu → Aşama H (araç-dışı, kanıtlanmış) ·
**Kaynak yöntemler:** Y13, Y14, Y15, Y73 (V324, V327-V328, V377, V391)

## 1. Problem tanımı

VMProtect **mutasyonu** orijinal talimat dizisini TAŞIMAZ; arasına **junk**
gömer. Sonuç: orijinal dizinin tamamı gövde içinde mevcuttur — tek koşulla:
junk hizayı bozduğu için **doğrusal disassembler orijinali göremez**. Amaç,
mutasyon gövdesinden özgün talimat dizisini, junk haritasıyla birlikte ve
birebir (kanıtla) geri kazanmaktır.

Ölçülmüş yoğunluk: junk ~%55 (~35 ölü blok) — tamamı **sonuç-etkisiz**
kanıtlı (ölü-yazmaç/ölü-bayrak sınıfları).

## 2. Yöntem üçlüleri (girdi / algoritma / çıktı)

### Y13 — Mutasyon gövdesinden birebir statik çıkarma [V324]

| | |
|---|---|
| **Girdi** | mutasyon gövdesi baytları (bölüm + ofset aralığı); özgün talimatların İMZA seti (opkod + çözülmüş hedef) |
| **Algoritma** | (aşağıda, 5 adım) |
| **Çıktı** | özgün talimat dizisi (birebir) + junk haritası (konum/sınıf) + dal-hedef doğrulama tablosu |
| **Kanıt** | 42/42 talimat + 3/3 dal + 11/11 RIP-hedef birebir (kullanıcının 42 satırlık listesine karşı) |

**Algoritma (5 adım):**

1. **İmza = opkod + RIP-göreli hedefin ÇÖZÜLMÜŞ ADRESİ.** Disp baytları
   DEĞİL: `lea rcx,[dx]` için `48 8D 0D` + hedef `0x140003230`. Mutasyon
   talimatı uzasa/yer değiştirse bile **hedef sembol aynı kalır** — imza
   bayt-dizisi değil sembol-çiftidir.
2. **Her-hiza çözümleme:** gövde boyunca HER bayt ofsetinden 1 talimat
   çözülür (capstone veya x86mini). Junk hizayı bozar → doğrusal akış
   yetersiz; O(n) aday-talimat havuzu kurulur.
3. **Derleyici eşdeğerlik sınıfları:** `add rcx,rdx` ≡ `lea rcx,[rcx+rdx]`
   (`48 01 D1` / `48 8D 0C 11` / `48 8D 0C 91` / `48 8D 0C 13` ailesi).
   Eşleşme **bayt-birebir değil SEMANTİK-birebir** yapılır.
4. **Dal hedefi doğrulaması:** göreli dallar (+2C, +92 örnekleri) gövde
   içinde hedef VA'ya çözülür; imza zinciri dallarla kapanır.
5. **Junk sınıflandırma:** ölü-yazmaç (yazdığı yazmaç sonraki talimatla
   eziliyor) · ölü-bayrak (`clc/stc/cmc/cdq/setl/sahf` — hiçbir dal
   tüketmiyor) · akış-jmp (`e9 00000000`) · diğer. Her junk bloğu
   sonuç-etkisizliğiyle KANITLANIR (varsayılmaz).

### Y14 — Komut→tip semantik etiketleme [V327-V328]

| | |
|---|---|
| **Girdi** | VM komut izleri (dispatch-arası): yazmaç deltaları + bellek olayları + WrapPos giriş/çıkış kanıtları |
| **Algoritma** | her komut, delta-imzasıyla 42-tip sınıfına bağlanır: LOAD/STORE/RMW/CALL/PROLOG/EPILOG/ARITH-FUSE/VM-İÇ |
| **Çıktı** | komut başına semantik tip etiketi + tip dağılım tablosu |
| **Kanıt** | 941/941 komut; 4/4 varyant C++↔Python birebir: VARSAYILAN 51 · c100 8 · ultra 859 · ultra_c100 23 (dağılımlar dahil) |

**Üç hata düzeltmesi (V328 — yeniden üretilebilirlik için zorunlu):**
(1) dispatch YALNIZ `jmp rbx` (`FF E3`) — `jmp rbp` fazladan sayılmamalı;
(2) RSP-delta=0'da GPR-dalına düşülmeli (PROLOG sanılmamalı);
(3) ECX/EDX 32-bit okunmalı.

### Y73 — VIP decoder serimi (mutasyon ailesinin omurgası) [V377]

| | |
|---|---|
| **Girdi** | iz-günlüğünde EBX yazan talimatlar + yazmaç deltası sınıfları |
| **Algoritma** | C-sınıfı (büyük XOR-delta) yazarlar `xor ebx,edx; add edi,edx; jmp` deseniyle çözülür: decode edilen dword hem anahtara XOR'lanır hem VIP'ı (EDI) ilerletir — delta X = decode edilmiş dword'ün kendisi |
| **Çıktı** | VIP bağlantı yapısı (bağlı-liste — doğrusal akış YOK) + A-sınıf küçük deltalar (4-60, 4'ün katı = VIP ileri-atlamaları) |
| **Kanıt** | MOB: 49 runtime evrim + **1.346 benzersiz mutasyon kopyası** aynı semantiği taşıyor (eax/edx × esi/edi yazmaç varyasyonlu) |

**Ders (araç-laştırma anahtarı):** yazar EIP'lerini sayıp disassemble etmek
mutasyon ailesini tek hamlede çözer; decoder'ın
"ilerleme-ölçüsü=decode-edilen-değer" doğası VIP'in bağlı-liste yapısı
demektir. **SING ölçümü:** 1.283 mutasyon-site (V391).

## 3. Aşama H araç planı (devirt tohum → tam devirt köprüsü)

```
girdi  : tohum_siteleri.json (BL_06/L3 çıktısı) + bölüm baytları
          + (varsa) özgün referans imzaları
adım 1 : site başına her-hiza çözümleme (x86mini — mevcut, V469)
adım 2 : imza seti üret (opkod + çözülmüş hedef) — Y13 adım-1
adım 3 : semantik eşdeğerlik sınıflarıyla eşleştir (Y13 adım-3)
adım 4 : junk sınıfla + sonuç-etkisizlik KANITLA (Y13 adım-5)
adım 5 : VIP decoder serimi çıkar (Y73) → komut akışı bağlı-liste
adım 6 : komut→tip etiketle (Y14) → özgün mantık yeniden-inşa
çıktı  : devirt_raporu.json (özgün talimat dizisi + junk haritası
          + VIP bağlantı yapısı + tip etiketleri + kanıt referansları)
```

**Kabul kriteri:** özgün referans varsa talimat-birebirlik (42/42 ölçüsü);
referans yoksa junk-sonuç-etkisizlik kanıtı + semantik eşdeğerlik kapanışı.

## 4. V471 bağlantısı (IMGUIM profili)

İlk aile-dışı çiftte ölçülen **162 değişen .text bölgesinin 153'ü saf
import-koçanı** (`ff25/ff15` → `push/e8`) — bunlar L4 devirt hedefinin
somut girdisidir: koçan hedefleri (VM içi çözümleyici) Y73 serimiyle
izlenir, API adı çözülür, `call [IAT]` geri yazılır. Kalan 9 bölge
`8b/2d/a1` tek-talimat değişimleri — Y13 semantik eşdeğerlik sınıflarıyla
kapanır (BL_08 ile birlikte, ULTRA bileşeni).

## 4b. V473 AŞAMA H ADIM-1/2 KAPANIŞI (araçta — asama_devirt)

**Ölçüm düzeltmesi (Ö52):** özgün .text'te 1179 `ff25/ff15`; 1097'si
geçerli IAT-slotlu; **408'i VM'ye yönlenmiş** (`e8 rel32` ± `push reg`),
689'u bayt-aynı kalmış (VMP seçici koruma). V471'in "162 bölge / 153 koçan"
sayımı KÜMELEŞMİŞ bölgelerdi — gerçek değişim noktası 421 (408 ff-koçanı +
12 `mov reg,[IAT]` (8b/a1) + 1 EP-thunk Ö39).

**IAT dizini kurtarma (Ö53):** özgün EXE'de `DataDirectory.ImportTable`
RVA=0 — descriptor'lar `.idata` içinde NameRVA→ASCII-dll işaretlerinden
GERİ bulundu (18 DLL · OFT+IAT 336 slot); ff25/ff15 operandları VA'dır
(ImageBase=0x400000 düşülür).

**Geri-yazım kapanışı (Ö54):** 408/408 ff-koçanı özgün baytlarla geri
yazıldı → koçan-bazlı birebir; ikinci tur 13 bölge (12 IAT-erişim +
1 EP-thunk) → **.text 752128/752128 BAYT-ÖZDEŞ**. API dağılımı referanslı
çözüldü: USER32 119 · KERNEL32 115 · CRT ailesi 125 · d3d11 1 (ImGui).

**Koruma sınıfı kesinleşti (Ö55):** .text'in %100'ü geri-yazılabilir
import-koçanı+IAT-erişimi — IMGUIM'de kod sanallaştırması YOK; VM
girişleri (411 benzersiz) mutasyon-şifreli, doğrusal çözümlemeye dirençli
(ULTRA sınıf — BL_08 füzyon deseni).

**Araç yüzeyi:** `python3 -m vmp394 unpack <paketli> --stage devirt
--referans <özgün>` → manifest `asamalar.devirt` (özet + geri-yazım +
kocan_ornekleri + api_dagilimi, kanıt alanlı). Referanssız mod (handler
hash çözümü → API adı VM'den türetme) Aşama H sonraki halkasıdır:
VM girişlerinde gömülü API adı YOK (V473-2b taraması) — çözücü
hash/index tabanlı; tohum siteleri (IMGUIM 1.596) + Y73 VIP serimi
buradan devreye girer.

## 4c. V474 AŞAMA H ADIM-3 İLK DİLİM (referanssız — araçta, asama_devirt)

**Ö56 — decoy-yama yapısı:** stub'taki ilk `e8`'den SONRAki kod decoy —
sev-1 bloğu `9c 81 44 24 04 <imm32>` (pushfd; add dword [esp+4],imm32)
ile DÖNÜŞ ADRESİNİ yamar, gerçek akış derine gömülür (canlı çözümleme:
CreateWindowExW stub 0x42dc7c → 0x46fd82, ret 0x42dc82→0x3C7545).
Doğrusal serim yanlış negatif üretir; yürüyüşçü dal-hedeflerini izlemeli.

**Ö57 — import yeniden-kurulum verisi (referanssız):** paketli-ham
bölümlerde `\x00\x00İsim\x00` hint/name kayıtları + DLL adları:
IMGUIM 18 DLL (özgün import seti TAMAMI) + 19-23 isim (D3D11Create-
DeviceAndSwapChain, D3DCompile, ShellExecuteA, qsort...) — bunlar
`.x'` kalıcı-IAT'nin 19 girdisinin işaret ettiği DİNAMİK çözüm kümesi
(LoadLibrary+GetProcAddress yolu). STATİK küme (~147 API) isimsiz →
hash-çözücü kesinleşti; decode .idata 0/168 ad — orijinal yapı YOK,
16-bayt şifreli kümeler (çalışma-alanı).

**Ö58 — referanssız envanter:** decode .text'te e8-rel32 → VM-bölümü
taraması: IMGUIM 437 aday (referanslı 411'in TAMAMI + 26 aday-operand —
testle kapsam kanıtlandı) · SING2 **1.166** (697 koçan-tarzı push+e8).

**Ö59 — kimlik aritmetik zincirde:** gömülü/derin imm32'ler kopya-başına
benzersiz (IMGUIM 191/193 · SING2 560/581; ilk-15-talimat penceresi
ÇOKLU kopyalarda kesişim YOK). Basit hash aileleri EŞLEŞMEDİ (crc32 ·
rol/ror±add/xor s=1..31, başlangıç {0,-1} · çarpma P ∈ {31,33,37,131,
16777619,0x9E3779B1,...} · girdi biçimleri ad/ad.lower/dll!ad/utf16/
NUL-sonlu). Sonuç: kimlik değerleri talimat-aritmetiğiyle (XOR/ADD/ROL
zincirleri) üretiliyor → çözüm EMÜLATÖR (Y73 handler çözümü, §3 adım-5).

**Ö60 — anatomi düzeltmesi (dürüst rapor):** VM bölümü rsz=0 → baytlar
yalnız DECODE akıştan okunur; V473-2b/2c ham-yanlış-ofset okumuştu
("ilk-bayt düzgün-rastgele" bulgusu geçersiz). Doğru ölçüm: IMGUIM
prolog push/e8-ağırlıklı, ilk-bayt 0x50-0x5f bandında yığılmalı ·
SING2 %99,6 NOP (0x90) öncüllü — **aile parmak izi**; VIP=RETADDR
deseni (`mov reg,[esp+4]` — Y34-Y35 kanunu) SING2'de görünür.

**Araç yüzeyi (v0.4.2):** `--stage devirt` (referanssız) → envanter +
anatomi + isim kayıtları; vm-bölümü seçimi max-VA kuralıyla (SING2
.data tuzağı düzeltildi). Sonraki halka: x86 alt-küme emülatörü
(vmp394 yeni modül) ile stub akışının gerçek-yol izlenmesi, VIP
başlangıç değeri ve kimlik sabitinin çözülmesi → hash-tablosuz
referanssız API çözümü.

## 5. Bilgi tabanı bağları

- `knowledge/tohum.yaml` — site envanteri + kalibrasyon (girdi üretimi)
- `knowledge/imzalar_v2.yaml` — profil sınıflaması (mutasyon yoğunluğu
  profil ekseninde: MOB/SING yüksek, IMGUIM import-koruma düşük)
- `doc/BL_06` — dispatch-site anatomisi (boru deseni; Y158 kuralları)
- Kaynak katalog: `download/Yontemler.md` Y13-Y15, Y73;
  `download/KAPASITE_ENVANTERI.md` satır-7

### 4d. H4 adım-1 — x86 emülatör + belirsizlik-izli çoklu-yol gerçek-iz izleme (V475, Ö61-Ö64)

**Girdi:** paketli PE + decode akışları (lzma aşaması) + referanssız VM
giriş envanteri (§4c). **Çıktı:** her koçan için (durum, vip_aday,
vip_slot, deterministiklik, kimlik-leke) + aşama özeti.

**Algoritma (vmp394/emulatu.py):**
1. **Bellek görüntüsü** (`bellek_gorseli`): decode akışları + ham bölümler
   VA uzayına; **yumuşak mod** — haritalanmamış erişim sıfır sayfa açar
   (V473-2b dersi: VM bölümü yalnız decode'dan okunur; ayrıca mutasyon-junk
   çağıran-yazmaç adresleriyle gerçek koşuda geçerli belleğe değer).
2. **Yürütme** (`Emulator.adim`): x86-32 alt küme — ALU (adc/sbb dahil)
   tam bayrak semantiği; inc/dec CF korur; shift sayısı &31; 66-önek
   16-bit üst-yarı korunumu; SIB ölçek+taban+düz-iptali (canlı: ebx+
   0x8e756a5e = +0x10 mod 2³²); pushfd/popfd; xadd/bt{,s,r,c}/movzx/
   movsx/bswap/cmovcc/setcc; aam/aad/xlat/loop/jecxz.
3. **Leke (taint)**: dönüş adresi tohumu (pop) + **sabit tohumu** (mov
   reg,imm32 — Ö59: kopya-başına benzersiz) + **bellek-yuvası lekeleri**
   (Ö62: stub retaddr'ı argüman yuvasına depolar — yazmaç↔yuva taşınır).
4. **Belirsizlik izi**: çağıran yazmaçları + argüman + sıfır-değer
   bellek yükleri (çalışma-zamanı tablo yuvası statikte sıfır — Ö57)
   *belirsiz*; ALU/ycm bayraklara akar; **belirsiz koşullu dalda ÇATAL**
   (`DalBelirsiz` — iki devam da geçerli; geri sarmalı DFS: yazmaç
   anlık-görüntüsü + bellek yazma günlüğü geri-sarma).
5. **Zincir takibi**: kod-içi dolaylı call/jmp terminal DEĞİL halka —
   yürütme sürer; yalnız dışsal hedef (çalışma-zamanı yuvası) duruştur.
6. **Terminal seçimi**: deterministik dolaylı (belirsizlik=0 — saf
   sabit-aritmetiği çıktısı) > dolaylı > lekeli > ilk.

**Kanıtlar:** IMGUIM 40-80 stub 0,5-2 sn; 14/80 deterministik dolaylı
duruş; ayrışma 14/14 tekil; `fseek→0x70fad40e ≠ fseek→0x42026600` (aynı
API, farklı koçan → kimlik koçan-başına; ad bağlama H4-2).

**Dersler (dürüst):** (a) terminal-DEĞER küme saflığı yanıltıcıdır —
tekil kümeler "%100" üretir (257→257); (b) çoklu-rastgele-restart
uzlaşımı tek-başına yetersiz — belirsizlik İZİ + çatal gerekir; (c)
retaddr pop+xchg dance tiyatrodur — kimlik sabitlerde.

**Kalan (H4-2):** decode .idata 16-bayt şifreli kümelerinin çözümü →
kimlik↔API-ad tablosu → ≥%90 ad-bağlama (Ö64 kabulü).
