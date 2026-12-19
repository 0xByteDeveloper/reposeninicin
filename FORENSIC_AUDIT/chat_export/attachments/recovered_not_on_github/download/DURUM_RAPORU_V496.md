# DURUM RAPORU V496 — TEZGAH SIFIRDAN KURULDU · LOADER.EXE TASARIM TABANINDA (0x400000) · VM-MASKE ZİNCİRİ · SON TEK VEKTÖR: VirtualQuery-BASED TESPİT

**Tarih:** 14 Aralık 2026 (maraton tur) · **Girdi:** kullanıcının `Mobware.rar`'ı (loader + DLL + maps/points eşleşmiş 2025-07 çifti)
**Hedef:** "form u görüntülemek amaç" — MobWare menüsünün GERÇEK çizimi, yeniden çizim/canlandırma DEĞİL.

---

## 1. YÖNETİM ÖZETİ (dürüst)

Bu turda **sandbox tezgahı tamamen sıfırdan yeniden kuruldu** (önceki turların qemu/wine
kurulumu sandbox geri dönümünde silinmişti) ve **loader.exe ilk kez kendi tasarım tabanında
(0x400000) çalıştırıldı** — ancak menü pikselleri HENÜZ gelmedi. Kalan engel sayısı: **1**.

### Bu turun kalıcı kazanımları (hepsi kanıtlı)

1. **MOBWARE.RAR ENVANTERİ ÇÖZÜLDÜ** — mimari tamamlandı:
   - `metin2-mobware-v3-loader.exe` (5.15 MB, CUI, ImageBase 0x400000, **reloc YOK**,
     2 adet `.dumbass` VMP bölümü) — **konsol + kendi DX11/ImGui pencereli MENÜ HOST'u**;
     importları: D3D11CreateDeviceAndSwapChain, D3DCompile, D3DX11CreateShaderResourceViewFromFileA,
     MSVCP140, IMM32, dwmapi, WTSAPI32, std::cout.
   - `metin2-mobware-v3.dll` (3.57 MB, 2025-07 derleme, GitHub 2024-10 sürümünden FARKLI yeni
     mimari) — **DX11 importu YOK**; importları: GetAsyncKeyState (F12 toggle), Shell_NotifyIconA
     (tray), WS2_32 — DLL = saf VMP payload; **menü çizimi %100 loader'da**.
   - Loader+DLL aynı gün (1751530984/1751530906) derlenmiş EŞLEŞMİŞ ÇİFT → el-sıkışma
     0x042BB869 = loader_base(0x400000) + 0x2bb869 (ilk .dumbass bölgesi — runtime'da VMP
     tarafından açılan sanal alan).

