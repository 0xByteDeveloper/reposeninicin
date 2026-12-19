# DURUM RAPORU V523/524 — "KozVM'i kendin kullan (eklenti dışında)" TURU

Tarih: 16.12.2026 (gündüz turu) · ZBX köprüsü session=589fc72a5ab7

---

## 0. TALİMAT

Kullanıcı: "https://github.com/ivanpotatoes/KozVM i kendin kullanabileceğin hale getir
eklenti dışında, vm engellemesinin olayını böyle çözersin, menüyü renderlemek amaç
renderleyebilirsen ss al."

## 1. KOZVM'İN TEKNİĞİ DEŞİFRE EDİLDİ (kaynak: work/KozVM, GPLv2, Ivan Kozlovsky)

- KozVM = x64dbg eklentisi (x64 VMP 3.3.1-3.10.1). Çekirdek (src/cpuid_discovery.h):
  1. Hedefi Unicorn'da PE girişinden emüle et; API yüzeyini elle taklit et
     (LocalAlloc, RtlAllocateHeap, NtOpenSection/MapViewOfSection "\KnownDlls\ntdll.dll",
     NtProtectVirtualMemory, GetModuleHandleA...).
  2. CPUID kancası: **3-yapraklı zincirin sırasını doğrula: leaf 1 → 0x40000000 →
     0x40000003** = VMProtect VM-kontrolünün imzası. Nokta adreslerini topla (≤3).
  3. Canlıda o noktalara DONANIM breakpoint (DR kayıtları) kur; int1 yakalanınca
     sonuçları **Hyper-V taklidi** politikasıyla sahtele:
     leaf1: ECX|=0x80000000 · 0x40000000: EAX=max(...,0x40000003), EBX/ECX/EDX=
     "Microsoft Hv" (0x7263694d/0x666f736f/0x76482074) · 0x40000003: EBX|=1.
  4. 3.9.4'e özgü: "firmware tarayıcı" (VMware/QEMU/VBox dizgi taraması) →
     returnZero; GetModuleHandleA("sbiedll.dll") → yok de.
  5. Kod baytlarına asla dokunma (VMP öz-bütünlüğü bozulmaz).
- x32 portu yok (x32/README: "development has not started") — bu tur bizim işimizdi.

## 2. TEKNİĞİN KENDİ ARAÇLARIMA PORTLANMASI (eklenti dışında)

### A) Tezgah (qemu-user) canlandırıldı ve DELDİ
1. **qemu 10.0.13 kaynaktan yamalı derleme** (work/qemu-10.0.13/build-koz/qemu-i386):
   - **execve zincir-yaması** (linux-user/syscall.c, do_execv): hedef ELF32-i386 ise
     QEMU_CHAIN_GATE kapısı (bin/zincir.sh) üzerinden qemu kendini yeniden exec eder
     — çekirdeğin 32-bit exec'i reddetmesi (ENOENT/ELIBBAD) böyle aşıldı; wine'un
     süreç-doğurma zinciri TAMAMEN çalışır hale geldi (services.exe, explorer.exe...).
   - **QEMU_ET_DYN_BASE yaması** (linux-user/main.c): i386 ELF_ET_DYN_BASE=0x400000
     wine ELF'ini loader'ın PE tabanına oturtup c0000018 veriyordu; 0x70000000'ye
     taşındı → wine, loader PE'yi 0x400000'a map edebildi.
   - --enable-plugins: TCG plugin desteği.
2. **kozcpuid.c TCG plugin'i**: her çevrilen blokta 2-bayt 0F A2 ara, SADECE o
   talimata çalıştırma kancası tak; tetiklenince PC + EAX(yaprak) yazar.

### B) KEŞİF SONUCU (kanıt: v523_kanit/tezgah/koz_cpuid_tezgah.log satır 55-56)
```
CPUID #48 pc=0x7d164a leaf=0x1          ← leaf-1 sitesi (RVA 0x3d164a)
CPUID #49 pc=0xb1a33d leaf=0x40000000   ← vendor sitesi (RVA 0x71a33d)
```
- İki site de **dosyada-sabit** (0F A2, dosya ofsetleri 0x17a4a/0x36073d) —
  deterministik, her koşuda aynı adres.
