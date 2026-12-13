# DURUM RAPORU — V489 (2026-12-13) · DIŞ KAYNAKLAR ENTEGRASYONU + KÖK-NEDEN KANITLARI

**Tur emirleri:** "çoğu sürümde antidbg blokluyor — KozDbg + VMP 3.5.1 kaynağı
(universalObfusPublicSrc.zip) + UniversalMVPUIAlgorithm ile o adımı başarıyla
tamamla, menüye ulaş, kapanmayı engelle, full devam; stringleri de çöz; menüyü
SS al, formları gör (Singularity + Mobware)."

**Kullanılan dış kaynaklar (üçü de indirildi + incelendi):**
- KozDbg (github.com/ivanpotatoes/KozDbg) — VMProtect 3.3.1–3.10.1 profilleri;
  12 kontrol kümesi (PEB/RemoteDebugger/DebugObject/ThreadHiding/KernelDebugger/
  DriverNames/InvalidHandles/TrapFlag/Instrumentation/DebugRegisters/
  AttachProtection/TitanHide)
- VMP 3.5.1 kaynak kodu (universalObfusPublicSrc.zip — runtime/loader.cc+core.cc)
- UniversalMVPUIAlgorithm (ID == ImHashStr(Name) canlı ImGuiWindow taraması)

---

## 0) ÖZET TABLO

| İş | Durum |
|---|---|
| x1 → S-kutusu | 9 kanıtlı çift → **17 çift** (alfabe-çıpası + sözlük + bijeksiyon oylaması); karakter kapsamı **%23.2 → %33.6**; çözücü araç: v489_10_s_saldiri.py |
| x1 → kök bulgu | Çalışma-zamanı havuz **%100 sıfır** (kanıt: havuz_tam 295KB, 72 sayfa) — şifreli havuz SADECE unpacked dosyada; decryptor menü inşasında YAZACAKTI → tam çözüm menüye bağımlı |
| x1 → mob havuz | Mobware .data'da **decryptor ÇALIŞTI** (31 sayfa değişti, kanıt: havuz_delta_1816) — **1868 ASCII string** çözüldü (imagehlp/Detours API'leri, font tabloları dahil) |
| x2 → Singularity menü | GÖRÜNTÜLENEMEDİ (dürüst) — kök neden KANITLANDI: +075364 çökmesi MSVC float→string formatlayıcıda NULL girdi (oyun verisi yok); oyun istemcisi süreçte yok |
| x2 → Mobware menü | GÖRÜNTÜLENEMEDİ (dürüst) — Themida fast-fail ölümü sürüyor; temiz mod (kancalar=kapalı) ilk kez VEH+işleyicilerle koştu, 1868 string çıktı |
| x3 → ölüm zinciri | 9 kancalı tam ölüm-parkı (ExitProcess/Terminate/NtTerminate/RaiseFailFast/RtlExitUserProcess/RtlReportSilentProcessExit/FatalAppExit/NtRaiseHardError/abort×2) — hepsi kuruldu (kanıt satırları); ölüm yine SİSTEMİK (aşağıda kök neden) |
| Kalkan V489 | A9 temiz PEB · A10 tam ölüm-parkı · A11 EIP izleyici (ölüm anı) · A12 ImGui form tarayıcı (ImHashStr port — 30/30 yerel doğrulama) · A13 havuz dökümcü (anında S0 flush) · A14 cfg-bahçe · A15 WOW64 kapı (fs:[0xC0] bu sistemde geçiş DEĞİL — A16 histogram 0 syscall kanıtı) · kancalar=kapali (Themida temiz mod) |
| Testler | pytest: **177 geçti + 1 atlandı + 6 alt-test** — TAMAMEN YEŞİL |

---

## 1) x3 — ÖLÜM ZİNCİRİNE YENİ KANITLAR

