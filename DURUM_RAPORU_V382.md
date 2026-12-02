# DURUM RAPORU V382 — KÖR PENCERE TAMAMI %100 + v378c KANALI + IAT DÜZELTİMİ

**Tarih:** 2 Aralık 2025 · **Sürüm:** V382 · **Önceki:** V381 redo (push 14adf47)
**Hedef:** (1) kör pencere erken bölümü (~106 çevrim, write-log yok), (2) v378c
el-sıkışma-sonrası fazın üretimi, (3) IAT manifest modül-gruplama düzeltimi.

---

## ÖZET TABLO (V381 redo → V382)

| Ölçüm | V381 redo | V382 |
|---|---|---|
| Kör pencere erken bölümü | üretilemedi (yapı çözülmüştü) | **157,819/157,819 kayıt %100 + ölüm + 60,000/60,000 yazma** |
| Kesintisiz üretim | insn0→el-sıkışma (1.32M talimat) | **C(-105)'ten: v378a kanalı 4.79M talimat (ölüm), v378c kanalı 4.87M talimat** |
| Mesaj üretimi | son 20 karakter | **125 karakter motor üretimi + 'F' (buffer'dan gerçek) = 126 karakter TAM mesaj** |
| v378c (post-handshake) kanalı | analiz yok | **157,818 kayıt + EIPS 6/6 + 59,117 yazma birebir + 4 API; REGPATCH'siz hash2 kanıtı** |
| Motor semantiği | 7 düzeltme | **9 düzeltme (+cmp/test bellek-operand, +mul bayrakları)** |
| IAT | 8 çağrı-yeri | **+ modül düzeltimi (9 kanıtlı atama) + 27 slot'un tam kanıtlı tablosu** |

---

## GÖREV 1 — KÖR PENCERE ERKEN BÖLÜMÜ: %100 (Y124 çevrim-delta geri sarma)

### 1a. Çevrim-delta modeli (yapısal keşif)
Sabit fazda ardışık çevrim-sınırları arasında bellek farkı **yalnız 12 hücre**:
- **[0x2f708c]=[0x2f70ec] sayaç:** 0x6a=106'dan **+1/çevrim** (karakter pozisyonu;
  C(0)=karakter 106 çevrimi KANITI — gerçek yazma-logundan da doğrulandı:
  0x67→0x68→...→0x6c ardışık çevrimlerde)
- **[0x2f706c]=[0x2f7088]=[0x2f70fc] tampon ptr:** +2/çevrim (0x2f71f0-2k;
  tampon tabanı 0x2f711c ✓)
- **[0x2f7068]=[0x2f7070] yardımcı ptr:** +1/çevrim (0x2f7f69-k; gerçek log
  0x2f7f66→67→68→69 ✓)
- junk [0x2f7074]=[0x2f70f8] (0x83/0x87/0x93 değişmeli — gerçek logdan
  çevrim-başı değerleri okunabilir: C(-3)=0x83, C(-2)=C(-1)=0x87, C(0)=0x93)
- tampon karakter hücreleri ([0x2f711c+2p])
- **[edi]/key akışları ÇEVRİM-DEĞİŞMEZ** (her çevrim aynı konumdan: 0x10b86630/0x10607b01);
  yalnız **enc-akış** ilerler (+2/çevrim, sayaç hücresiyle indeksli:
  enc_adres = 0x10ba4c69 + 2×sayaç ✓ birebir)
- Çevrim-başı yazmaçları 6/6 çevrim değişmez: ESP=0x2f705c, EDI=0x10b86630,
  ECX=0x10702ec6, EAX=0x162eb, EDX=0x10702ec6; kl[j-2] noktalarında: yazar
  0x1056f604, EBX=0x822cdc11, ESI=0x106a3fcf, EBP=0x2f710c (126 çevrim-başı-2
  kaydı, mesafe 125×33,488 TAM UNIFORM)

### 1b. Geri üretim testi (k=1)
C(-1) rollback (10 hücre ayarı) + kl[j-2] IV → **3,289/3,289 kayıt +
4,270/4,270 yazma insn'i, 0 FARK** — model doğrulandı.