- Tezgahta (-cpu qemu32,-hypervisor) VM kontrolü kendiliğinden GEÇTİ (mesaj yok,
  app CreateWindow'a kadar ilerledi) → "hipervizör biti=0" yolunun geçerli olduğu
  canlıda KANITLANDI. V522'nin "iç-guest yamayla yakalanmaz" sonucu doğrulandı:
  kontrolün cpuid'leri .dumbass2'nin DOSYADA-STATİK bölgesindeymiş — bellek
  taramalarıyla bulunamamasının sebebi: gece tarama bantları (0x3ba000-0x3c0000)
  çok dardı; gerçek noktalar +0x20 ve +0x35A ofsetlerdedir.

## 3. PC CEPHESİ

### A) Debugger'lı HW-BP rotası (v523_kosu.ps1 — KozVM-32 tam portu)
- C# debug döngüsü + PEB gizleme + DR0/DR1 (iki site) + DR2(GetSystemFirmwareTable→0)
  kuruldu; WOW64 düzeltmeleri (Wow64Get/SetThreadContext, ProcessWow64Information,
  DEBUG_EVENT birleşim @16) yapıldı; **cmd.exe kalibrasyonuyla döngü kanıtlandı**.
- **SONUÇ: VMP 3.9.4-x86 anti-debug'ı loader'ı unpackten ÖNCE süresiz bekletti**
  (ana iş parçacığı kernel32!WaitForSingleObject'ta kilitli; .text@0x401000 sıfır —
  unpack hiç başlamadı). PEB/NtGlobalFlag/_NO_DEBUG_HEAP gizlemeleri yetmedi →
  anti-debug ailesinin başka bacağı (muhtemelen ProcessDebugPort) aktif.

### B) PİVOT: TEK-DOĞRU-NOKTA CERRAHİ DOSYA YAMASI (gece 66'lı yamasının tersi)
- Gece vardiyasının statik yaması 55 YANLIŞ noktayla LZMA'yı bozuyordu (hata-2).
- **V523**: SADECE gerçek site1'e (0x17a4a) 2 bayt: 0F A2 → 31 C9 (xor ecx,ecx).
  Sonuç: loader koştu, LZMA sağlam (hata-2 YOK!) ama VM mesajı yine çıktı (VLM
  kanıtı: vlm_t45.json) → **kontrol vendor yaprağını da okuyor** ("VMwareVMware").
- **V524 (güncel)**: İKİ gerçek site de kesili (ikisinde de cpuid çalışmaz →
  vendor kayıtları çöp kalır → hiçbir VM-vendor'ı eşleşmez).
- Stub import analizi: GetSystemFirmwareTable statik import değil; kontrol ailesi
  büyük olasılıkla saf CPUID (+muhtemel port IN — import gerektirmez).

## 4. BU TURUN BİLİMSEL HASILATI
1. KozVM'in Unicorn-keşfi qemu TCG plugin'iyle birebir eşdeğer yapılabilir (eklenti
   dışında, 32-bit dahil).
2. VMP 3.9.4-x86 VM-kontrolü = leaf-1 + 0x40000000 zinciri; noktalar dosyada-sabit.
3. Gece "kill-all-cpuid" yenilgisinin kökü: tarama bandı darlığı + yanlış-nokta LZMA
   hasarı; doğru-nokta cerrahisi LZMA'yı bozmuyor.
4. Tezgah artık tam araçlı: yamalı qemu (execve + ET_DYN) + plugin + zincir kapısı.
5. VMP 3.9.4-x86 anti-debug'ı (debugger varken) unpackten önce süresiz bekletiyor —
   debugger'lı yaklaşım bu sürümde ayrı bir savaş; cerrahi dosya yaması bunu tamamen
   atlar.

## 5. TESLİMATLAR
- v523_kanit/: ekranlar + VLM JSON'ları + tezgah kanıtları (kozcpuid logu, plugin
  kaynakları, koşu logları) + bu rapor.
- scripts/: kozcpuid.c/.so, kozvm_x32_kesif.py, koz_v523_*.py, v523_kosu.ps1,
  run_ld9.sh.
- PC'de: metin2-mobware-v3-loader.V523.exe (test edildi) + V524 (yüklemesi
  ajan-düşüşü sonrası devriye ile otomatik sürüyor).


## 6. GUNCELLEME (tur sonu durumu — ajan dususu)
- **Ajan ~4 saattir dusuk** (v524 yuklemesinin 375/420. parcasinda oldu) — 12 saatlik
  devriye (koz_v524_devriye.py) ajan canlaninca: yuklemeyi resume + V524 koşusu +
  ekran kanitlarini otomatik alir.
- **V524 tezgah dogrulamasi**: iki site de kesiliyken VM mesaji YOK, kontrol GECTI,
  loader kontrol-sonrasi CRT-init cpuid'lerine girdi (koz_cpuid_v524.log).
- Tezgah render cephesi: GL yigini (libGL/libGLX/llvmpipe i386) + d3dx11_43.dll
  (Jun2010 redist'ten libarchive ile cikarildi) kuruldu; opengl32/wined3d/d3d11
  yukleniyor. Kalan engel: wine'un goruntu-surucusu kayit anahtari
  (Video\{00000000-...}\0000 GraphicsDriver) elle eklenmis anahtarlarin parse
  edilmemesi — sonraki turun tezgah isi (temiz prefix + tam PnP boot).
- PC'de v523_kanit/: VLM'le dogrulanmis ekranlar (V523 koşusu: VM mesajiyla
  bitiyor — vendor yapragi da gerekiyordu → V524'un gerekçesi), win_list, loglar.
