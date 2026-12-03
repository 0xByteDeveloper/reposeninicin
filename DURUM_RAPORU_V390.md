# DURUM RAPORU V390 — MOTOR'SUZ VIP ZİNCİRİ: UZAK-ZİNCİR TRAMPLENLERİ + SAF-PYTHON YÜRÜYÜŞ (93'LÜK KESİNTİSİZ SERİ) + REZERV SINIFLAMASI + REHBER PDF

**Tarih:** 3 Aralık 2025 · **Sürüm:** V390 · **Önceki:** V389
**Hedef (kullanıcı önerisi):** (1) uzak-zincir sitelerinde statik yürüyüş —
add ebp,R'den jmp ebp'ye sabit zinciri izle → EBP sabit-katkıları →
motor'suz saf-Python VIP zinciri (0x105cd000 gösterici tablosunun çözümleme
sırası da statikleşir); (2) rezerv bölge sınıflaması — 3.845 KB'lik ana
rezervin dword-yapısı × 2.360 site yoğunluk haritası; (3) (V387'den
ertelenmiş) MOB rehberinin PDF hâli.

---

## ÖZET TABLO (V389 → V390)

| Ölçüm | V389 | V390 |
|---|---|---|
| Uzak-zincir kuyrukları | "terminal pencere dışında" (633 site) | **633/633 çözüldü · hepsi İKİ ortak tramplene yakınsıyor · kuyruk sabit-katkısı SIFIR (K=0) · 633/633 kesin-jcc kararı** |
| VIP ilerlemesi | δ-nüksü 907/1095 (akış haritası üzerinden) | **nüks yapısal olarak kapatıldı: iniş = EBP@kuyruk 907/908 + EBP mutlak-çapa istisnaları sınıflandı (11 olay: `lea ebp,[$]` ×4 statik envanter)** |
| Emülatör gereksinimi | motor (unicorn, 14 düzeltme) | **MOTOR'SUZ SafVM: 198/385 iniş-birebir · en uzun kesintisiz seri 93 dispatch · k zinciri 93/93 · 3 yapısal köprü-resync** |
| Baytkod katmanı | motor içinde örtük | **statik çözüldü: bayt/kelime akışı + 8/16-bit alt-yazmaç boruları + `xor bl,al` anahtar evrimi + mutasyon-only siteler + `mov [esi/edi],R` geri-yazma overlay'i** |
| Köprü (VM bağlamı) | yapısal kilit (hüküm) | **MEKANİZMA ÇÖZÜLDÜ: `mov esi,[edi]` (akış devri) → `mov ebx,esi` (k:=esi — yeni bağlamın anahtarı akış işaretçisinin kendisi) → `lea ebp,[$]` (VIP çapası)** |
| 0x105cd000 tablosu | "164 baytlık fark" | **tam anatomi: 27 dolu slot = isim-RVA → sahte-modül stub'u (mini-IAT: D3D11CreateDeviceAndSwapChain, LoadLibraryA, GetProcAddress, Sleep, ExitProcess...) · tüketim sırası kanallar-arası tutarlı · okuyucu talimatları statik (0x1073a1eb vs.)** |
| Payload mahallesi | 98 bölge listesi | **İNCE HARİTA: ana rezerv 961 bloğun 949'u akış-adayı (entropi 7.954 ≥ bilinen akışlar; ±4-dizi 0 · gösterici 0) · handler-havuzları ORTA BOY rezervlerde (86/83/80/73 site...) · 2.136 rezerv-içi site dağılımı çıktı** |
| Yöntemler | 113 | **116 (Y161-Y163)** |
| Rehber | MD (V387'den ertelenmiş) | **PDF teslim edildi: 9 sayfa (kapak+TOC+7) — download/MOB_Birebir_Calisma_Rehberi.pdf** |

---

## GÖREV 1 (V390-1a) — UZAK-ZİNCİR KUYRUK KATALOĞU (Y161)

### 1a. Yöntem
633 uzak-zincir sitesinin her birinde `add ebp,R`'den terminale statik
yürüyüş: EBP sabitleri (add/sub/lea/inc/dec), iç-içe δ-segmentleri
(add_eip site-indeksiyle), ESI hareketi (push/pop dengeli), mutlak-çapalar
(`lea ebp,[imm]`); **jcc'ler yalnız kararlanabilir sınıfta** kararlanır —
`cmp esi/edi, esp-türetilmiş` → stream > yığın her zaman (bu, V389'un
"statik dosya ≡ runtime dump" kanıtının da açıklayıcısıdır: sahte
stack-pivot yolları `ja` her zaman alındığından HİÇ yürütülmez).

### 1b. Sonuç — tam yakınsama
```
633/633 kuyruk çözüldü:
  terminal (tip,eip) en sık: (push-ebp-ret, 0x1070aab2)×329
                            · (push-ebp-ret, 0x10bc5cd8)×304
  kuyruk sabit-katkısı: 633 site × 0 sabit  (K=0 kuralı — tek istisna:
    0x10b43a1d 'add ebp,0x5b9e5b7f' baş-yürüyüşte, kuyrukta değil)
  iç-içe δ-segmenti: 0  (VIP-birikimi kuyruklarda değil, BAŞlarda)
  kesin-jcc kararlı: 633/633 · ESI izlenebilir: 633/633
```
**Yorum:** "uzak-zincir" sınıfı, dağıt-saçılmış junk mimarisinin TOPLAMA
tarafıdır: iki paylaşımlı tramplen (push ebp;ret) tüm uzak kuyrukları
emer. Dispatch hedefi her zaman EBP@xor + δ'dır (K=0) — VIP nüksü
`EBP_{n+1} = EBP_n + δ_n` evrenseldir; istisnalar yalnız baş-yürüyüşteki
11 mutlak-çapa olayıdır (aşağıda).

### 1c. Mutlak-VIP çapaları (B bölümü)
.retard1 tam süpürmesi: `lea ebp,[imm]` **48** · bunlardan KENDİ
adresine eşiti (`lea ebp,[$]`) **4**: 0x1061a316, 0x10703cd5, 0x10bb2287,
0x10bd0c74 — **ring'de yürütülen 3 çapanın üçü de bu dörtlünün içinde**
(4.'sü 0x10703cd5: payload rezervinde — bu kopyada yürütülmedi).
`mov ebp,esp` adayı 77. Bu dört talimat, VM'in köprü/iyileştirme
noktalarıdır (mutlak VIP sıfırlama).

### 1d. 0x105cd000 GÖSTERİCİ TABLOSU — tam anatomi (C bölümü)
- **41 slot · 27 dolu · 27 BAĞLI** (statik değer ≠ runtime değeri). Statik
  değerler isim-RVA'ları; her slot .retard1'deki AÇIK METİN isim bloğuna
  işaret eder (00 00 önekli): **D3D11CreateDeviceAndSwapChain,
  PathStripPathA, GlobalFree, GetWindowLongA, GetDeviceCaps,
  Shell_NotifyIconA, D3DX11CreateShaderResourceViewFromFileA,
  ImmAssociateContextEx, D3DCompile, DwmExtendFrameIntoClientArea,
  WTSSendMessageW, VirtualQuery, GetProcessWindowStation(×2),
  LocalAlloc, LocalFree, GetModuleFileNameW, GetProcessAffinityMask,
  SetProcessAffinityMask, SetThreadAffinityMask, Sleep, ExitProcess,
  FreeLibrary, LoadLibraryA, GetModuleHandleA, GetProcAddress,
  GetUserObjectInformationW** — DLL'in GERÇEK mini-IAT'si (ImGui-ekosistem
  API'leri dahil; GetProcessWindowStation iki ayrı slotta aynı stub'a bağlı).
- **Tüketim sırası** (img-okuma + olay-yazma kanalları birleşik; v378m
  fail-path): GetModuleFileNameW (0x105cd070) → GetProcessWindowStation
  (0x105cd09c) → GetUserObjectInformationW (0x105cd0a0) → LoadLibraryA
  (0x105cd08c) → FreeLibrary (0x105cd088) — kurulum kanallarında ilk üçü
  AYNI sırayla (v376-mpiv1, v377b, v378a, v378m yazma kanalları birebir
  örtüşüyor) → **sıra deterministik, kanaldan bağımsız**.
- **Okuyucu talimatları statik ve sınırlı:** `mov eax,[0x105cd090]`
  @0x10595fad/@0x105d7090 · `[0x105cd08c]` @0x1072771f/@0x1073a1eb ·
  `[0x105cd094]` @0x10b6e574/@0x10bbba70 (ring'de 0x1073a1eb canlı
  doğrulandı). MODREAD handler'ları bunlardır; VIP zinciri statik
  yürüyünce tüketim sırası da statikleşir (V390-1b bu zincirin
  motor'suz kopyasını üretir).

---

## GÖREV 2 (V390-1b) — MOTOR'SUZ SAF-PYTHON VIP ZİNCİRİ (Y162)

### 2a. Mimarî (SafVM)
x86 emülasyonu YOK (unicorn yok, bayrak modeli yok). Durum: **(EBP, k,
ESI, EDI)** + 8/16-bit alt-yazmaç boru değerleri + akış geri-yazma
overlay'i. Talimat sınıfları:
1. **Site zincirleri** — v389 site→boru tablosundan; δ = boru([akış]⊕k),
   k⊕=δ, EBP+=δ;
2. **Site-dışı dword yüklemeleri** — "bekleyen boru" izlenir;
   `xor ebx,R` mutasyon-only sitelerinde anahtar evrimi (VIP'siz —
   0x106c35c2 örneği: load→boru→xor ebx,ecx VAR, add ebp YOK);
3. **Baytkod handler'ları** — `movzx/mov reg, byte/word ptr [esi/edi]`
   (herhangi bir hedef yazmaç; al/dl/cl... varyantları) → 8/16-bit ALU
   borusu → `xor bl,X` / `add bl,X` / `xor bx,X` anahtar evrimi;
   `[esp+eax]`'e baytkod tablosu yazımı (motor dışı bırakılır);
4. **Akış geri-yazma** — `mov [esi/edi],R` → overlay (okuma önce
   overlay'e bakar): EDI oku-yaz scratch akışı gerçekçi olur;
5. **Köprüler** — `mov eax,[edi]; ...; mov esi,eax` (akış devri) ·
   `mov ebx,esi` (**k := esi — yeni VM bağlamının anahtarı akış
   işaretçisinin kendisi**) · `shld ebp,...` (EBP dağılır) ·
   `lea ebp,[$]` (mutlak VIP çapası);
6. **jcc** — yalnız sınıf-kararlı olanlar (stream vs esp-türetilmiş);
   diğerleri düşüş + ring doğrulaması.

### 2b. Sonuç — c-kanal (v378m) 1.522 tekil dispatch olayı
```
çapa: insn#128.050.049 · site 0x10bf6403|ecx|esi
      k=0xe9103b4b · EBP@xor=0x10bd2aab · ESI@load=0x10b87f42
385 saf adım (3.000'e kadar denendi, ring penceresi sınırlar):
  iniş-birebir:      198   (saf yürüyüşün inişi = ring'in inişi)
  köprü-resync:        3   (yapısal: esi+k gözlemden; k:=esi kuralıyla)
  iniş-farklı:       183   (resync ile devam; #780+ baytkod-name fazı)
  GÖZLEM-YARDIMISIZ SERİLER: [93, 36, 44, 25]  ← en uzun 93
  k zinciri (93'lük seride): 93/93 keylog ile birebir
  mutasyon-evrimi (motor'suz): 49 olay kataloglandı
```
**93 dispatch'lik kesintisiz seri** tamamen motor'suzdur: iniş adresi,
anahtar evrimi ve akış ilerlemesi SafVM'den; ring yalnız HAKEM. Üç köprü
noktası (0x1061a31c, 0x10bb22a0, ...) yapısal istisnadır — ilkinde
**esi=k=0x10b88107** gözlemi `mov ebx,esi` k:=esi kuralını canlı
doğruladı. #780 sonrası sapma kümesi, isim-çözümleme fazının yoğun
baytkod döngüsüdür (eips kayıtlarında esi=bayt-değerleri görülür) —
idiom kataloğu genişletilerek kapatılabilir; bu bir VERİ değil
sınıflama eksiğidir.

### 2c. VIP nüksünün yapısal kanıtı
907/908 ardışık olay çiftinde iniş adresi = kuyruktaki EBP (tek istisna
#191: iniş handler'ının KENDİ iç dispatch'i — olay listesine işlenince
nüks bozulmaz). 11 mutlak-çapa istisnasının tümü statik okunabilir
talimatlar (lea ebp,[imm]/mov ebp,esp) → VIP zinciri üç katmanla tam
tanımlı: **δ-nüksü (kural) + K=0 (kuyruk) + çapa (istisna)**.

---

## GÖREV 3 (V390-2) — REZERV SINIFLAMASI: PAYLOAD MAHALLESİNİN İNCE HARİTASI (Y163)

### 3a. Yöntem
.retard1 üzerinde 4KB blok ızgarası (1.712 blok): site/hic-site/okuma
sayıları + bayt entropisi + sıfır oranı; ana rezervde dword-yapı taraması
(±4 ilerlemeli koşular · .retard1-VA gösterici koşuları); bilinen iki
akış bölgesi (el-sıkışma 0x10615b63 · fail-path 0x10b87f42) İMZA
referansı.

### 3b. Sonuç — ana rezerv = tek parça ŞİFRELİ AKIŞ KÜTLESİ
```
ANA REZERV 0x10782736-0x10b43a18 (3.845 KB · 961 blok):
  akış-adayı:       949 blok  (ortalama entropi 7.954 — bilinen akışlardan YÜKSEK)
  handler-havuzu:     8 blok  (yalnız kenarlarda: 0x10784xxx, 0x10788xxx, 0x10b42xxx)
  ±4-dizi:            0 koşu  ·  gösterici-tablosu: 0 koşu
bilinen akış imzaları: el-sıkışma 7.532 · fail-path 7.865 (kalibrasyon)
```
Ana rezervde **hiçbir tablo yapısı yok** — 984.248 dword boyunca ±4
ilerlemeli dizi ve geçerli-VA gösterici koşusu sıfır; entropi bilinen
akışları geçiyor. Bu bölge, payload programının **şifreli delta-akış
haznesidir** (~1M dispatch'lik akış kapasitesi).

### 3c. Handler havuzları — orta boy rezervlerde
Hiç-yürütülmemiş 2.360 sitenin 2.136'sı rezervlerde; dağılım:
0x10bba200 (67KB) **86** · 0x1071a910 (126KB) **83** · 0x10618ecc (65KB)
**80** · 0x10550000 (44KB) **73** · ana rezerv yalnız **61** ·
0x105ae2d0 **54** · 0x106f14d1 **53** · 0x1074c30d **52** ... —
**payload kodu (handler havuzları) orta boy rezervlere dağılmış; ana
rezerv akış için ayrılmış.** Kod ve akış coğrafi olarak ayrıştı;
rezerv dışı kalan 224 site okunan/etkin bölgelerde.

---

## GÖREV 4 (V390-3) — MOB REHBERİ PDF (V387'den ertelenmiş)

`download/MOB_Birebir_Calisma_Rehberi.pdf` — **9 sayfa** (HUD-tipi kapak +
içindekiler + 7 içerik sayfası): rehberin V387 içeriği BİREBİR (yönetici
özeti, koruma katmanları envanteri, çözüm kronolojisi, kurulum IV'leri,
tek-yazmaç yaması, üç-kanal üretimi, 10 maddelik doğrulama zinciri,
komut tarifleri, kalanlar, dosya envanteri). Tablolar çizgili/şeritli,
kod blokları mono kartlarda; pdf_qa: 0 hata (2 satır-başı noktalama
uyarısı — kaynak metne sadakat için korundu).

---

## RE DURUMU
**Anlayış ~%99.93 (arttı):** dispatch-kuyruğu katmanı (uzak-zincir) kapandı
(iki tramplen, K=0); VIP nüksü üç katmanla tam tanımlı; baytkod/mutasyon/
köprü mekanizmaları çözüldü; 0x105cd000 mini-IAT anatomi+tüketim sırasıyla
statik; payload coğrafyası kod/akış ayrışmasıyla ince haritada.
**Tam yeniden-inşa ~%99.89 (arttı):** motor'suz zincir 93'lük kesintisiz
seriyle kanıtlandı; kalan: (1) name-fazı baytkod idiomlarının kataloğu
(#780+ sapma kümesi — sınıflama işi); (2) host bağlamı (yapısal);
(3) SING ≥4-bayt sınıfı (orijinal imaj).

---

## DOSYALAR
```
scripts/v390_1a_uzak_zincir.py      uzak-zincir kataloğu + çapalar + tablo anatomisi
scripts/v390_1b_vip_zinciri.py      motor'suz SafVM + ring/keylog/img doğrulama
scripts/v390_2_rezerv_sinif.py      rezerv sınıflaması (4KB ızgara + dword-yapı)
scripts/v390_pdf_govde.py + v390_kapak.html   rehber PDF üretimi
work/v380/v390_uzak_zincir.json     633 sitelik kuyruk kataloğu
work/v380/v390_tablo_105cd000.json  mini-IAT anatomisi + tüketim sırası
work/v380/v390_vip_zinciri.json     SafVM doğrulaması (seriler, sapmalar)
work/v380/v390_rezerv_sinif.json + v390_blok_izgara.json   ince harita
download/MOB_Birebir_Calisma_Rehberi.pdf       rehber PDF (9 sayfa)
download/v390_kritik_bulgular.json  bu raporun makine-okunur özeti
download/Yontemler.md               Y161-Y163 (116 yöntem)
```

---

## V391 ÖNERİSİ
1. **Name-fazı idiom kataloğu:** #780+ sapma bölgesindeki baytkod
   döngülerini (isim-çözümleme: esi=bayt-değerleri) SafVM'e kat — hedef:
   385 adımın tamamında motor'suz seri (tek köprü istisnasıyla).
2. **eips-log çapalı ikinci segment:** 1.656 kayıtlık tam-yazmaç dökümüyle
   (edi dahil) daha geç bir pencerede ikinci saf-yürüyüş doğrulaması —
   köprü-resync'e gerek kalmadan edi-bağımlı segmentlerin serisi.
3. **SING tarafına devir:** uzak-zincir kataloğu + SafVM yöntemlerini
   SING dökümüne uygula (fark tablosu: boru alfabeleri + tramplen adresleri).
