# DURUM RAPORU V401 — SEGMENT TABLOSU KESİNLEŞTİ · KARIŞIM CEBİRİ ÇÖZÜLDÜ · ZEHİR DOĞUM FORMÜLÜ BİREBİR · İÇERİK-YAMASI YAPISAL SINIRI

**Tarih:** 5 Aralık 2026 · **Önceki:** V400 (anahtarlı-CRC masalının çöküşü + SING özet-paraleli + özet→kapı değer-akışı + mesaj tablosu)
**Hedef (kullanıcı talimatı):** (1) tam-koşu .retard1 img-ring → kesin segment listesi + kapsam-deliği
haritası; (2) her segmentin düz CRC32'si ↔ E-tablosu (Y70'un "hiçbiri eşleşmiyor" bulgusunun düz-CRC32
ile yeniden-testi) → Δk=0x8a231d78'nin kaynağı ("kaynağın kaynağı"); (3) içerik-farkı/verdict-geçiş
deneyi (süpürme-öncesi bayt yaması); (4) SING'in kendi değer-akışı (EIPS'li koşu) — **kullanıcı
vurgusu: "singularity'nin kendi değer akışını ölç + gereken her şeyi yap"**.

---

## ÖZET

Beş koşu (v401a/b/c/e/f — toplam ~55 dk saf x86) + statik dalgalar. Turun üç başlığı:

**(A) KESİN SEGMENT TABLOSU (Görev 1 — kapandı):** MOB **197 segment / 7.011.961 bayt** —
makine-CRC'leri **197/197 PAKETLİ dosya baytlarıyla birebir** (seg137'deki tek uyuşmazlık analiz
hatasıydı: PE-başlık segmenti UNPACKED'in değişmiş bölüm-tablosuyla değil paketli baytlarla
hesaplanmalı). SING **191 segment** (202 mağaza = 191 CRC + 10 durum-yazma(0xbf20f499) + 1 tohum)
— **190/191** doğrulandı (seg0 = mağaza-aralığı artefaktı). Kapsam-delik haritası: **1.859 bayt
hiç süpürülmedi** (MOB): PE-başlık 392 (segment-araları + [0x290,0x400) + PE-checksum @0xd8 delikleri)
· .retard1 1.467 (153 küme: 4-bayt segment-tanımlayıcı boşlukları + **IAT deliği TAM 168 bayt
[0x105cd000,0x105cd0a8) — 27 tembel-IAT slotunun TAMAMINI kapsıyor**; V400'ün "159 bayt" değeri
düzeltildi; emülatörün shim yazmaları deliğin içinde → **IAT zehir kaynağı DEĞİL**). Süpürme
VIP-anahtarı süpürme boyunca SABİT: **MOB 0xef340745 · SING 0x2175a4ab** (197/197 ve 191/191
mağazada tekil).

