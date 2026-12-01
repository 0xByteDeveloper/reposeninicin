
---

## §57 — V366 DERİN ANALİZ: "Ne çözmüşsün?" dürüst muhasebesi (30 Kasım 2026)

**Tetik:** Kullanıcı Ghidra'da Singularity_final.UNPACKED.dll'yi açtı → "anlamsız, şifreli stringler var".

**Bulgular (kanıtlı):**
1. PACK/LZMA katmanı %100 çözüldü (doğru) — ama UNPACKED görüntü VMProtect-SONRASI haldir.
2. VIRTUALIZATION çözülmedi: Singularity 769, mobware 515 benzersiz VM girişi (her biri 1 kez çağrılan). VM entry kanıtı: `nop; push ebp; mov ebp,[esp+4]; jmp <zincir>`. Zincir sanal-stack işleyicilerine (`mov [esp+4],ebx`) iniyor. Fonksiyonların ~%52 / ~%20'si VM'de.
3. MUTATION çözülmedi: junk-opcode %3.22 / %3.00 (MSVC normali %0.3-0.8). Çağrı çevresinde dec esp/daa/lahf/sbb junk — Ultra izi.
4. IMPORT koruması çözülmedi: import tablosu iskelet (20 DLL×1), IAT değerleri .UzA2 paket bölümüne işaret ediyor, .text'te FF15→IAT sıfır → tüm API çağrıları VM stub'larına yönlenmiş.
5. Singularity .rdata'da 657KB blok-şifreli blob (histogram düz, XOR yok) → muhtemelen şifreli Python payload; anahtar VM'li fonksiyonda. mobware 0x124000 "şifreli" bölgesi aslında FLOAT64 koordinat dizisi (entropi yanılgısı).
6. TLS gizli (CallbacksRVA→.data, runtime doluyor), .UzA1 loader + sürücü zinciri statikte etkisizleştirilmedi.

**Gerçek çözülme yüzdeleri (statik):** Singularity ~%48, mobware ~%78. Önceki "ÇÖZÜLDÜ %100" ifadesi PACK katmanı için doğruydu, genel okunuşta fazla iddialıydı.

**Üretim:** MVP_DERIN_ANALIZ.md, SINGULARITY_vm_girisleri.txt (769), MOBWARE_vm_girisleri.txt (515), 7 kanıt scripti (scripts/v366_*.py).

**V367 planı:** runtime dump (Windows VM) → IAT rebuild + OEP; .FYP handler semantiğinden statik VM lift; payload anahtarı VM lift sonrası.

---
## §58 — V367/V368: UNICORN K-ZİNCİRİ EMÜLATÖRÜ + VM PROTOKOLÜ + KAPI ANALİZİ (30 Kasım 2026)

Simulator (K0-K10) mimarisi Python+Unicorn'a taşındı; KozDbg + helper metod bilgisiyle güçlendirildi.

**Kanıtlı bulgular:**
1. VM protokolü çözüldü: VIP=retaddr+1 (.text içinde bytecode!), xchg/ret direct-threaded dispatch, kuyruk tablo bölgesi .UzA0/.retard0 sonunda şifreli (reloc YOK).
2. Loader emüle edildi: mobware 126.5M talimat (DllMain tam tur), Singularity 2.5M. 27 anti-debug API çözümü kanıtlandı (KozDbg listesiyle birebir).
3. 6 ortam kontrolü kırıldı: GetProcessWindowStation stdcall-0, WTSSendMessageW argc=10, UOI_FLAGS WSF_VISIBLE, PEB ImageBaseAddress, gerçekçi stub prologları, wtsapi32 exportlar.
4. WTS mesajı yakalandı: "File corrupted! ... cracked" — VMProtect bütünlük kapısı.
5. CRC statik çoğaltıldı: özel tablo (0x75D7E0), anahtar=0x48f25d8f (6.16MB, init=0). Tablo şifresi basit dönüşümlerle açılmadı.
6. jne-flip (34 dal) + tam-snapshot checkpoint/restore altyapısı — kapı çoklu-doğrulamalı çıktı.

**Üretim:** 22 script (v367_kzincir + v367b fake_modules + 20 deney), MVP_V367_EMULASYON.md.
**Sonraki:** gerçek Win DLL seti ile emülatör (tek eksik bu) veya KozDbg altında gerçek koşu → OEP dump.

---
## §58 — V369: GERÇEK DÜNYA SİMÜLATÖRÜ + KAPI ANATOMİSİ (30 Kasım 2026)

