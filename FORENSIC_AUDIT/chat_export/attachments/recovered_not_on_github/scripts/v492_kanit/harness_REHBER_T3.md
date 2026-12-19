4. KATMAN T3 — MİNİ-HOST ARAŞTIRMA PLATFORMU (minihost/minihost.exe)

**Ne yapar:** `metin2-mobware-v3.dll` (ORİJİNAL paketli) tek başına minihost'a
`LoadLibrary` ile yüklenir; o zamana kadar kanıtlanmış **host sözleşmesi** gerçek
donanımda ilk kez ölçülür:

1. Başlamadan önce: `0x042B0000` bölgesine 64 KB sayfa `VirtualAlloc` edilir;
   `0x042bb869`'a elle yazılmış stub yerleştirilir (baytkodu aşağıda).
2. Stub, el-sıkışma anında TÜM yazmaçları yakalar → `kontrat_isleyici()` C fonksiyonuna
   döner → `minihost_log/el_sikisma_kontrati.json` (+ yığın dökümü + hücre anlık görüntüleri).
3. `py/sozlesme_dogrula.py` bunu V402 beklentisiyle karşılaştırır
   (ESP hariç — doğal stack konumu farklı olabilir; TSC tohum farkları akışı
   değiştirebilir; FARKLAR BİLGİDİR).
4. `antianti.cpp` shim'i kurulur: IsDebuggerPresent→0, CheckRemoteDebuggerPresent→FALSE,
   NtQueryInformationProcess(ProcessDebugPort/DebugObjectHandle/DebugFlags)→temiz,
   NtQuerySystemInformation(KernelDebugger)→kapalı, ThreadHideFromDebugger→yut,
   **MessageBoxW gözlemi** (kanal-c teşhisi: "File corrupted!" metnini loglar,
   kapatmadan kanal sınıflandırması yapar).
5. İsteğe bağlı: `host_cells.json` hücre ön-doldurma (py/host_cells_cikar.py çıktısı)
   ve DX11 panel thread'i (d3d11.dll'i süreçte hazır tutar — tembel çözümleme
   taramalarına yüzey sağlar).