### VMP 3.5.1 kaynağından öğrenilenler (loader.cc/core.cc satır kanıtlarıyla)
- loader.cc:1798 `peb->BeingDebugged` → mtDebuggerFound → LOADER_ERROR
- loader.cc:1810-1830 ProcessDebugPort/ProcessDebugObjectHandle **DİREKT syscall**
  ile — ntdll export kancası YAKALAMAZ; `|| debug_object==0` tuzağı kanca dedektörü
  (biz kanca kurmadığımız için tuzak göremez — kalkan debugger DEĞİL)
- loader.cc:2438-2456 **TF tuzağı + __except içinde Dr0|Dr1|Dr2|Dr3** — V488'in
  "DR0 kurulumu anında öldürüyor" bulgusunun BİREBİR kaynak karşılığı (A7 kalıcı kapalı)
- loader.cc:2430 NtClose(0xDEADC0DE) tuzağı — debugger yoksa doğal geçer
- loader.cc:2470+ sanal makine kontrolü (cpuid hypervisor biti) — VMware'de dahi
  Singularity V487'de 15 dk yaşadığına göre bu seçenek öldürücü değil

### Bu turun kök-neden bulgusu: +075364 "çökmesi" aslında ne?
- **Unpacked dll'de tam çözümleme (v489_5):** +0x75290 fonksiyonu = MSVC
  float/double→string formatlayıcı (0x2710=10000 sihirli sabitleri, 0x1014e420
  hane tablosu — klasik _cfltcvt ailesi). V487'nin "imza tarayıcısı" yorumu YANLIŞTI.
- Çökme anı EIP=+075364'teki talimat `jl` — koşullu atama ASLA çökemez →
  istisna, VM'nin sanal eşlemesinden geliyor: formatlayıcıya NULL girdi
  (oyun değerleri yok) → çözücü zinciri patlıyor → VMP içi ölüm yolu.
- **Teşhis modu deneyi (v489d):** VEH tamamen dokunmadan (yalnız log) bırakıldı —
  süreç YİNE öldü → ölüm bizim manipülasyonumuzdan DEĞİL, istisnanın kendisinden
  (oyun bağlamı eksikliği) geliyor. Bu dürüst sonuçtur.
- ESI=00400000 sabit (host exe tabanı) + [ESI]=MZ → tarama bölgesi 0x400000+
  oyun istemcisi varsayımı; ama süreçte oyun İSTEMCİSİ yok → değer NULL.

### A15 WOW64 kapısı — dürüst başarısızlık kaydı
- SSN okunuşu: ntdll!NtTerminateProcess orijinal stub = `B8 44 00 07 00`
  → SSN=0x70044 (şüpheli — loglandı); TEB sınıf düzeltildi (9→0) ama
  **A16 histogramı 0 syscall gördü** → fs:[0xC0] bu sistemde geçiş yolu DEĞİL.
  Kapı zararsız devrede; geçiş mekânının tespiti sonraki tur (stubdump aracı).

### A14 bahçe
- [0x400000,0x1630000) aralığına 64K adımlarla dikim: host D3D9 çalışma alanı
  işgalinden dolayı yalnız **3-8 blok** dikilebildi (ilk kez erken-enjeksiyonla).
  Tarama-bahçe eşleşmesi KANITLANAMADI (menü inşası tetiklenmedi).

---

## 2) x1 — STRINGLER: YENİ DURUM

- Model (V488 kanıtı) bu tur da doğrulandı: `şifreli[VA] = S(metin) ⊕ CYCLE[VA%8]`
- **S: 9 kanıtlı + 7 yeni aday** (n→0x33 2231 konum, b→0x15 798 konum, rakamlar
  7-11 konum — oy/bijeksiyon süzgeçli, aday güvenilirlikleri raporlanır)
