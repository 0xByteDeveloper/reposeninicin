# MOB_RENDER_HARNESS REHBERİ — Mimari, Kanıt Tabanı, Kullanım

**Sürüm:** 1.0 (13 Aralık 2026) · **Hedef:** metin2-mobware-v3.dll render yolunun
gözlemlenebilir hale getirilmesi ("safe alan" + kendi DX panelimizde render).

---

## 0. TEK CÜMLELİK KARAR

Mobware'nin menüsü **DLL'de değil, host bağlamında** koşan ayrı bir VM programıdır
(V388 kanıtı). Bu yüzden bu paket menüyü *"ayağa kaldırmaya"* değil, **çizildiği
ortamda yakalayıp kendi D3D11 panelimize aynalamaya** ve DLL'in **el-sıkışma
sözleşmesini** gerçek Windows'ta canlı ölçmeye odaklanır.

```
   [kanıt] V402: el-sıkışma 0x042bb869 = host EXE bölgesi (0x400000+0x2bb869)
   [kanıt] V388: 43 senaryo eliminasyonu → payload girişi yalnız host'ta; .text'te native payload YOK
   [kanıt] V414: DLL-tek-başına tavan kesinleşti (minihost ret → EIP=0)
   [kanıt] V376 manifest: d3d11.dll + d3dx11_43.dll (D3DCompile, D3DX11CreateShaderResourceViewFromFileA)
                         + ntice.sys/iceext.sys (SoftICE) + sbiedll.dll (Sandboxie) + wine_get_version
```

## 1. PAKET HARİTASI

```
MOB_RENDER_HARNESS/
├── README.md                    hızlı başlangıç + dürüst kapsam
├── build.bat                    MSVC x86 derleme tarifi
├── REHBER/
│   ├── MOB_RENDER_HARNESS_REHBERI.md   (bu dosya)
│   └── DURRUST_DEGERLENDIRME.md        (py/TEK_PROJE dürüst hükümleri)
├── ortak/
│   ├── dxpanel.h                D3D11 + GDI-uyumlu swap-chain panel yardımcısı (header-only)
│   ├── ring.h                   paylaşımlı-bellek kare-halkası protokolü (T2↔panel)
│   └── ini.h                    küçük ini okuyucu (header-only)
├── panel/mob_panel.cpp          T1+T2 görüntüleyici: ekran bölgesi yakalama VEYA ring kaynağı → kendi DX panelinde render, disk'e kare akışı
├── capture/
│   ├── mob_cap.cpp              T2: oyun sürecinde D3D11/D3D9 Present vtable yuvası kancası → backbuffer → ring
│   └── inj_yukleyici.cpp         T2 yardımcı: mob_cap.dll'i hedef sürece enjekte eder
├── minihost/
│   ├── minihost.cpp             T3: orijinal DLL'yi yükle + 0x042bb869 stub + kontrat logu
│   ├── antianti.h/.cpp          anti-anti-debug shim + MessageBoxW gözlem kancası
│   └── minihost.ini             yapılandırma
├── py/
│   ├── sozlesme_dogrula.py      minihost kontrat logu ↔ V402 sözleşmesi karşılaştırması
│   ├── host_cells_cikar.py      eski iz loglarından host-bölgesi hücre envanteri → host_cells.json
│   ├── izleyici.py              kare dizini gözlemcisi: dedupe (dhash), montaj PNG, envanter.md
│   └── bgra2png.py              ham .bgra → PNG (salt-stdlib)
└── bin/                         (derleme çıktıları — boş teslim edilir)
```

## 2. KATMAN T1 — DIŞ YAKALAMA (panel/mob_panel.exe)

**Soru:** "Mobware menüsünü oyuna çiziyorsa, o pikselleri bizim panelimize nasıl alırım —
hiç dokunmadan?"

**Cevap:** Ekranın o bölgesini yakala (BitBlt + CAPTUREBLT: üstteki katmanlı pencereler
dahil), kendi D3D11 swap-chain'imizin backbuffer'ına (GDI-uyumlu DXGI yüzeyi) çiz,
Present et. Enjekte etme, kanca kurma, mobware'nin bütünlük mimarisine SIFIR temas.

```
oyun penceresi + mobware overlay   [piksel kaynağı]
        │  GetWindowRect + GetDC(NULL) + BitBlt(CAPTUREBLT)
        ▼
32bpp BGRA karesi  ──►  [bizim süreç] mob_panel.exe
        │                     │ StretchDIBits (DXGI backbuffer GDI DC'sine)
        │                     ▼
        │              MOB DX PANELI (kendi swap-chain'imizde render)
        └─ kare değişince diske .bgra + .json meta (py/izleyici.py besler)
```