**Stub bayt-kodu (0x042bb869):**
```
89 25 <abs32>   mov [g_kontratESP], esp   ; sözleşme ESP'si saklanır (6 bayt)
9C              pushfd
60              pushad
E8 <rel32>      call kontrat_isleyici     ; C tarafında JSON'a dökülür
61 9D           popad, popfd
<EYLEM>         ini'ye göre: EB FE (park) | C3 (ret) | CC CC CC (int3)
```
Park (default) = kontrat yazmaçları bozulmadan bekle; watchdog durum dosyasına
"EL-SIKIŞMA YAKALANDI" yazar. `ret` bilinçli çöküş deneyidir (V414 davranışının
gerçek donanımdaki tekrarı — [ESP] gerçek stack'te artık 0 değil, NE OLDUĞU ölçülür).

**T3'ün AÇMADIĞI şey (dürüst):** menü render. V388 §1d: payload ayrı VM programı;
giriş (taze VIP+anahtar+akış) host'ta. T3, o girişin ölçüm platformudur.

## 5. DERLEME

Gereksinim: **Visual Studio 2022** (veya Build Tools) — *x86 Native Tools Command
Prompt* (32-bit zorunlu: mobware DLL'i x86).

```
build.bat
```
İçeriği (özet):
```
cl /nologo /W4 /EHsc /O2 /DUNICODE /D_UNICODE panel\mob_panel.cpp      /link /OUT:bin\mob_panel.exe
cl /nologo /W4 /EHsc /O2 /DUNICODE /D_UNICODE capture\mob_cap.cpp       /link /DLL /OUT:bin\mob_cap.dll
cl /nologo /W4 /EHsc /O2 /DUNICODE /D_UNICODE capture\inj_yukleyici.cpp /link /OUT:bin\inj_yukleyici.exe
cl /nologo /W4 /EHsc /O2 /DUNICODE /D_UNICODE minihost\minihost.cpp minihost\antianti.cpp /link /OUT:bin\minihost.exe /FIXED /DYNAMICBASE:NO /BASE:0x00800000
```
Notlar:
- Tümü x86; `dxpanel.h`/`ring.h`/`ini.h` header-only, ortak dizinden `#include "../ortak/..."`.
- minihost'a `/FIXED /BASE:0x00800000 /DYNAMICBASE:NO`: EXE'miz 0x10000000
  (DLL tercih tabanı) ve 0x042bb869 (host bölgesi) ile ÇAKIŞMAsın.
- Kancalar inline asm kullanır → MSVC x86 gerekir (x64'te derlenmez; zaten süreçler x86).

## 6. FAZ PLANI VE BAŞARI ÖLÇÜTLERİ

| Faz | İş | Başarı ölçütü | Kilit risk |
|---|---|---|---|
| **F0** | build.bat yeşil | 4 ikili üretilir | MSVC sürüm farkları |
| **F1** | minihost + orijinal DLL (izole, ağsız, VM değil bare-metal tercih) | 3 sonuçtan biri kanıtlanır: (a) el-sıkışma yakalandı → kontrat JSON vs V402; (b) "File corrupted!" → doğal kanal-c teşhisi; (c) sessiz dönüş → init-bitmiş-log | RDTSC/TSC tohum farkları; kancasız ortamda Δk doğal mı? |
| **F2** | panel T1: gerçek istemcide menü aynası | panelde menü pikselleri görünür + izleyici.py uniq kare listesi üretir | kenarlıksız pencere modu |
| **F3** | mob_cap T2: oyun sürecinde ring akışı | panel `--kaynak ring` ile canlı akış; menü kareleri değişiklik-anlik görünür | kanka sırası; vtable sürümü |
| **F4** | Metin2_Brasil_v23 gelince: gerçek host içinde T2 + T3 bilgisi birleşir | menü gerçek oyunla açılırken kare akışı + (isteğe bağlı) host-bölgesi hücre izleme | istemci indirmesi (insan-oturumu, Y453 429) |
| **F5 (uzak)** | payload VM girişinin sentezi | Y156 67-boru kataloğuyla T-tablosu sondası hattı sürer; host bayt-kodu olmadan taahhüt YOK | yapısal kilit (V388) |

## 7. GÜVENLİK / ADAB-I MUAŞERET KURALLARI

1. **Örnek dosyalara dokunma:** analiz kopyaları üzerinde çalış (`work/binaries/` altındaki
   altın ikililer asla değiştirilmez — K6 salt-okur ruhu burada da geçerli).
2. **İzole makine:** minihost ve T2 deneyleri, ağ erişimi olmayan, gerçek donanımlı,
   kendi sorumluluğunuzdaki test Windows kutusunda yapılır. Mobware'nin manifestinde
   ntice.sys/iceext.sys (SoftICE), sbiedll.dll (Sandboxie), wine_get_version (Wine)
   ve SMBIOS bellenim taramaları görüldü: sanal makine/şebeke izolasyonu tercih edilir.
3. **Panel/izleyici salt-okur:** T1 hiçbir şey enjekte etmez; T2 yalnızca kendi
   d3d vtable'ımıza dokunur; hiçbir adım mobware imajını bellekte değiştirmez
   (bütünlük mimarisi zaten bunu cezalandırıyor — ve kanıtımızı kirletir).
4. **Log disiplini:** her koşu kendi dizinine yazar (`minihost_log/`, `kareler/`);
   `sozlesme_dogrula.py` çıktıları V-rapor formatına uygundur (JSON + kanıt satırları).

## 8. KANIT KOPRUÇUKLARI (araç ↔ mevcut bilgi)

| Araç öğesi | Kaynak kanıt |
|---|---|
| `0x042bb869` stub + beklenti sabitleri (sozlesme_dogrula.py gömülü) | V402 `host_sozlesmesi`; V388 §1b; V385 crash-durumu 9/9 |
| `Δk=0x8a231d78`, `k=0x79d9bb98`, verdict sabiti `0x5c454bb9`, boru kataloğu 67 | V375/V378/V388 (Y142/Y156) — minihost log yorumlamasında kullanılır |
| d3d11 + d3dx11 tembel çözümleme yüzeyi (panel thread) | V376 manifest (d3d11.dll, d3dx11_43.dll, D3DCompile, D3DX11CreateShaderResourceViewFromFileA) |
| anti-anti-debug hedef listesi | V376 manifest (IsDebuggerPresent ×çok, CheckRemoteDebuggerPresent, NtQueryInformationProcess…) + 6 HG karakterizasyonu |
| host_cells_cikar.py girdi formatları | v378 serisi olay/okuma JSON'ları + keylog (MOB_Birebir_Calisma_Rehberi §3.1) |
| "menü min