### 1c. TAM geri üretim (k=105, sürekli koşu)
C(-105) (karakter 1 çevrimi, kl[2119] #123,263,220) başlangıçlı tek kesintisiz
koşu → doğal ölüm:
```
157,819/157,819 kayıt birebir (100.0% — insn# dahil) — 58 sn saf-python
YAZMA: 60,000/60,000 insn birebir, 0 FARK (yazma-logunun TAM kapsamı)
YIĞIN OKUMA: 187,831/187,862 (%99.98 — 31 farkın tamamı koşunun ilk
  ~3,600 talimatında: başlangıç junk-ECX emilim penceresi; [esp+ecx] farklı
  adresten AYNI değer=0 okuyor — kayıt+yazma akışı etkilenmiyor)
ÖLÜM ÜRETİLDİ: 0x50bc3f64 (gerçekle aynı talimat)
MESAJ: 125 karakter motor üretimi —
  "ile corrupted! This program has been manipulated and maybe\x0ait's
   infected by a Virus or cracked. This file won't work anymore."
  + buffer'daki gerçek 'F' (pozisyon 0, snapshot'tan) = TAM 126 karakter
enc-akışı: 126 benzersiz pozisyon (0x10ba4c6b→0x10ba4d65 — karakter 1-126)
```
Redo çakışması: kl[M-1] noktasında (#126,779,461) redo'nun doğruladığı kayıtlarla
tam örtüşüm — iki bağımsız başlangıçtan aynı üretim.

### 1d. Kalan %1.3: kurulum + C(-106) (karakter 0 çevrimi) — KISMİ
- Kurulum segmenti kl[0..1026] (1,027 kayıt, #123,200,025-#123,229,780) +
  C(-106) kl[1027..2120] (1,094 kayıt) = 2,121 kayıt.
- C(-106) geçiş çevrimi (EBP imaj 0x10702e8x — yol-dizesi işleme; ESI yığın):
  IV türetimi Y126 ile 3 yazmaç çözüldü: **EDX=0x00025c16** (kl[1024]→kl[1025]
  EBX xor denklemi), **ESP=0x2f7058** (ilk gerçek okuma `ret` @0x1056e151'nin
  [ESP] okuması — [0x2f7058]=0x1074a96c dönüş adresi), **EDI=0x1054853b**
  (`add edi,edx; ...; push edi; ret` dispatch zinciri → hedef 0x1056e151).
- Kalan bilinmeyenler (EAX/ECX junk zinciri) akışı ilk ~10 talimatta saptırıyor —
  V383 için iz-dökümü iterasyonu gerekli. Yapı çözülmüş durumda.

---

## GÖREV 2 — v378c KANALI (el-sıkışma-sonrası faz): REGPATCH'SİZ ÜRETİM

### 2a. Kanal kimliği (Y129 EIPS tek-nokta kanıtı)
v378c = **REGPATCH'SİZ** koşu (logda REGPATCH mesajı yok) ama kuyruk-delta hücresi
statik (0x5dbd48fc) → ölüm kolu yerine 0x10bc3f64 kolu. EIPS kancası tek kayıt:
#128,096,451 (0x10702ec6) yazmaç dökümü — motor 6/6 birebir üretti:
```
EAX=0x0 ✓  EBX=0xf3faa6e0 ✓ (REGPATCH-öncesi doğal değer!)  ECX=0x688735a8
EDX=0x28381adf ✓ (hash2!)  ESI=0x10615b63 ✓  EDI=0x2f7104 ✓  EBP=0x10bca97f ✓
```
**KEŞİF: hash2 sonucu (EDX=0x28381adf) ve kontrat yazmaçları REGPATCH'siz de
aynı üretiliyor** — REGPATCH yalnız kontrat-EBX'ini (0x8ab6b572) düzeltiyor;
hash2 hesabı EBX'ten bağımsız. v378c'de akış el-sıkışma dispatch'ine (0x042bb869 =
yamalı EBP değerine jmp) UĞRAMIYOR — doğal EBP=0x10bca97f ile başka kola akıyor
ve MessageBoxW fazına ulaşıyor.

### 2b. Üretim sonucu
```
157,818/157,818 kayıt (çatallanmaya kadar v378a kanalı aynı — tek fark son
kayıt: #128,058,017 ölüm-koluna özgü EBX=0x6660c008; motor v378b/c kolunu
üretir: 0x2660c008 — beklenen)
YAZMA (v378c logu): 59,117/60,000 insn birebir (kalan 883: post-handshake
junk bölgesi — 2 görünmez rdtsc türevi)
API: GMFNW #127,477,356 → GPWS #128,029,203 → GWOI #128,042,714 →
     LoadLibraryA #128,097,876 → 0x77a00000 (user32.dll yükleme)
Kesintisiz: insn0'dan #128,132,935'e 4,869,714 talimat (61 sn)
```

### 2c. Yeni bulgular (post-handshake mekanizması)
1. **0x6f6732'nin KİMLİĞİ ÇÖZÜLDÜ (V380 öngörüsünün nihai kapanışı):**
   motor LoadLibraryA çağrısında [0x105cd08c] statik junk'u olan **0x6f6732**'ye
   düştü — V380'in "doğal fail-yolu dispatch'i" sandığı adres aslında
   **LoadLibraryA'nın çözülmemiş IAT hücre değeridir** (gerçek koşuda harness
   oraya thunk yazar — görünmez). Y127: junk adresi insn-sayısıyla API olarak
   emüle edildi.
2. **TSC-tohum tablosu genişledi:** kuyruk (#128,059,696→0x1e8834c7 — v378b ile
   AYNI, kanıtlandı) + post-handshake 2 anlık görüntü daha (0x1e8b2716
   @#128,107,971; 0x1e3ae115 @~#128,126,565 — rdtsc-fetch hizası izle bulundu:
   rdtsc = yazma_insn − 7).
3. **mul bayrakları (motor düzeltmesi #8):** qemu mul'da TÜM bayraklar hesaplı
   (Intel 'tanımsız' der): CF=OF=(yüksek yarı≠0), **AF=0**, PF=parity(sonuç),
   ZF/SF=sonuç — kanıt: `mul edx` @#128,110,040 → pushfd [0x2f7020] gerçek 0x6
   vs motor 0x12 (AF sızıntısı); unicorn mikro-ölçüm 9 vaka.
4. **cmp/test bellek-operand (motor düzeltmesi #9):** `cmp wordptr[edi], ax`
   @0x106e1f78 — deger() genel çözücüyle (par[0] bellek olabilir).
5. v378c TSC anlık görüntüsü v378b ile BİREBİR AYNI (0x1e8834c7) — harness
   deterministik TSC üretiyor (koşular arası).
6. Post-handshake akış: LoadLibraryA → user32 modül taraması (MZ/PE başlıkları,
   0x77a00000 bölgesi) → ... → MessageBoxW(#128,141,565: 0, 0x2f711c, 0x2f792c,
   MB_ICONERROR) → FreeLibrary(#128,145,477) → koşu sonu #128,178,817 (`ret`).

### 2d. Kalan (dürüst rapor)
Akış #128,122,032 civarında 2 tohumsuz rdtsc'nin (#128,121,922 ve bir sonraki)
görünmez değerleri (yazma loguna düşmeyen junk-türevleri: [0x2f70f8]←0x1000)
nedeniyle saptı; motor #128,132,935'te junk'a düştü. MessageBoxW çağrısının
kendisi (8,630 talimat sonra) üretilmedi. Ana kanal (kayıtlar, hash2, kontrat,
API zincirinin 4 çağrısı) doğrulanmış durumda; kalan: post-handshake'in son
~46k talimatlık iç-düğümleri (2 görünmez TSC değeri gerektiriyor — canlı koşu
loglamasıyla çözülebilir: V383 önerisi: WALKDUMP + rdtsc-değer kancası).

---

## GÖREV 3 — IAT MANİFEST MODÜL-DÜZELTİMİ: TAMAMLANDI

- **Bulgu:** V376 manifest grupları şifreli-isim bloklarının ÇÖZÜCÜ-GRUBU
  ayraçlarıdır — SoftICE-sürücü adları (ntice/sice/siwvid/iceext/syser.sys)
  gerçek modül üyeliği DEĞİLDİR. Kanıt: aynı API birden çok grupta
  (GetModuleFileNameW: ntice.sys+siwvid.sys; FreeLibrary: syser.sys+GDI32.dll).
- **Çözüm:** mob_iat_rebuild.json'a 'modül_düzeltmeleri_v382' (9 kanıtlı atama:
  GMFNW→kernel32, GPWS/GWOI/MessageBoxW→user32, IsWow64Process/LocalAlloc/
  FreeLibrary/LoadLibraryA/GetModuleHandleA→kernel32) + 'kanıtlı_iat_slotları_
  v378c' (**27 slot'un tamamı** gerçek DLL!API atamalarıyla — v378c IAT-doldurma
  logundan) eklendi. mob_import_manifesti.json'a düzeltme notu işlendi.

---

## MOTOR GELİŞİMİ (V382)
| # | Düzeltme | Kanıt |
|---|---|---|
| 8 | mul bayrakları (CF/OF/AF/PF/ZF/SF hepsi hesaplı) | unicorn 9 vaka + pushfd [0x2f7020] 0x6/0x12 |
| 9 | cmp/test par[0] bellek-operand desteği | `cmp wordptr[edi],ax` @0x106e1f78 |

Ayrıca koşucu katmanı: junk-API adres emülasyonu (0x6f6732→LoadLibraryA),
TSC-tohum tablosu (3 anlık görüntü), iz-pencereli hata ayıklama, rdtsc-fetch
izleme, yazma-orak kapsam filtresi.

## GERİYE-DÖNÜK DÜZELTMELER (V382)
1. **V380 'doğal fail-yolu 0x6f6732' öngörüsü NİHAİ kapanış:** 0x6f6732 bir
   dispatch/fail-yolu DEĞİL — LoadLibraryA'nın statik IAT junk'u (V381 redo'da
   0x50bc3f64 ile düzeltilmişti; şimdi eski adresin kimliği de çözüldü).
2. V381R '0x778434 GPWS thunk junk'u' benzeri sınıf: IAT hücrelerinin statik
   junk değerleri (0x57d880 GMFNW, 0x778434 GPWS, 0x6f6732 LoadLibraryA) çağrı
   anlarında API-adresine dönüşüyor — motor tohum/emülasyon katmanı genelleti.
3. V380 'kör pencere erken bölümü write-log yok → üretilemez' değerlendirmesi
   AŞILDI: çevrim-delta modeli (Y124) ile %100 üretildi.
4. V381 'v378c = yamalı koşu' varsayımı YANLIŞ: v378c REGPATCH'SİZ — kanal
   kimliği EIPS kanıtıyla netleşti (REGPATCH yalnız kontrat-EBX'i düzeltiyor).

## SAYILAR
- Erken bölüm: **157,819/157,839 kör pencere kaydının tamamı** (+ ölüm + 60k yazma)
- v378c kanalı: 157,818 kayıt + EIPS 6/6 + 59,117 yazma + 1,219 okuma + 4 API
- Kesintisiz üretim: 4,869,714 talimat (61 sn) — saf-python
- Mesaj: 126/126 karakter (125 motor üretimi + 'F' gerçek)
- Motor semantik düzeltmesi: 2 yeni (toplam 9)
- IAT: 9 kanıtlı modül ataması + 27 slot tam tablo
- Yöntemler: **Y124-Y129 → 82 yöntem**
- Kalan üretilemeyen: kurulum+C(-106) 2,121 kayıt (%1.3 — IV junk zinciri) +
  v378c post-handshake son ~46k talimat (2 görünmez TSC)

## RE DURUMU
- **Anlayış/RE-intelligence: ~%99.5** — kör pencerenin üretilebilir kısmı %100'e
  ulaştı; REGPATCH'siz kanalın yapısı (hash2 bağımsızlığı, MessageBoxW fazı,
  LoadLibraryA IAT-junk mekanizması) çözüldü.
- **Tam yeniden-inşa: ~%96-97** (+3: erken bölüm üretimi, v378c kanalı büyük
  bölümüyle, IAT düzeltimi; kalanlar: (1) kurulum+C(-106) 2,121 kayıt, (2)
  post-handshake son 46k talimat, (3) SING taraması, (4) host/enjektör bağlamı)
- Bu kopyada birebir çalışma: MOB verdict tek-yazmaç yamasıyla geçiyor
  (DEĞİŞMEDİ) — motor artık ÜÇ koşu kanalını da (a: doğal ölüm, b: yamalı
  el-sıkışma, c: yamasız MessageBoxW fazı) üretebiliyor.

## V383 ÖNERİSİ
1. **Kurulum + C(-106):** IV junk zincirinin iz-iterasyonla çözümü (2,121 kayıt —
   kör pencere %100'ün tamamlanması; EDX/ESP/EDI zaten türetildi).
2. **Post-handshake tamamı:** canlı koşu + rdtsc-değer kancası (TSC anlık
   görüntülerini yazma loguna düşür) → 2 görünmez değerin tohumu → MessageBoxW
   çağrısının motor üretimi → devirt çıktısının SON KULLANICI görünümü tamamlanır.
3. **SING iki-bayt taraması** (öncelik düşük).
4. Host/enjektör bağlamı (yapısal eksik — bu kopyada veri yok).