**(B) KARIŞIM CEBİRİ ÇÖZÜLDÜ — ANAHTAR SEGMENT-CRC'DEN DEĞİL SLOT-YÜRÜYÜŞÜNDEN (Görev 2 —
kapandı + Y70 düzeltmesi):** v401c nedensellik sondası (seg137'ye 4-bayt yama): makine-CRC
**öngörüyle birebir** değişti (0x9f90bc71→0x3ed66be8), diğer 196 CRC değişmedi, **FİNAL ANAHTAR
DEĞİŞMEDİ (0xf3faa6e0)** → **segment CRC'leri verdict anahtarına GİRMİYOR** — Y70'in "segment
hash'leri doğrudan rolling-key'e karışıyor" hükmü DÜZELTİLDİ. E-tablolarının yeniden-testi:
**E-tablo-1 = TAB[σ]^K3** (K3=0xd3406c50; σ = 4'lü-blok permütasyonu, tek bloklar +2 blok kayar;
60 giriş prefiks), **E-tablo-2 = TAB[τ]^K2** (84 giriş prefiks) — **özel-CRC tabloları, beklenen-hash
tablosu DEĞİL** (197 gerçek CRC ile ham/^K/~/−E eşleşmesi şans-dışı 0). Çekim deltaları canlı
doğrulandı: E[0..4] sıralı, delta=E+H = [+2604,+4,+8,−2070,−2070] (V376 tur-1 birebir).
**Zehir doğum formülü TAM ÇÖZÜLDÜ (v401e filtresiz halka + v399b talimat-halkası + keylog
üçlüsüyle):** faz-A = inen VIP-çözme zinciri [0x10615faf→0x10615b67]; son 9 adım =
**slot-yürüyüşü** [0x10615b7e→0x10615b67]:

```
#128,066,623  movzx ecx, byte [esi]        ← [0x10615b6b] = 0x27 (dosya baytı)
              xor cl,bl; rol 1; inc; not; dec; rol 1; xor bl,cl   ← bl: d4→f8 (keylog BİREBİR)
#128,066,641  lea esi,[esi−4]               ← 0x10615b6b → 0x10615b67
#128,066,645  mov eax,[esi]                 ← [0x10615b67] = 0x33bfb47d (statik dword)
              xor eax,ebx; rol eax,2; not;dec;not (= +1)
              → eax = 0x00514218  (V377'nin X değeri BİREBİR!)
#128,066,654  xor ebx,eax                   ← ZEHİR DOĞUMU: 0xf3abe4f8 ⊕ 0x00514218 = 0xf3faa6e0 ✓
```

**"Kaynağın kaynağı" = [0x10615b67] = 0x33bfb47d** — anahtar-takımı slot zinciri
[0x10615b52-0x10615b82] + ön-çözme zincirinin son halkası. V377-Y77'nin "291-iterasyonlu döngü =
son karıştırıcı" ataması DÜZELTİLDİ: 291-döngü (#128,114,914-#128,120,719) **verdict-SONRASI
fail-yolu temizliği**; gerçek son karıştırıcı = slot-yürüyüşü (verdict-öncesi).

**(C) İÇERİK = DOSYA KANITLANDI + İÇERİK-YAMASI YAPISAL SINIRI (Görev 3 — kapandı):**
İçerik-farkı testi (3 tam-imaj anlık-dökümü): **imaj tüm koşu boyunca HİÇ değişmiyor** — süpürme-öncesi
bellek ↔ paketli dosya: **CRC kapsamında 0 farklı bayt**; 6 HG kapısı (2,1M 64-bit talimat) imaja hiç
yazmıyor (RETARD_YAZ boş). Verdict-geçiş deneyi (v401f): [0x10615b67] = 0x1137732f yaması
(@#128M — süpürme-sonrası/yürüyüş-öncesi zamanlama: süpürme orijinali okur → akış değişmez):
**anahtar tarafı MÜKEMMEL ÇALIŞTI** — EIPS kanıtı: eax=0x8a725f60 (hesaplanan değer BİREBİR) →
**EBX = 0x79d9bb98 = TASARIM ANAHTARI**; ANCAK aynı eax **VIP imlecini de ilerletiyor**
(`add ebp,eax; push ebp; ret` → +2,3GB) → FETCH-UNMAPPED 0x9addc6c7 @#128,066,659.
**Slot değeri ANAHTAR + İMLEÇ çifte görevi taşıyor → içerik-düzeyinde anahtar zorlaması YAPISAL
OLARAK İMKÂNSIZ** — kapı tasarımdan zırhlı: anahtar ve akış aynı değerden türetiliyor. Geçiş yalnız
yazmaç-düzeyinde mümkün (V378-b'nin REGPATCH Δk kanıtı — OK-yolu sonrasında host el-sıkışması
yapısal tavanı).

**(D) SING DEĞER-AKIŞI (Görev 4 — kullanıcı önceliği):** 191 segment + tüm CRC'ler (190/191) +
sabit süpürme anahtarı 0x2175a4ab + hücre 0x2f78f0 ölçüldü — MOB-deseninin TAM izdüşümü (init=0,
~final, düz CRC32, segment-başına hücre üzerine-yazımı). SING'in çalışma-zamanı yazmaları (42.138 B)
TAMAMI süpürme kapsamı dışında (.UzA1 tembel-IAT shim 120 B + PE-başlık sayfası çizik-alanı
1.058 B + imaj-sonu 40 KB). **Verdict cmp'si BULUNAMADI (dürüst sınır):** aile-C formülü
(R=~rol1((w^k)−0x4b994f98)) + tüm-imaj hizasız w-havuzu (6,9M tekil) + adres-işaret filtresi → 0
güçlü aday; zehir-k de belirlenemedi (verdict penceresinde EBX çizik-yazmaç — geri-sayım 5..0);
SING'in fail yolu MOB'tan farklı karşılaştırma desenine sahip olabilir (v398c'nin "son-40-cmp çöp"
bulgusuyla tutarlı).

---

## GÖREV 1 (V401-1) — KESİN SEGMENT TABLOSU + DELİK HARİTASI

### 1a. Yöntem: mağaza-aralığı kümelemesi + EIPS çapraz-doğrulama

img-ring (V373_IMGSZ=1 — yalnız bayt-okumaları; S-kutusu dword'ları ve durum-okumaları dışlanır):
MOB **7.188.185** kayıt (#90-#128.178.741). Segmentler iki bağımsız yoldan türetildi: (i)
ardışık-adres koşu kümelemesi, (ii) **mağaza-aralığı kümelemesi** (iki segment-mağazası arasındaki
okumalar = bir segmentin baytları — SING'de kesin yöntem; durum-mağazaları 0xbf20f499 ve süpürme-öncesi
tohum-mağazası ayıklandı). EIPS çaprazı: MOB 0x10b51143 (kafa: eax=başlangıç, edx=uzunluk) ×197 +
0x106141e9 (mağaza: ecx=CRC, ebp=hücre) ×197 — V377 arşivindeki 197'lik listeyle birebir.

### 1b. MOB kesin tablo

| Ölçüm | Değer |
|---|---|
| segment sayısı | **197** (uzunluk min/ort/maks: 1 / 35.593 / 3.910.883) |
| süpürülen bayt | **7.011.961** |
| makine-CRC ↔ paketli dosya | **197/197** (seg137 = [0x10000120,0x10000290) bölüm-tablosu segmenti — UNPACKED başlıkla hesap HATASIYDI; paketliyle 0x9f90bc71 ✓) |
| hücre | 0x2f7b58 (197/197) · segment-başı yazmaçlar sabit: EBX=0xef340745, EDX=0, ESI=0x1070008f, EDI=0x106f10dc |
| EAX (mağaza anı) | segment-bitiş adresi (baş+uzunluk) — kafa kaydıyla tutarlılık 197/197 |

### 1c. Kapsam-delik haritası (bayt-düzeyi kesin)

- **PE-başlık (392 bayt):** [0x1000001c-0x10000023) 8B · [0xb4) 4B · **[0xd8) 4B = PE-checksum** ·
  [0x118) 8B — segment-araları; **[0x10000290, 0x10000400) 368 B hiç süpürülmedi** (bölüm-tablosu
  kuyruğu + ham başlık dolgusu).
- **.retard1 (1.467 bayt, 153 küme):** çoğunluk **4-bayt boşluklar** (segment tanımlayıcıları —
  iş-listesi segmentler-arasına gömülü) + 52-bayt boşluk @0x1056f431 + **IAT deliği
  [0x105cd000, 0x105cd0a8) = 168 bayt** + iki 4-bayt delik (0x105cc8ec, 0x105ccf1d).
- **IAT deliği ayrıntısı:** 27 tembel-IAT slotu [0x105cd000-0x105cd0a4) + 4 bayt pay —
  paketleyicinin hariç-listesi TAM; emülatör _fill_iat shim yazmaları (107 B fark) deliğin İÇİNDE
  → CRC'ye hiçbir etkisi yok.
- **.reloc (1.484 B) + .rsrc (233 B): 0 delik** — tam süpürüldü.

### 1d. SING kesin tablo

191 segment; 202 mağaza = 191 CRC-mağazası + **10 durum-mağazası (eax=0xbf20f499 — 1-bayt
segmentlerin CRC sabiti)** + **1 tohum-mağazası (#536,159, süpürme-başlangıcından ÖNCE —
eax=0x535dbb99 başlangıç değeri)**. 190/191 statik doğrulandı (seg0 aralığı süpürme-başı
stray'ları içeriyor — analiz artefaktı, makine anomalisı değil). Hücre **0x2f78f0**; süpürme
anahtarı **0x2175a4ab sabit**.

---

## GÖREV 2 (V401-2) — E-TABLOSU YENİDEN-TEST + KARIŞIM CEBİRİ + Δk KAYNAĞI

### 2a. E-tabloları = özel-CRC tabloları (beklenen-hash tablosu DEĞİL)

Y70'un bulgusu düz-CRC32 ile yeniden-test edildi: 197 GERÇEK segment CRC'si (makine-doğrulamalı)
↔ E-tablo-1/2 girişleri (ham, ^K3, ^K2, ~, −E): **şans-dışı eşleşme 0**. Yapı çözüldü:
E-tablo-1 @0x106cf710: **E[i] = TAB[σ(i)] ^ K3**, σ = [0,1,2,3, 12-15, 8-11, 20-23, 16-19, 28-31,
24-27, 36-39, 32-35, …] — 4'lü-blok permütasyonu (tek indeksli bloklar +2 blok kayar), ilk 60
giriş; K3 = E[0] = 0xd3406c50. E-tablo-2 @0x106d1ee0: E[i] = TAB[τ(i)] ^ K2, τ başka blok
permütasyonu, 84 giriş. **İkisi de V400'ün 227+207'lik CRC^K envanterinin üyesi — kullanım-yeri
gömülü özel tablolar.** Çekim mekanizması canlı doğrulandı: tur-1'de E[0..4] sırayla çekildi,
delta = E+H: [+2604, +4, +8, −2070, −2070] — örn. 0xd3406c50 + 0x2cbf9ddc = 2604 ✓ (V376 tur-1
birebir; E+H==0 "PASS" modeli altında hepsi FAIL — deltalar ±çiftler: tur-2'de −2604).

### 2b. Nedensellik sondası: segment-CRC → anahtar YOK (Y70 düzeltmesi)

v401c: .text başlığının nitelik dword'ü yamalandı ([0x1000019c] 0x60000020→0x58647261, 4 bayt).
Sonuç: (i) seg137 makine-CRC **öngörülen değere birebir** değişti (statik hesap 0x3ed66be8 = makine
0x3ed66be8); (ii) diğer 196 CRC değişmedi; (iii) verdict zinciri değeri **0xf3faa6e0 — DEĞİŞMEDİ**;
(iv) akış 2,7M talimat kısaldı (verdict #125,393,130; MessageBoxW #125,437,275) — nitelik alanını
okuyan bölüm-yürüyüşü kodu farklı davrandı ama anahtar aynı. **Hüküm: segment CRC'leri verdict
anahtarına girmiyor.** + sabit-EBX kanıtı (197 mağazada 0xef340745) → **Y70'in "segment hash'leri
doğrudan rolling-key'e karışıyor" modeli DÜZELTİLDİ: bütünlük bilgisi anahtara süpürme-CRC'leri
üzerinden DEĞIL, doğrudan içerik-okumalı VIP-çözme zinciri üzerinden giriyor.**

### 2c. Zehir doğum formülü (tam talimat-düzeyi çözüm)

Bkz. ÖZET (B). Üç bağımsız kanal üçlüde buluştu: talimat-halkası (v399b — v401e'de ring kapalıydı,
determinizm sayesinde geçerli), keylog (bl d4→f8 ✓), EIPS (doğum anı [0x10615b67] okuması tek).
Ara değer eşleşmesi çapraz-kanıt: **eax=0x00514218 = V377-Y77'nin "X=0x00514218" gözlemi** — 24
tur önce yakalanan ama açıklanamayan değer artık formülün orta halkası. Formül:
**zehir = EBX_yürüyüş ⊕ (rol2([0x10615b67] ⊕ EBX_yürüyüş) + 1)**.

### 2d. "Kaynağın kaynağı" — son durum

Δk=0x8a231d78 = zehir(0xf3faa6e0) ⊕ tasarım(0x79d9bb98). Anahtarın içerik-girdileri:
**anahtar-takımı slot zinciri [0x10615b52-0x10615b82]** (12 dword + w-slot @0x10615b63) ve
**ön-çözme zinciri [0x10615faf→0x10615b67]** — tamamı statik dosya baytları. Tasarım-taban
çizgisi (hangi baytlar "çatlak") E-tablolarından ÇIKMAZ (özel-CRC tabloları); slot değerleri
dosya-bazlı (SING'de MOB slot değerlerinin HİÇBİRİ yok — aile-paylaşımlı değil). **Ancak
v401f (aşağıda) yapısal sınırı kanıtladı: içerik-düzeyinde atıf deneysi de aynı bağlaşım yüzünden
akışı bozuyor — atıf sorusu "nerede çatlak" değil "hangi evrende tasarım" düzeyine yükseldi.**

---

## GÖREV 3 (V401-3) — İÇERİK-FARKI + VERDICT-GEÇİŞ DENEYİ

### 3a. İçerik-farkı testi: imaj = dosya (üç anlık-döküm)

İMGDUMPFULL (yeni kanal — [BASE, BASE+0xC03000) sayfa-sayfa): #500.000 (süpürme-öncesi),
#123.180.000 (kapı-sonrası), #127.900.000 (karıştırma-öncesi). **Üç döküm birbirinin VE dosyanın
aynısı** — 6 HG kapısı (2,1M 64-bit talimat) imaja tek bayt yazmıyor; RETARD_YAZ kanalı boş
(32-bit + 64-bit yazma kancaları). Süpürme-öncesi fark: CRC kapsamında **0 bayt**; CRC-dışı 107 B
(IAT slotları — deliğin içinde) + imaj-sonu dolgu. SING'de 42.138 B çalışma-zamanı yazması
TAMAMI süpürme kapsamı dışında. **V400'ün "süpürme girdisi statik dosya" hükmü tam-imaj
düzeyine yükseltildi; V383'ün "retard1 runtime inşası" izi MOB için geçersiz (inşa yok —
.retar d1 paketli=unpacked ham verisi zaten yerinde).**

### 3b. Verdict-geçiş deneyi (v401f): anahtar mükemmel, imleç savruldu — ÇİFTE GÖREV

Yama: [0x10615b67] = 0x1137732f @insn 128.000.000 (zamanlama tasarıımı: süpürme-bitiş
#120.489.888'den SONRA → 197 CRC orijinal kalır → akış değişmez; yürüyüş-okuma #128,066,646'dan
ÖNCE). Hesap: eax_hedef = 0xf3abe4f8 ⊕ 0x79d9bb98 = 0x8a725f60 → gereken slot =
ror2(0x8a725f5f) ⊕ 0xf3abe4f8 = **0x1137732f**. Sonuç (EIPS kanıtlı):

```
#128,066,654  0x106abd42: eax=0x8a725f60  ebx=0xf3abe4f8  esi=0x10615b67   ← ÖNGÖRÜ BİREBİR
              (xor ebx,eax → EBX = 0x79d9bb98 = TASARIM ANAHTARI ✓)
#128,066,655  add ebp, eax                ← AYNI eax VIP imlecini ilerletir: +0x8a725f60
#128,066,656  jmp/push ebp/ret            ← imleç 0x9addc6c7'ye savruldu
#128,066,659  FETCH-UNMAPPED — çöküş (MessageBoxW HİÇ tetiklenmedi)
```

**Hüküm: slot değeri çifte görev taşıyor — (1) anahtara XOR, (2) VIP imlecine ADD.** İçerik-yaması
anahtarı tasarım değerine zorlarken imleci +2,3GB savuruyor → içerik-düzeyi geçiş YAPISAL OLARAK
imkânsız. Kapı, anahtar ile akışı AYNI değerden türeterek zırhlanmış. Doğal geçiş yalnız
yazmaç-düzeyinde: V378-b'nin REGPATCH'i (EBX ^= Δk @doğum-sonrası, imleç doğal ilerledikten sonra)
verdict'i geçiyordu — OK-yolu sonra host/enjektör el-sıkışmasında çöküyor (V378'ün yapısal tavanı;
DLL-tek-başına emülasyonda bölüm deşifresi bu yoldan açılmıyor).

---

## GÖREV 4 (V401-4) — SING'İN KENDİ DEĞER-AKIŞI

- **Segment/CRC katmanı TAMAM:** 191 segment, 190/191 makine-doğrulama, hücre 0x2f78f0, sabit
  süpürme anahtarı 0x2175a4ab — MOB-deseninin izdüşümü (aile paraleli üçüncü kez: makine=düz
  CRC32, init=0, ~final, hücre üzerine-yazımı).
- **Anahtar kaderi:** keylog [131M, 141.32M] — süpürme-sonrası EBX sürekli evrilir; fail-yolunda
  EBX çizik-yazmaç olur (geri-sayım 5→0 @#141,307,749-774, yazıcı 0x1070ddb4) → zehir-k_sing
  bu kanaldan çıkmadı.
- **Verdict cmp avı (NEGATİF-KANIT):** cmp-günlüğü [139,7M, 141,31M] (202.377 kayıt, tam yazmaç
  anlık-görüntüleri) üzerinde aile-formülü testi — her cmp × her yazmaç-çifti (R, k) için
  w = (ror1(~R)+0x4b994f98)^k → tüm-imaj hizasız w-havuzunda (6.921.904 tekil) ara + adres-işaret
  filtresi ([reg]=w) + Δk_sing=Δk_MOB aile testi: **0 güçlü aday** (259 ham hit = şans-gürültüsü).
  SING'in verdict'i cmp-imm deseni değil (sub/test/bellek-karşılaştırma ya da akış-içi sentinel
  olabilir — v398c'nin "NtRaiseHardError öncesi son 40 cmp çöp" bulgusuyla tutarlı).
- **SING içerik-farkı:** 42.138 B runtime yazma — .UzA1 (tembel-IAT, 120 B shim) + PE-başlık
  sayfası çizik-alanı (1.058 B) + imaj-sonu (40 KB) — **süpürme kapsamıyla kesişim 0**.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V400 | V401 |
|---|---|---|
| segment tablosu | zaman-boşluklu kestirim (~197) | **KESİN: 197 (MOB, 197/197 makine-doğrulama) + 191 (SING, 190/191); bayt-düzeyi delik haritası** |
| kapsam-delikleri | "IAT 159 B" | **168 B [0x105cd000,0x105cd0a8) — 27 slotun tamamı; toplam 1.859 B delik haritası** |
| özet→anahtar | "karışım dolaylı (VM çözme-zinciri)" | **FORMÜL: zehir = EBX⊕(rol2(slot⊕EBX)+1); doğum talimat-düzeyinde çözüldü; X=0x00514218 açıklandı** |
| segment-CRC ↔ anahtar | (açık soru) | **GİRMİYOR (v401c sondası — Y70 düzeltildi); anahtar = slot-yürüyüşü + ön-çözme zinciri** |
| E-tablosu | envanter üyesi | **özel-CRC tablosu (TAB[σ]^K); beklenen-hash tablosu olmadığı kanıtlandı; çekim deltaları canlı** |
| içerik-farkı | "0 sayfa yazma" | **3 tam-imaj dökümü: imaj hiç değişmiyor; kapılar imaja yazmıyor; süpürme girdisi = dosya (bayt-düzeyi)** |
| verdict-geçiş | REGPATCH geçiyor (V378) | **içerik-yaması YAPISAL İMKÂNSIZ (anahtar/imleç çifte-görev); kapı tasarımdan zırhlı** |
| SING değer-akışı | "~%95 — ölçülmedi" | **191 segment + CRC'ler + anahtar 0x2175a4ab ölçüldü; verdict deseni bulunamadı (dürüst sınır)** |
| 291-döngü | (V377: "son karıştırıcı") | **verdict-SONRASI temizlik — Y77 düzeltildi; son karıştırıcı = slot-yürüyüşü** |

**Anlayış payı:** MOB **~%99,98** (kalan: tasarım-taban çizgisi — hangi baytlar "çatlak"
sorusu, E-tablosu çözülemeyen özel-CRC olduğundan ve içerik-yaması bağlaşım yüzünden kapalı;
mekanizma TAM kapalı) · SING **~%96** (segment+anahtar kapandı; verdict zinciri + zehir-k açık).

---

## TESLİMATLAR

- `DURUM_RAPORU_V401.md` (bu dosya) · `v401_kritik_bulgular.json`
- Emülatür kanalları (v373_diff.py, geriye-uyumlu): **V373_IMGSZ** (img-ring boyut-filtresi —
  süpürme bayt-okumalarını S-kutusu dword'larından ayırır) · **V373_IMGDUMPFULL** (tam-imaj
  sayfa-sayfa anlık-döküm) · V373_PATCH3/4 (4 dword'a kadar yama)
- Betikler: v401_0_segment_crc · v401_0b_sing_verdict_statik · v401_0c_sing_zehir ·
  v401_0d_sing_anahtar_yolu · v401_1_etable_test · v401_1b_eips_analiz · v401_1c_supurme_dizi ·
  v401_1d_mob_crc197_final · v401_2_karisim_test · v401_3_icerik_farki · v401_4_sing_analiz ·
  v401_4b_sing_verdict_filtre · v401_4c/4d/4e_sing_segment · v401_4f_sing_genis_tarama ·
  v401_json_yaz · koşular: v401_kosu_a/b/c/e/f.sh
- Çıktılar: work/v378 → v401a/c/e/f (EIPS · img_okuma.npz 7,19M kayıt · imgfull×3 · keylog ·
  img2 · retard_oku) · work/v379 → v401b (EIPS 203 · keylog 232K · cmp_log 202K · img_okuma.npz ·
  imgfull×2) · work/v380 → v401_segment_crc197 · v401_mob_segment_crc197_final ·
  v401_segment_delik_harita · v401_sing_segment_kesin · v401_sing_deger_akisi ·
  v401_sing_verdict_hitler
- `Yontemler.md` → **Y205-Y209** eklendi · `TotalGuided.md` → V401 bölümü

---

## SIRADAKİ ADIMLAR (V402 ÖNERİSİ)

1. **Slot-yürüyüşünün tam transfer cebiri:** 9 adımın her birinin (anahtar-XOR, imleç-ADD)
   katkısı çözülür → hangi tek-slot yaması İKİSİNİ de korur? (Bağlaşım tek istisna: imleç hedefi
  VIP bağlı-listesinde geçerli bir handler'a düşüyorsa akış sürer — "geçerli hedef" kısıtı
   tasarım-slot adaylarını daraltabilir.)
2. **Ön-çözme zinciri [0x10615faf→0x10615b67] tam çözümleme:** ~60 adımın her okuması + eax
   değeri → anahtar evriminin tam simülasyonu (0xf3abe4f8'e giden yol formülleştirilir) →
   tasarım-taban çizgisi türetilebilir mi?
3. **SING verdict deseni:** cmp-DIŞI tarama (sub/test + bellek-karşılaştırma + akış-içi
   sentinel) + fail-yolunda anahtarın taşındığı yazmaç/bellek izi (0x1070ddb4 geri-sayımının
   kaynağı) → zehir-k_sing + Δk_sing ↔ Δk_MOB aile testi.
4. **REGPATCH@doğum-sonrası + OK-yolu izleme:** V378'in el-sıkışma tavanına kadar ilk 100K
   talimatın kanallı koşusu — host'a devir anının karakteri (hangi API/değer bekleniyor?).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