2. **TZ TAVANI AŞILDI — LOADER.EXE 0x400000'DA**: wine PIE her zaman 0x400000'a oturuyordu
   (qemu `elf_et_dyn_base`) → PE alanı kilitliydi. Çözüm: **wine ELF'ini ET_DYN→ET_EXEC@0x1F000000
   statik-taban dönüşümü** (LOAD vaddr'ları + DYNAMIC adres-tag'leri + tüm .rel.dyn r_offset'ları +
   RELATIVE addend'ları + JMPREL r_offset'ları + **lazy GOT başlangıç değerleri** + .dynsym
   st_value'lar kaydırıldı; va2off/DT_GNU_HASH bugları bulundu ve düzeltildi).
   Kanıt: `mapping PE file metin2-mobware-v3-loader.exe at 0x400000-0xca6000` (ldZ.log).

3. **ÖNEK TAM DOLDU (45.356 satır registry)** — boot'un kayıt dolduran update fazı
   `.update-timestamp=disable` tarafından atlatılıyormuş; Environment (PATH/TEMP) anahtarları
   elle yazıldı; 862 dosya system32 + zlib1.dll (i686, user32'nin mingw bağımlılığı) + DejaVu fontları.

4. **WINE.EXEC + KAPI ZİNCİRİ TAM ÇALIŞIYOR**: execve=59 (57=fork'tu — turun en derin bug'ı!),
   `-R 0xC0000000` (3GB misafir alanı — wine vmsplit şartı), wineserver doğrudan ELF
   (Debian SH sarmalayıcısı yerine), **GUI decoy (Metin2Window/"Metin2") derlenip koşuyor** —
   11 süreçlik ağaç + ekranda pencere (kanıt SS).

5. **VM-MASKE ZİNCİRİ (4 vektör kapatıldı)**:
   - CPUID hypervisor biti → `-cpu qemu32,-hypervisor` (bit=0);
   - **CPUID marka dizesi** → qemu32 = "QEMU Virtual CPU version 2.5+"! → `-cpu core2duo` =
     "Intel(R) Core(TM)2 Duo CPU T7700 @ 2.40GHz";
   - **RDTSC** → qemu binary'ye `TSC>>12` yaması (cpu_get_host_ticks @file:0x276624) —
     ardışık delta 15966→**4** (gerçekçi!);
   - **SIDT/SGDT** → qemu env'ine `/proc/pid/mem` canlı yama: idt.base→0x8003f400,
     gdt.base→0x8003f000 (klasik Windows değerleri). **DİKKAT: IDT değeri CPU modeline göre
     değişir** (qemu32: 0x40839000, core2duo: 0x40802000 — +6 sn'de DoğRU değer yamalanmalı).

## 2. KALAN TEK ENGEL (turun sonunda net tanılandı)

VM tespiti hâlâ tetikleniyor: "Sorry, this application cannot run under a Virtual Machine."
**+relay parmak izi** (ldR3.log, 454.599. satır): kontrol zinciri
`VirtualQuery(0x00bf658c, ret=004d79a8=.dumbass kodu!) → GetModuleFileNameW → VMP MessageBoxW(ret=00bd9bcb)`.
Yani VMP'nin kalan kontrolü bir **bellek-bölgesi sorgusu** (VirtualQuery ile bir adresin
bölge öznitelikleri — tahmin: wine heap'inin sayfa tipi/State/AllocationProtect uyuşmazlığı;
0xbf658c = wine'ın PE-builtin yükleme bölgesi ~0x7Bxxxxxx altı heap).
Hypervisor-leaf (0x40000000) core2duo'da çöp döner (0x40000001+echo) — o daadayabilir;
qemu32'de sıfır dönüyordu ama marka "QEMU" idi. **İdeal model: gerçek marka + sıfır hypervisor-leaf**
(qemu binary CPUID yaması veya "486-markalı" özel CPUID tablosu).

**SIRADAKİ TUR (net plan):**
1. CPUID 0x40000000 yaprağını binary yamasıyla sıfırla (marka=core2duo kalır) → koş.
2. Hâlâ tetiklenirse VirtualQuery'nin sorduğu 0x00bf658c bölgesini /proc/pid/mem ile incele
   (page Type=MEM_PRIVATE/MAPPED, Protect) — wine'ın o bölgeyi Windows-vari özniteliklere
   sahip kılması (ya da adresi kaydırması) için köprüde qemu mmap davranışı ayarlanır.
3. VM tespiti geçtiğinde loader kendi akışına döner: LoadLibraryA("metin2-mobware-v3.dll") →
   DLL @0x10000000 → verdict (gerçek loader imajı SüREÇTE hazır — ilk kez!) → el-sıkışma
   0x042BB869 → loader'ın T-tablo sürücüsü → **menü loader'ın kendi DX11 penceresinde çizilir**.

## 3. TESLİM EDİLENLER

- `download/v496_kanit/` — SS'ler (decoy penceresi + final ekran), ldZ.log (+module, loader@0x400000),
  ldR3.log (+relay, MessageBox parmak izi), decoy log.
- Tezgah betikleri (scripts/): `w32q_env.sh` (idempotent kurulum), `elf_exec_yap.py` (ET_EXEC dönüşümü),
  `kosu_yamala.py` (başlat+IDT-yama), `xvfb_fb_ss.py` (ham FB ekran görüntüsü), `decoy_min.c`,
  `wq32.S` (Heaven's Gate köprüsü, execve=59), `xtest_key.py`, envanter/parse betikleri.
- Kök: `work/w32root` (1.1GB — qemu-ztsc, wine32 10.0, ET_EXEC wine.exec, Mesa llvmpipe i386).

## 4. ÖNEM'Lİ NOTLAR (sonraki tur için)

- **Doğru yamalı koşu reçetesi**: taze X → decoy (wine.exec, core2duo) → loader (wine.exec +
  IDT yaması +6 sn'de 0x40802000/0x40803000 → 0x8003f400/0x8003f000).
- Aynı koşuda birden çok loader denemesi yapmayın: ölü süreçlerin X pencereleri ekranda
  kalır (stale) — VLM analizini şaşırtır; her denemede Xvfb'i yeniden başlatın.
- `WINEDEBUG`/`WINEDLLOVERRIDES` Popen'a `env=` ile GEÇİRİLMELİ (yoksa sessizce yok sayılır
  — turun kayıp 40 dakikası bu bug'aydı).