**Kullanım:**
```
mob_panel.exe                      # mob_panel.ini'yi okur; hedef pencereyi başlığa göre bulur
mob_panel.exe --baslik "Metin2" --fps 10 --kayit 1
```
- `--kaynak screen|ring|auto` (default auto: `Local\MOBCAP_RING` canlıysa ring, yoksa screen)
- `--baslik` / `--sinif` / `--surec`: hedef pencere seçimi
- Menü etkileşimi gerçek pencerede yapılır; panel gözlem + kayıt amaçlıdır
  (isteğe bağlı `--girdi_aktar 1`: panel üzerindeki tıklamaları hedef pencereye taşır)

**Sınırlar:** piksel-düzeyi görüntü; draw-call içgörüsü yok; münhasır tam-ekran
(exclusive fullscreen) modunda BitBlt boş dönebilir → oyunu kenarlıksız (borderless)
pencere modunda çalıştırın.

## 3. KATMAN T2 — SÜREÇ İÇİ YAKALAMA (capture/mob_cap.dll)

**Soru:** "Menü hangi karede, ne zaman çiziliyor? Backbuffer'ı tam O anda koparıp
güvenli alana akıtabilir miyiz?"

**Cevap:** Evet — ama mobware'ye değil, **DirectX'e** kancayla. Süreç içinde (oyunda):
kendi ürettiğimiz takılabilir takas zincirinin vtable'ındaki `Present` yuvasını
yamalarız (D3D11: IDXGISwapChain::Present idx 8; D3D9: IDirect3DDevice9::Present
idx 17 — vtable'lar dxgi.dll/d3d9.dll verisinde yaşar, süreçte tüm örnekler paylaşır).
Kancamız: original Present'i çağırmadan hemen önce backbuffer'ı bir staging
dokusuna kopyalar → Map → satırları `Local\MOBCAP_RING` halkasına yazar → sonra
orijinali çağırır. Piksel halkası **ayrı süreçteki** panelde/renderlanır: safe alan.

**Kritik sıra bilgisi (T2'yi doğru kuran tek ince nokta):**
```
doğru sıra:   oyun → [mob_cap kancası en içte] → mob_cap frame yakalar (menü HAZIR)
              → mobware kancası menüyü çizer → gerçek Present
yanlış sıra:  mob_cap en dışta olursa menü henüz çizilmemiş kareyi yakalar
```
Yani: **mob_cap.dll'i, mobware'den ÖNCE enjekte edin** (mob_cap en içte kalır).
Enjeksiyon: `inj_yukleyici.exe <pencere-başlığı|PID> <mob_cap.dll-tam-yolu>`.

**Sınırlar / dürüst notlar:**
- vtable yuva yaması süreç-genelidir: o süreçteki TÜM swap-chain'lerin Present'i
  bize gelir (oyununki + varsa başkası) — filtre, cihaz çözünürlüğü değişimini takip eder.
- İlk Windows derlemesinde vtable indeksi/API sürüm farkı çıkarsa: minihost_log
  tarzı günlükten tespit edilir; kod tek yerde (`vtable_yamala()`) toplanmıştır.
- mobware kendi Present kancasını Kurulum fazında atıyorsa ve yamayı ÜSTÜMÜZE
  yazarsa (slot'u kendisi alırsa) kancalarımız zincirlenir — yine yakalarız;
  sadece "kanka savaşı" ihtimali günlükten görünür.

## 4. KATMAN T3 — MİNİ-HOST ARAŞTIRMA PLATFORMU (minihost/minihost.exe)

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
| "menü mini-host'ta açılmaz" hükmü | V388 §1e Y157 (a)-(d) eliminasyonu; V414 tavan kanıtı |

## 9. SIK SORULAR

- **"lpd3d pointer'ı sahte bir değere çevirip menüyü kendimize mi çizdirelim?"**
  Menünün çizim kodu payload VM programındadır; DLL tek başına o koda **giremez**
  (V388). lpD3D sahteciliği ancak host girişini çözdükten SONRA anlam kazanır
  (F5). Bugün doğru araç: T1/T2 yakalama + aynalama.
- **"Neden ring (paylaşımlı bellek) yerine socket?"** Oyun karesi 1920×1080×4 ≈ 8 MB;
  aynı makinede socket gereksiz kopya/latans üretir. `Local\` mapping + sıra-paritesi
  çift tampon, en düşük dokunuşlu yoldur.
- **"Panel gerçek D3D11 mi?"** Evet: kendi ID3D11Device'ımız + IDXGISwapChain'imiz
  (GDI-uyumlu backbuffer). GDI yalnızca BGRA'yı backbuffer'a basmak için kullanılır
  (GDI-on-DXGI yüzeyi); Present gerçek D3D11 sunumudur.
- **"Linux sandbox'ta neden test edilmedi?"** Windows API + D3D hedefli natif kod;
  sandbox'ta Windows derleyici yok (mingw da yok). Python araçları burada test edildi;
  C++ tarafı F0 kontrol listesiyle teslim edildi.