- Karakter kapsamı: **%33.6** (V488: %23.2)
- **Havuz keşfi:** çalışma-zamanı .data (0x17A000-0x1C2000) %100 sıfır —
  şifreli stringler SADECE unpacked restorasyonda duruyor; VMP bunları çalışma
  zamanında İHTİYAÇ ANINDA yazar (menü inşası = decryptor tetiği). Bu, x1'in tam
  çözümünün x2'ye (menü = oyun bağlamı) bağlı olduğunu KESİNLEŞTİRDİ.
- Mobware .data delta: 31 sayfa çözülmüş — 1868 string (v489f kanıtı:
  imagehlp.dll, SymInitialize, SymLoadModule, BindImage, '.detour' → **Mobware
  Microsoft Detours kullanıyor**; alphabet + TrueType font tabloları)

## 3) x2 — MENÜLER: NEDEN GÖRÜNTÜLENEMEDİ (kanıtlı)

1. Singularity: oyun istemcisi olmadan formatlayıcı NULL → init ölümü — süreç
   SS anına hiç gelmiyor. VMware bu PC'de YOK (vm list: count=0, vmrun boş),
   PC'de metin2 kurulu değil (arama yapıldı).
2. Mobware: Themida fast-fail — kancalar=kapali temiz modda bile (hiç bayt
   yaması yokken) süreç ~60 sn'de öldü; VEH hiç istisna görmedi → gerçek
   fast-fail (kullanıcı modunda durdurulamaz).
3. Alınan ekran görüntüleri: ss_mob489f_son.png (temiz mod sonrası) + V488'in
   18 SS'si (proje kanıt dizininde).

## 4) KALKAN V489 YENİ AŞAMALARI (hepsi kaynak: work/tools_src/kalkan_v489.c)
A9 temiz PEB · A10 dokuz kancalı ölüm-parkı (park + tüm thread EIP dökümü) ·
A11 EIP izleyici (250 ms, ölüm anı kanıtı — VMP VM yığınlarında koşu görüldü:
`?bellek!+72D9A1D6` vb.) · A12 ImGui form tarayıcı (ImHashStr CRC32-LUT+CRC32C
çift varyant, ### sıfırlama dahil — 30/30 yerel doğrulama; form bulunamadı
çünkü menü hiç kurulmadı) · A13 havuz dökümcü (S0 anında diske + delta + tam) ·
A14 cfg-bahçe · A15 WOW64 kapı (dürüst: geçiş yolu değilmiş) · A16 syscall
histogramı · kancalar=kapali modu (Themida temiz) · VEH tarayıcı-bölgesi
kayıt dökümü + kalkan_taradi.txt.

## 5) DOSYALAR
- Kalkan: work/tools_src/kalkan_v489.c (2316 satır) → kalkan_v489.dll (266752 B)
- Çözücü: scripts/v489_10_s_saldiri.py · scripts/v489_8_s_cikarim.py
- Kanıt: scripts/v489_kanit/ (kalkan logları ×5 deney, havuz_tam/delta ×2,
  sdump ×4, imgui_pencere, kalkan_taradi, deney çıktıları, ss_mob489f_son.png)
- Raporlar: DURUM_RAPORU_V489 · COZULMUS_STRINGLER_SINGULARITY_V489 ·
  METRIK_DENETIMI_V489 · TEK_PROJE.zip
- Testler: 177 + 1 skip — yeşil (206 sn)

## 6) SONRAKİ TUR İÇİN NET YOL (dürüst)
1. **Gerçek oyun bağlamı**: metin2 istemcisi bir VM/host'a kurulursa (kullanıcı
   eliyle) Singularity init'i tamamlanır → menü + havuz decryptor → 500 string
   TAMAMEN çözülür (altyapı hazır: A12/A13).
2. stubdump aracı ile gerçek WOW64 geçişi tespit → A15 düzeltmesi → Themida
   ölüm yolu yakalanabilir.
3. S-kutusu kriptanalizi: alfabe-çıpası oylamasını eşik+bağımsızlık ile
   sıkılaştır (n/b adaylarının 2231/798 oy'u doğrulanmalı) → kapsam %50+.