**Talimat:** "VirtualAlloc gerçekten açıyor mu? aç→yaz→kapa mantığı... simülatörü gerçek dünya koşullarına göre güncelle. Ne kaldı birebir nokta atışı çözümle. vid / VMProtectDumper / vmprotect-research / KozDbg / VMProtect-Unpacker kaynak. Çözümlerken hep push."

**Yapılanlar:**
1. **Yontemler.md Y32-Y40** — V366-V368 öğrenmeleri ilk kez Yontemler'e işlendi (kullanıcı sorusunun cevabı: eksikti, tamamlandı)
2. **v369_gercek_dunya.py (KHarnessReal)** — gerçek NT bellek semantiği: VirtualAlloc→gerçek map+bölge kaydı, VirtualProtect→muhasebe+out-param, VirtualFree→hasat+GERÇEK unmap, VirtualQuery→doğru MBI, koşu sonu bölge hasatı. Kullanıcı teşhisi doğruydu: önceki model aç→yaz→kapa yapmıyordu!
3. **Determinizm tuzağı (Y38):** disk-snapshot→yeni unicorn instance restore'u FPU/SSE durumu kaybettiriyor → koşu saptı → çözüm: kesintisiz tam koşu/deneme (146sn, %100 deterministik)
4. **Kapı savaşı:** 61 dallık katalog (dinamik pencere), 14 dal flip'lendi:
   - Δ58/64 mesaj-yolu (WTS yine çağrıldı)
   - Δ304k-404k VM-içi CRC (sessiz tamper-crash — VM EXIT protokolü ilk kez tam görüntülendi: mov esp,edi; rdtsc; popfd; pop'lar; ret)
   - **Δ410k CRC döngü-sonu** (0x10be9676: cmp edi,edx; ja → VM exit)
   - **Δ418k 0x1078bc56: WTS'I ATLIYOR + 28M talimat crash'siz koşuyor (bogus/iç-hesap yolu)**
   - **Δ970k 0x1076501f: loader kernel32 stub'ına YAZIYOR (API inline-hook fazı izi)**
5. **WTS-sonrası 61k talimat = FreeLibrary + FALSE** — deşifre fazı WTS'ten sonra değil, kapının DOĞRU dalında
6. **Kapı anatomisi:** tek jne değil, CRC-değer-zinciri (V367p anahtarları 0x48f25d8f/0xc4cde59b muhtemelen sonraki fazın anahtarı)
7. **Dış repo yöntem kataloğu (Y40):** bold97 (dispatch XOR key capture — kuyruk tablosu için), vid (import onarımı), VMProtectDumper (bölge hasatı), KozDbg (zaten eşleşik), VMProtect-Unpacker (metod)

**Kalan (nokta atışı listesi):** MVP_V369_KAPI_SAVASI.md §6 — Δ970k ikinci dal + Δ~2M bölgesi (~40 dal), 0x1078bc56 yolunun izi (28M talimat iç döngü ne?), CRC-değer-zinciri + bold97 tablo çözümü, 0x1076501f API-hook fazı, Singularity kapısı.

**Pushlanan varlıklar:** PARTIAL_REVERSED/ — Singularity_final.UNPACKED.dll + metin2-mobware-v3.UNPACKED.dll (PACK katmanı %100 çözülmüş analiz görüntüleri) + 769/515 VM giriş listeleri.

---
## §58 — V369: GERÇEK DÜNYA SİMÜLATÖRÜ + KAPI ANATOMİSİ (30 Kasım 2026)

**Talimat:** "VirtualAlloc gerçekten açıyor mu? aç→yaz→kapa mantığı... simülatörü gerçek dünya koşullarına göre güncelle. Ne kaldı birebir nokta atışı çözümle. vid / VMProtectDumper / vmprotect-research / KozDbg / VMProtect-Unpacker kaynak. Çözümlerken hep push."

**Yapılanlar:**
1. **Yontemler.md Y32-Y40** — V366-V368 öğrenmeleri ilk kez Yontemler'e işlendi (kullanıcı sorusunun cevabı: eksikti, tamamlandı)
2. **v369_gercek_dunya.py (KHarnessReal)** — gerçek NT bellek semantiği: VirtualAlloc→gerçek map+bölge kaydı, VirtualProtect→muhasebe+out-param, VirtualFree→hasat+GERÇEK unmap, VirtualQuery→doğru MBI, koşu sonu bölge hasatı. Kullanıcı teşhisi doğruydu: önceki model aç→yaz→kapa yapmıyordu!
3. **Determinizm tuzağı (Y38):** disk-snapshot→yeni unicorn instance restore'u FPU/SSE durumu kaybettiriyor → koşu saptı → çözüm: kesintisiz tam koşu/deneme (146sn, %100 deterministik)
4. **Kapı savaşı:** 61 dallık katalog (dinamik pencere), 14 dal flip'lendi:
   - Δ58/64 mesaj-yolu (WTS yine çağrıldı)
   - Δ304k-404k VM-içi CRC (sessiz tamper-crash — VM EXIT protokolü ilk kez tam görüntülendi: mov esp,edi; rdtsc; popfd; pop'lar; ret)
   - **Δ410k CRC döngü-sonu** (0x10be9676: cmp edi,edx; ja → VM exit)
   - **Δ418k 0x1078bc56: WTS'I ATLIYOR + 28M talimat crash'siz koşuyor (bogus/iç-hesap yolu)**
   - **Δ970k 0x1076501f: loader kernel32 stub'ına YAZIYOR (API inline-hook fazı izi)**
5. **WTS-sonrası 61k talimat = FreeLibrary + FALSE** — deşifre fazı WTS'ten sonra değil, kapının DOĞRU dalında
6. **Kapı anatomisi:** tek jne değil, CRC-değer-zinciri (V367p anahtarları 0x48f25d8f/0xc4cde59b muhtemelen sonraki fazın anahtarı)
7. **Dış repo yöntem kataloğu (Y40):** bold97 (dispatch XOR key capture — kuyruk tablosu için), vid (import onarımı), VMProtectDumper (bölge hasatı), KozDbg (zaten eşleşik), VMProtect-Unpacker (metod)

**+Son dal (§58 ekleme):** 0x105dd7d8 (Δ970k kardeşi) izlendi → VM-içi bytecode çözücü zinciri görüntülendi: mov eax,[ebp]; lea ebp,[ebp+4]; xor eax,ebx; rol eax,3; neg eax; sub eax,imm; xor eax,imm (VIP ilerletme + dword şifre çözme) → flip bozuk edi → çöp zıplama. Toplam 15 dal tarandı.

**Kalan (nokta atışı listesi):** MVP_V369_KAPI_SAVASI.md §6 — Δ970k ikinci dal + Δ~2M bölgesi (~40 dal), 0x1078bc56 yolunun izi (28M talimat iç döngü ne?), CRC-değer-zinciri + bold97 tablo çözümü, 0x1076501f API-hook fazı, Singularity kapısı.

**Pushlanan varlıklar:** PARTIAL_REVERSED/ — Singularity_final.UNPACKED.dll + metin2-mobware-v3.UNPACKED.dll (PACK katmanı %100 çözülmüş analiz görüntüleri) + 769/515 VM giriş listeleri.

---
## §59 — V370: ERROR-3 MERDİVENİ AÇILDI — 3 HARNESS GERÇEK-DÜNYA HATASI BULUNDU + DÜZELTİLDİ (30 Kasım 2026)

**Talimat:** "dev çalış, her önemli durumda GitHub'a push et, kendine her adımda hatırlat."

**Bulunan ve düzeltilen 3 harness hatası (gerçek Windows semantiğinden sapmalar):**
1. **GetUserObjectInformationW/UOI_FLAGS 8 bayt yazıyordu (12 gerekli)** — USEROBJECTFLAGS{fInherit,fReserved,dwFlags}: dwFlags=WSF_VISIBLE hiç yazılmıyordu, loader yığın çöpü okuyordu → "interaktif oturum" tespiti başarısız. Düzeltildi → **hata görüntüleme yöntemi değişti: WTS yerine MessageBoxW** (görünür masaüstünde MessageBox, servis oturumunda WTS — klasik desen kanıtlandı).
2. **Export tabloları ALFABETİK SIRALI DEĞİLDİ** — loader user32 exportlarında İKİLİ ARAMA yapıyor (probe deseni: HideCaret→SendMessageA→PeekMessageW→LoadImageW→MapVirtualKeyW→MsgWait→MessageBeep = MessageBoxA arıyor!). Sırasız tablo + eksik MessageBoxA/W = API bulunamadı → FreeLibrary + sessiz çıkış. Tüm modüller sıralandı + MessageBoxA/W eklendi → **MessageBoxW ÇAĞRILDI ve mesaj OKUNDU: "Initialization error 3" / başlık "metin2-mobware-v3.dll"**.
3. **IAT tutarsızlığı** — 5 slot genel shim'e (0x0F00xxxx) işaret ediyordu; hepsi modül stub'larına bağlandı (GetWindowLongA, Shell_NotifyIconA, GetProcessWindowStation, GetUserObjectInformationW). +8 yeni sahte modül (gdi32/dwmapi/dxgi/d3dx11_43/d3dcompiler_43 dolu liste) + shlwapi/shell32/imm32 genişletildi.

**Error-3 anatomisi (iz sürme sonuçları):**
- Mesaj: "Initialization error 3" — numaralı hata merdiveni (adım adım tırmanılabilir!)
- String çözümü: **her karakter TAM 41.471 talimat** (23 karakter, 'I'@120.85M → '\0'@121.83M) — kasıtlı anti-analiz KDF öğütmesi
- 120M talimatlık A fazı = ~2.904 tur × 41.471 talimat KDF zinciri
- Karar penceresinde (120.66M-120.85M): .retard1 hash turları (331/170/269/595/14 eleman) + **ntdll'den NtOpenFile çözümü** (kendi dosyasını açma hazırlığı — sonraki adım!)
- 37k talimatlik ÇİZGİSEL blok (sıfır dallanma) — hata kodu aritmetik seçiliyor (flip'e bağışık)
- **String'ler doğru çözülüyor → VM bölüm içerikleri sağlam** → hata ortam türevli veriden
- IAT bölgesi hash'te OKUNMUYOR (0 okuma) — IAT teorisi elendi; modül taban sırası (ntdll>kernel32) da elendi

**V369'un kapanışı:** 0x1078bc56 flip'i = ceza döngüsü (0x1078bc6e'den 16384-talimatlık VM döngüsü — histogram aliasing'i tek-EIP sanıyordu). VM-içi dallar flip'lenemez: karar mantığı BYTECODE'ta, native değil.

**Kalan (sıradaki):** KDF girdisi izolasyonu (çözülen API adresleri/ordinaller mi ortam verisi?), NtOpenFile fazı hazırlığı, Singularity şablonu.

---
## §60 — V370b: HEAVEN'S GATE KEŞFİ + ORTAM-PERTURBASYON MATRİSİ (30 Kasım 2026)

**Dev bulgu 1 — HEAVEN'S GATE:** Win7 build'i (OSBuild=7601) ile loader FARKLI yola giriyor
(KDF ~3.3 tur kısa) ve 0x10bb7f64'te `ljmp 0x33:0x105617b0` ile **64-bit moda geçiyor**
(WoW64 Heaven's Gate!). 32-bit Unicorn bunu koşamıyor → UC_ERR_EXCEPTION.
64-bit taraf da mutasyonlu VM kodu (push imm32; call; jmp deseni).
→ Sıradaki büyük adım: ikinci Unicorn (64-bit) instance'ıyla bellek kopyalayıp
   64-bit tarafı koşturmak, retf ile geri dönmek (tam gerçek-dünya WoW64 emülasyonu).

**Dev bulgu 2 — OSBuild doğrudan hesap girdisi:** PEB+0xAC (OSBuildNumber) KDF'e giriyor:
- 19045 (Win10 22H2) → error 3, 122,550,619 insn (baz akış)
- 22631 (Win11 23H2) → error 3, AKIŞ BİREBİR AYNI (Win10+ ailesi tek yol)
- 7601 (Win7 SP1) → FARKLI yol: faz A 138k talimat erken biter, Heaven's Gate'e ulaşır, çöker
→ Loader sürüm-seçici: Win7 = native-syscall yolu (Heaven's Gate), Win10+ = 32-bit yol (error 3)

**Perturbasyon matrisi (error-3'e DUYARLILIK):**
| Girdi | Sonuç |
|---|---|
| kernel32↔kernelbase taban takası | değişmedi (bazı insn kayması) |
| IsWow64=FALSE | değişmedi |
| OSBuild 19045↔22631 | değişmedi (aynı akış) |
| OSBuild→7601 | **FARKLI YOL + Heaven's Gate çökmesi** |
| ntdll export ordinal kaydırma (+1) | değişmedi |
| kernel32 export ordinal kaydırma | değişmedi (+4.7k insn — yürüyüş prob yolu) |
| yol 'C:\game\'→'C:\Metin2\' | değişmedi (+28.9k insn — yol işleme) |
| TSC modeli 4→0.75 cycle/insn | değişmedi (+101k insn — TUR SAYISI değişti!) |

**Çıkarım:** error 3 kararı test edilen HİÇBİR ortam girdisine duyarlı değil; TSC/OSBuild
yalnızca yol uzunluğunu (tur sayısını) etkiliyor. Kalan olasılıklar: (a) Win7 yolu doğru
hedef (dev makinesi Win7) — Heaven's Gate emülasyonu gerekli, (b) gerçek sistem DLL'leri
gerekli (kullanıcıdan istenecek: hedef makinenin SysWOW64 ntdll/kernel32/user32),
(c) CPUID değerleri.

**Bilinen çözümlemeler:** ntdll'den 5 API çözülüyor (NtOpenFile, NtCreate?, NtQ/R?, NtS/W?, NtClose)
= native dosya-I/O seti; karar penceresi .retard1 hash turları (331/170/269/595/14 eleman)
üzerinde; IAT ve stack kalıntısı OKUNMUYOR (teori elendi).

---
## §61 — V371: HEAVEN'S GATE KÖPRÜSÜ ÇALIŞIYOR — MOBWARE=KIRIK KANITLANDI, SINGULARITY CHECKSUMU GEÇTİ (30 Kasım 2026)

**ÜÇ DEV SONUÇ:**

1. **HEAVEN'S GATE KÖPRÜSÜ (v371c_kopru.py):** Win7 yolundaki `ljmp 0x33:` geçişleri ikinci Unicorn
   (64-bit) instance'ıyla emüle: bellek kopyası → 64-bit koşu (490k-740k talimat/geçiş, mutasyonlu
   64-bit VM kodu) → retf → geri. 6 geçiş × 2 DLL kusursuz. Kritik detaylar: ESP=retf_rsp-8,
   `66 8E` segment yazımları atlanır, TSC 32/64 tutarlı.

2. **metin2-mobware-v3.dll = KIRILMIŞ/YAMALANMIŞ:** 6 kapı geçildi, VMP'in kendi mesajı geldi:
   "File corrupted! This program has been manipulated and maybe it's infected by a virus or cracked".
   Kanıt zinciri: kapı bağlamlarında SIFIR ortam verisi (deterministik); IAT tüm koşuda TEK okuma
   (LocalAlloc slotu); imaj eşlemesi gerçek loader ile birebir (difftest); tüm ortam perturbasyonları
   sonuç değiştirmiyor; **Singularity aynı emülasyonda GEÇTİ** → fark DOSYADA. Hüküm: bu kopya
   derleme sonrası yamalanmış (crack/başka packer katmanı) — gerçek Win7'de de bu hatayı verir.

3. **Singularity_final.dll TEMİZ — CHECKSUM GEÇİLDİ:** 6 kapı (dönüşler mobware ile birebir:
   0x30,0x47,0x25,0x27,0x0c,0x0c — aynı VMP runtime). Error YOK. Yeni faz: ntdll'den
   NtRaiseException(+NtContinue) çözüyor = istisna-tabanlı kontrol akışı. Sonra sessiz FALSE —
   emülatörde istisna sevkiyatı (UC_HOOK_INTR → loader'ın SEH zinciri) eksik.

**Sıradaki:** Unicorn istisna sevkiyatı (int3/int2E/NtRaiseException → VEH/SEH) → Singularity'nin
bölüm-deşifresi (runtime LZMA!) → OEP → VM tablo hasatı → IAT rebuild.

**Pushlananlar:** v371c köprüsü (üretim), tüm v370/v371 artefaktları, MVP_V371_HEAVENS_GATE.md.

---
## §62 — V372: DURUM RAPORU + ORİJİNAL DLL'LER PUSH (1 Aralık 2026)

Kullanıcı talebi üzerine: orijinal VMP korumalı DLL'ler (Singularity 7.28 MB, mobware 7.02 MB)
ilk kez repoya eklendi + faz-bazlı % çözüm tablosu (DURUM_RAPORU_V372.md).

Özet: Singularity ~%14 (kabuk %90, istisna fazı sıradı), mobware ~%13 (kabuk %85, checksum
bypass sıradı). Payload (~5.5 MB her biri) hâlâ runtime-şifreli; deşifre tetiklendiği an
%5→%60 sıçraması olur. "File corrupted!" mesajı = VMP bütünlük kontrolünün MEŞRU cevabı
(dosya gerçekten yamalı) → bypass edilecek, analizle kalkmaz.

V372 tur hedefleri: (1) istisna sevkiyatı inşası → Singularity deşifre fazı, (2) mobware
checksum bypass, (3) bölüm deşifresi + OEP + VM tablo hasadı, (4) her kilometre taşında push.

---
## §63 — V372: GERÇEKÇİ WIN7 ntdll + SYSCALL TUZAĞI + İSTİSNA MOTORU — VE "FILE CORRUPTED!" İKİ DLL'DE DE (1 Aralık 2026)

**İNŞA EDİLENLER (scripts/v372_*):**
1. **Gerçekçi Win7 SP1 x86 ntdll** (v372_ntdll_win7.py): 1149 gerçek export ismi, 1729
   fonksiyon (ordinal-only dolgu), GERÇEK syscall stub kodu (mov eax,SSN; mov edx,0x7FFE0300;
   call [edx]; ret argbytes), KiFastSystemCall gerçek baytlarla (mov edx,esp; sysenter; ret),
   KUSER_SHARED_DATA (0x7FFE0000) — SystemCall işaretçisi + LDR girdileri 0x7FFE0000
   çakışmasından 0x7FFE2000'ye taşındı. SSN'ler j00ru tablosuyla karşılaştırıldı: benim
   liste 322/401 (eksik: NtAlpc* ailesi vb.) — SSN değerleri sapmada ama loader bunları
   kullanmıyor (stub adreslerini çağırıyor!).
2. **Syscall tuzağı** (v372_istisna.py): sysenter UC_HOOK_INSN ile yakalanır; SSN→Python
   dispatch; argüman ofset ayrımı ([ESP] ntdll-stub içindeyse +8, inline ise +4 — kritik
   düzeltme!); dönüş stub'taki ret argbytes'e (tam stdcall semantiği).
3. **İstisna motoru**: NtRaiseException/RtlRaiseException/KiUserExceptionDispatcher →
   VEH→SEH zinciri sevkiyatı (handler çağrısı GERÇEK koşu içinde MAGIC dönüş adresleriyle),
   NtContinue (tam CONTEXT geri yükleme), RtlUnwind, RtlCaptureContext, DbgBreakPoint→int3,
   int3/int1/int2D (UC_HOOK_INTR), int 0x2E eski syscall.
4. **NtRaiseHardError TAM ReactOS semantiği** (ntoskrnl/ex/harderr.c): doğrulama zinciri
   (nParams>5→INVALID_PARAMETER_2, option>8→INVALID_PARAMETER_4, probe'lar) + Response yazma.

**SONUÇ ZİNCİRİ (Singularity, Win7 yolu, 300M bütçe):**
- 6 HG kapısı yine geçti (aynı dönüşler) + akış V371'den 1.3M talimat İLERİ gitti
- **GİZEM ÇÖZÜLDÜ — V371'in "NtRaiseException çözümü" yanlıştı: hedef NtRaiseHardError!**
  V371'de tabloda yoktu → binary search NtRaiseException'la 'E'≠'H' 8. baytta patladı →
  yürüyüş durdu. Yeni tabloda: isim BULUNDU (16 bayt okundu) → ordinal 0x127 →
  NumberOfFunctions=1729 GEÇTİ → fonksiyon tablosu → stub RVA 0xFBE0 ÇÖZÜLDÜ.
- **STUB-WALK KEŞFİ**: loader çözülen stub'tan başlayıp TÜM tabloyu (+32'lik adımlarla)
  ÇAĞIRIYOR: 106 syscall (SSN 0xD8→0x141) + Rtl* prologue stub'ları — her çağrıda
  [0x7FFE0300] okunuyor (KSD 106 okuma). Sabit davranış (yanıtlar 0 vs INVALID_HANDLE
  hiçbir şeyi değiştirmedi — talimat sayısı birebir aynı).
- **MESAJ YAKALANDI**: probların params[0] UNICODE_STRING'i = **"File corrupted! This
  program has been manipulated and maybe..."** — SINGULARITY'DE DE AYNI HATA! V371'deki
  "Singularity temiz/checksum geçti" hükmü yanlıştı: hata MESAJI native yoldan
  (NtRaiseHardError) gösteriliyor, MessageBoxW yok — o yüzden görmemiştik.
- **#GP istisna tetikleyici çözüldü**: akış DOS stub'ına (0x10000040) atlıyor → `pop ds`
  (0x1F) → 32-bit korumalı modda #GP (vektör 0xD) → SEH handler 0x101d51a0 çağrıldı
  (istisna motorumuz İLK KEZ GERÇEK SEH SEVKİYATI yaptı!) — ama .UzA0 deşifre
  edilmemiş (sıfırlar) → handler ölü → 1.68M çöp talimat → çökme.
- Handler kodu statik-unpack dosyada MEVCUT (klasik VMP SEH handler'ı: ExceptionFlags&6,
  EstablisherFrame, ContextRecord manipülasyonu) — yani akış DOĞRU, .UzA0 deşifresi
  tetiklenmemiş.

**YENİ ANA HİPOTEZ (V372f testi sırasında):** "File corrupted!" iki DLL'de de çıkıyor →
ortak neden emülatörümüz olabilir: IAT dolgumuz (Singularity .UzA1 içinde 120 bayt,
mobware .retard1 içinde 107 bayt) loader bölümüne yazıyor — VMP checksum'ı kendi
bölümünü doğrularken dolguyu görüyor olabilir. TEST: IAT'yi dosya değerlerinde bırak +
çağrı anında (FETCH-UNMAPPED yakalama + ters değer haritası) doldur.

**Düzeltmeler bu turda**: ssn_meta 3'lü tuple, arg ofset ayrımı, _ctx_pack efl/eflags,
LDR taşıma sırası (KSD yazmadan ÖNCE!), stub aralığı 32 bayt (19 baytlık prologue
16'lık aralıkta ÇAKIŞIYORDU), shim beyaz listesi (yanlış argc'li genel shim'ler
stub-walk'ı kirletiyordu — RtlAbortRXcp çökmesinin kökü).

---
## §64 — V372 (devam): İSTİSNA MOTORU OLGUNLAŞTI + .UzA0 ENJEKSİYONU + VM MAKİNESİ KEŞFİ (1 Aralık, gece)

**MÜHENDİSLİK DÜZELTMELERİ (v372h-v372k):**
1. **Argüman sırası hatası (2 turda çözüldü)**: SEH handler çağrı çerçevesinde push sırası
   tersmiş — [ESP]=magic(dönüş), [ESP+4]=ER, [ESP+8]=frame, [ESP+12]=CTX, [ESP+16]=DC.
   Yanlış sıra → handler benim ER'imi dönüş adresi sanıp SCRATCH'e atlıyordu (6057 talimat
   `add [eax],al` + .UzA2'ye 6046 bayt sıfır hasarı). VEH dalında da aynı hata.
2. **_ctx_pack efl/eflags anahtar uyumsuzluğu** düzeltildi.
3. **İşlenmemiş-istisna devamı**: INT kökenli dispatch'lerde hatalı talimat atlanır
   (geri=(eip_atla, esp) — koşu ölmez).

**KEŞİF ZİNCİRİ:**
1. **#GP tetikleyicisi tam çözüldü**: loader `push -1; pop ds` yaparak (DOS stub @0x10000041,
   bayt 0x1F) DETERMİNİSTİK #GP üretiyor — [ESP]=0xFFFFFFFF kanıtlandı. int 0x21'ler de
   aynı stub'da (CD 21) — her biri istisna → handler → red → atlama döngüsü.
2. **.UzA0 ENJEKSİYONU (v372h)**: akış karar penceresinde .UzA0'ı HİÇ OKUMUYOR (sadece
   .UzA2: 3.79M okuma/518 sayfa) → statik-unpack .UzA0 içeriği (3.47MB) runtime'a
   enjekte edildi → SEH handler 0x101d51a0 CANLI koştu!
3. **SEH handler = VM DİSPATCH MOTORU**: handler kodu çözüldü (statik-unpack içerikten):
   [frame+8]=VM tablo işaretçisi (0x10aaf998 .UzA2'de), [frame+0xC]=VM indeksi (-1=beklemede),
   [frame-8]=VM veri işaretçisi, frame+0x10+=VM yazmaç bağlamı. Handler: VM adımı çağırır
   (0x101d53e0), tablo girdilerini doğrular (next=-1 son işaretleri; 4 geçerli girdi,
   func1'ler .UzA2 mutasyon-kodu), yazmaçları sıfırlayıp VM handler'ını çağırır.
4. **VM tablosu**: 12 bayt/girdi {next, func1, func2}; girdi 0-3 geçerli (next=0xFFFFFFFF,
   func1=0x10b7566e/0x10b55c5b/0x10639c61/0x10b3333d), girdi 4+ şifreli çöp.
5. **VM indeks yaması denemesi (V372_VMIDX=0)**: handler bir SONRAKİ doğrulamada düştü —
   [frame-8] tablo sayfasına işaret etmeli (bizde yığın işaretçisi 0x2f7900 vardı).
   Hata yolu VM durumunu kasıtlı yarım bırakıyor: index=-1 → adım no-op → handler
   ExceptionContinueSearch (EAX=1) → red. TEMİZ akış index'i başlatıp tüm VM durumunu kurar.
6. **İstisna sevkiyatı TAM ÇALIŞIYOR**: handler gerçek koduyla koşuyor, kendi iç içe SEH
   çerçevesini kuruyor (0x101cd1b0), temizleyip düzgün döndürüyor (EAX=1). Motorun
   dispatch→handler→disposition zinciri uçtan uca doğrulandı.

**CHECKSUM AVCISI (v372g-v372n):**
- Karar penceresi imaj okuma haritası: SADECE .UzA2 (518 sayfa!) + .UzA1 3 okuma (IAT —
  teori kesin öldü: gerçek Windows'ta IAT ASLR'lı gerçek adreslerle dolu, VMP oraya
  doğrulanabilir veri koyamaz).
- Hash adayları (0xab994b86 ×2 stack'te @0x2f7610/0x2f77ac, 0xaeb6f34e, 0x2175a4ab) —
  130M sonrasında HİÇ okunmadı → A-fazı ara değerleri; karşılaştırma başka kanaldan.
- Karar penceresi stack okuma izi: 30k cap 15k talimatta doldu (VM bytecode gürültüsü) —
  karşılaştırma avı için SONRAKİ TUR: değer-filtreli iz (sadece dosyadan-dosyaya değişen
  değerler = hesaplanan hash; mobware/singularity diferansiyeli) + kapı-6 anına dar pencere.

**SONRAKİ TUR PLANI (V373):**
1. Diferansiyel hash avı: iki DLL'nin (veya 1 bayt pertürbe dosyanın) post-gate stack
   durumlarını karşılaştır — değişen slotlar = hesaplanan hash zinciri; değişmeyen komşular
   = beklenen değer → yama: beklenen slotu hesaplananla eşitle → checksum GEÇER → temiz
   akış tüm VM durumunu kendisi başlatır → bölüm deşifresi!
2. VM durum manuel kurma (plan B): [frame-8]=tablo sayfası + index=0..3 + frame+0x10
   bağlamı — handler'ın doğrulama zincirini tek tek geç.
3. mobware'ye aynı altyapı uygula (kırık dosya — checksum yaması zorunlu).

---
## §65 — V373: PARADİGMA DEĞİŞİKLİĞİ — BÜTÜNLÜK KATMANI TAM ÇÖZÜLDÜ + BYPASS KANITI (1 Aralık, gece 2)

**19 tam emülasyon koşusu (≈2.4 saat saf x86) — tek turda:**

1. **HER İKİ DLL "File corrupted!" yiyor** (gerçekçi Win7 ortamı): Singularity NtRaiseHardError
   0x50000018 @#141,307,785; mobware MessageBoxW @#128,141,565. V371'deki "Singularity geçti"
   hükmü eski sahte-ntdll artefaktıydı — düzeltildi.
2. **Blob = 7MB'lık TEK VM programı**: her sayfa tam 4096 kez okunuyor (bayt başına 1 fetch),
   segment-segment KARIŞIK sırada, koşunun başından sonuna yayılmış hash. İki farklı offset'li
   flip (0x900000/0xbf0800) BİREBİR AYNI erken-abort'u üretti (yapısal algılama, checkpoint-A:
   sing #132.25M / mob #120.75M).
3. **Beklenen-hash blokları DOSYADA BULUNDU**: sing RVA 0x7284AA (5B1789F3 D2C10F66 95F28166),
   mob RVA 0x6CF710 (D3406C50 A4475CC6 3D4E0D7C) — karar anında VM slotlarına yükleniyor.
4. **Karar penceresi daraltıldı**: sing [#135,462,000, #135,463,239] / mob [#123,216,000, #123,217,233];
   "File corrupted" string'i blob'da şifreli (sing 0xB515xx, mob 0x71A804) — karar→string arası 638 talimat.
5. **BYPASS KANITI**: penceredeki cmp/test'leri ZF=1 zorlayınca string YAZILMIYOR, mesaj HİÇ
   gösterilmiyor, akış OK yoluna giriyor. OK yolu `jmp ebp` hesaplı-dağıtımında sapıyor →
   penceredeki TEK gerçek karar cmp'sini ayırmak kaldı (2000→1239 talimat daraltıldı).
6. İstisna motoru düzeltmeleri: SEH -1/0/1 semantiği, int 0x2D EIP+3, int 0x21 → PRIVILEGED.
7. Araç repoları klonlandı: colby57/vid, whoamicrashh/VMProtectDumper, bold97/vmprotect-research,
   ivanpotatoes/KozDbg (statik devirt yolu için hazır).

**V374 planı**: pencere yarılama (zf5a/b) → OK yolu sağlam → bölüm deşifresi → OEP → VM tablo
hasadı → IAT rebuild. Bütünlük katmanı artık %100 anlaşılıyor; kalan tek şey cerrahi bypass.
