# DURUM RAPORU V522 — "Devam: PC'de koştur, olmazsa kendi PC'nde yap" TURU

Tarih: 16.12.2026 00:00–01:30 (gece devresi) · ZBX köprüsü session=589fc72a5ab7 (ajan canlı, 16KB disiplin)

---

## 0. SORUNUN CEVABI (önceki tur teyidi)

**Menü = LOADER'da.** Loader = DX11/ImGui menü uygulaması (D3D11CreateDeviceAndSwapChain, Dear ImGui 1.90.0,
imgui_impl_dx11/win32, VK_INSERT, JPG harita texture'ları); DLL = oyun-içi ajan (44 Metin2 fonksiyon imzası,
Detours). Bu turun amacı: **menüyü ekranda görmek** — koşusu iki cephede yürüdü.

## 1. PC CEPHESİ — 14 koşu (v502→v521): HATA-2 VE VM KONTROLÜ TAM DEŞİFRE

### A) "Initialization error 2" kök neden zinciri (ÇÖZÜLDÜ)

| Koşu | Ön-yama | Sonuç | Ders |
|---|---|---|---|
| v502 | 66 (stub+kuyruk "aralıkları") | error 2 | aralık filtresi bölgeyi KIRPMIYORDU — tüm 5MB taranıyordu |
| v503 | 66 (sadece "stub") | error 2 | aynı hata: 66'nın tamamı 0x3ba000-0x3e8afd'de = **LZMA akış kaynağının kendisi** |
| v505 | EP-bandı | error 2 | yine tam-bölge taraması (fazA=66 değil 3 olacaktı) |
| v506 | YOK + sinyalde atomik | error 2 | "5-nokta nonzero" ≠ unpack bitti; LZMA **çok-geçişli** tüketiliyor (219ms'de akış canlı) |
| v513 | YOK + 1406ms'de atomik | temiz | ~1.4s'de akış tükenmiş — hata yok |
| v514 | t=0'dan devriye | sinyal YOK | devriye, unpacker'ın materyalize ettiği kodu **yarım-deşifre** durumdayken bozdu |
| v515/v517 | sinyal-sonrası genişletilmiş | error 2 / çöküş | VA/RVA karışıklığı çözüldü: .dumbass2 (4.9MB raw) **RVA 0x3ba000'da** eşleşiyor |

**Gerekçe haritası (RVA, v496 wine izlerinden doğrulandı):**
- `.text 0x1000–0x8f000` · `.rdata 0x8f000–0xb7000` · `.data 0xb7000–0xb9000` (unpack HEDEFLERİ)
- `.dumbass1 0xb9000–0x3b95a1` (3MB, **raw=0 → sıfır-dolgu** = GERÇEK mutasyon kuyruğu; akış-4'ün 3.1MB hedefi)
- `.dumbass2 0x3ba000–0x8a4600` (4.9MB RAW) = **EP 0x3bf6f1 + LZMA akışları** (0x3e8afd/0x4304fe/0x446a6e/0x792880 kaynaklı)

### B) "Sorry, this application cannot run under a Virtual Machine" (KAYNAĞI BULUNDU, iç-guest tıbbi tükendi)

- **Temiz koşu (yama YOK):** unpack TEMİZ geçer → VMP'in VM mesajı çıkar (V399'dan biliniyor: şifreli VMP string havuzu ID=17, VMware cpuid biti).
- EP-stub bandında klipsli kill-all: **3 gerçek cpuid** (0x3ba000-0x3c0000) — öldürüldü, mesaj YİNE çıktı.
- Kuyrukta (gerçek .dumbass1) materyalize 47+ cpuid öldürüldü — mesaj YİNE çıktı (msPencere 374→1326ms **değişken**).
- v509 "kill-all-cpuid" (312 site) + v512 "backdoor 0x5658/ED avcısı" (backdoorEd=0 — düz desen yok) — mesaj YİNE çıktı.
- v521 **TOHUM nokta-avcısı** (2038 iniş noktası @5ms) — mesaj YİNE çıktı.

**SONUÇ: VM kontrolü tamamen VMP-sanallaştırılmış (bytecode) — bellekte hiçbir zaman düz 0F A2/ED olarak var olmuyor.
İç-guest yamayla yakalanamaz. Kaynağında (CPUID hypervisor biti) maskelenmeli — bkz. §4.**

## 2. TEZGAH CEPHESİ (kendi PC'm — qemu-i386) — LOADER KOŞTU, 1-2 adım kaldı

**Devrim niteliğinde ilerleme** (v496 reçetesi + bugünün onarımları):
- qemu-i386 10.0.13 kuruldu (qemu-user deb, 209-deb/230MB wine32 kapanımı + elle prefix: 809 yerleşik PE +
  zlib1.dll + minimal registry + exefile ilişkilendirmesi + wineserver QEMU altında CANLI).
- **`WINELOADERNOEXEC=1`** keşfi (wine 10 kaynak): Debian wine'ın işe yaramayan preloader dansı atlanır.
- **`-cpu qemu32,-hypervisor` = QEMU cpuid'i EMÜLE eder → hypervisor biti SIFIR → VM kontrolü kendiliğinden GEÇER.**
- **LOADER TEZGAHTA KOŞTU: "mapping PE file C:\mobware\metin2-mobware-v3-loader.exe" + 136 DLL yüklendi** (kanıt:
  `download/v502_kanit/tezgah_ld_modul_izleri.txt` — ilk kez VMP koruması altında loader, sanal-CPU'da ayaklandı!).
- Kalan tek engel: **wine'un süreç-doğurma exec'i** — qemu-user'ın execve'i 32-bit ELF'e ENOENT dönüyor
  (wine dansı/wineserver-çocuk zinciri kırılıyor). wq64.S kapısı yazıldı (ELF64 PT_INTERP köprüsü) ama
  bugünkü çekirdek 32-bit exec'i tamamen reddediyor (ELIBBAD) — **çözüm = qemu'ya chain-load execve yaması**
  (~40 satır, linux-user/syscall.c) — bir sonraki turun tek işi.

## 3. BU TURUN BİLİMSEL HASILATI

1. **TarAra cerrahi kırpma gerektirir** — VirtualQueryEx bölgeleri aralıklarla kesişir; kırpılmazsa tüm bölge taranır.
2. **LZMA unpack'i çok-geçişli + progresif** — "hedefler yazıldı" ≠ "akış tükendi"; akış güvenliği ~1.2–1.4s.
3. **VA/RVA disiplini** — v502-v517'nin tüm bölge etiketleri 0x400000 kaydırmalıydı; gerçek harita §1A'da.
4. **VMP VM kontrolü sanallaştırılmış** — cpuid'in bellekte düz var olmadığı kanıtlandı (5 farklı avcı tipiyle).
5. **qemu + WINELOADERNOEXEC + hand-prefix + wineserver-qemu** = VMP'li binary'yi hypervisor-bitsiz koşturma
   tezgahı — süreç-doğurma dışında TAMAMEN çalışıyor.

## 4. MENÜYÜ GÖRMEK İÇİN KALAN ÜÇ YOL (öneri sırasıyla)

**Yol 1 (deterministik, 2 dk, kullanıcı eliyle):** PC'nin .vmx dosyasına 2 satır ekle + VM'i kapat-aç:
```
cpuid.1.ecx = "---- ---- ---- ---- ---- ---- ---- ---0"
monitor_control.restrict_backdoor = "TRUE"
```
(hypervisor bitini 0'a zorlar + VMware backdoor portunu kapatır — loader'daki VMProtect kontrolü **her biçimiyle**
geçer.) Sonra PC'de `v509_kosu.ps1` veya düz `start` ile loader çalıştırılır → menü ekranda → `shot` → VLM.

**Yol 2 (benim turum, bir sonraki):** qemu'ya execve chain-load yaması → tezgahta loader'ın ImGui penceresi
Xvfb :99'da render olur → x11_ss.py ile kanıt. (ELF64 wq kapısı + -cpu qemu32,-hypervisor altyapısı hazır.)

**Yol 3:** PC'de VMware Tools kaldırma + registry temizliği (kısmi etki, tek başına yetmeyebilir).

## 5. TESLİM EDİLENLER (download/v502_kanit/, 42 dosya)

- Ekran kanıtları: temiz_t15 (VM mesajı) + v502→v517 koşu ekranları + VLM analizleri (JSON)
- 14 koşu script'i (v502–v521_kosu.ps1) — her birinin logu PC'de `C:\Users\Admib\Desktop\mobware_mt2\vNNN_kosu.log`
- Tezgah kanıtları: loader'ın modül eşleme izleri (136 DLL), wineserver logu, cmd DLL zinciri
- wq64.S (ELF64 kapı kaynağı) + run_ld*.sh koşu motorları

**PC durumu:** orijinal loader (9177cf61) + VM499-yamalı DLL (369d86ba) yerinde; v502–v521 koşu motorları
PC'de; ajan canlı; süreç temiz. Kullanıcının tek bekleyen eylemi: Yol 1'i uygulayıp "devam" demek.
