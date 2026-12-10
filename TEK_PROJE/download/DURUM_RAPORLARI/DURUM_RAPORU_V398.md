# DURUM RAPORU V398 — TOHUM/P KÖKENİ KAPANDI + VMP394 İKİ-YARIM HARİTASI + MOB REZERV TERS PROFİLİ + BAŞARI-YOLU YOKLAMASI

**Tarih:** 4 Aralık 2026 · **Önceki:** V397 (anahtar-evrim formülü + 0x10aa erken-dizisi + VMP394 motoru + rezerv-ikiz ayrıştırması)
**Hedef (kullanıcı talimatı):** (1) K[0] tohumu + P=0xDE21E1E9 kökeni — iz penceresini
#135.4M öncesine genişlet + Y181 ters-çapa çaprazlaması; (2) VMP394 tablo-sonrası 14,6 MB
bölgesinin ada haritası — 0x7178fc zincirinden sağlık-filtreli BFS, kod adaları envanteri +
şifreli baytkod bölgeleri, tüketim talimatının adalarda aranması; (3) MOB'un 3.845 KB
rezervinin Y191 sınanması — kod-bulaşması düzeltmesi (tek-çiftlik mimarisinde tüketilmiş
bölge sorunu); (4) başarı-yolu simülasyonu — 0x10aa kapısını ZF-force ile zorla-geçirt →
.UzA0 ikiz çiftliği + 308 KB rezervin ilk yürütülmesi → δ-üretiminin değer-düzeyi ölçümü.

---

## ÖZET

Dört görev tamamlandı. **(1) TOHUM + P KÖKENİ TAM KAPANDI (V398'in başlığı):** iz
penceresini genişletmek GEREKMEDİ — mevcut v397t izinde tohum üretim zinciri bulundu:
`shld eax,edx,cl` @0x10571757 çevrim başına 1 kez, **EAX=EDX=0x343c3dc2 = İSİM-KDF
SEED'İ** (her seferinde!), CL=çevrim+1 → `shld(SEED,SEED,n) = ROL(SEED,n)`. Tohum:
K[0]=NOT((ROL(SEED,1)&0xFFFF)+1). **KAPALI FORM: K[j] = NOT((ROL(SEED,j+1)&0xFFFF)+(j+1))**
— 125/125 birebir; **P = NOT(ror(bitrev(SEED),1)) = 0xDE21E1E9 BİREBİR TÜRETİLDİ** (P
bağımsız sabit değil!); b_j = NOT(SEED bit(30-j)) 124/124. **AİLE TESTİ: MOB'un
(enc,char) çiftleri kendi SEED'i 0x37a93a62 ile 20/20 üretildi** — mesaj şifresi aile
algortiması, anahtar çizelgesi = isim-KDF SEED'inin rotasyonu. **(2) VMP394 tablo-sonrası
14,6 MB = İKİ YARIM** (Y192 kalibre katografisi): ilk ~6,5-7 MB **şifreli akış/veri**
(KOD %1-6, ŞİFRELİ %22-39) + son ~7,5 MB **MUTASYON KOD ÇİFTLİĞİ** (KOD %76-80 · 964
ada · 8,09 MB · 1.578 doğrulanmış giriş) — V397-3'ün "sanallaştırılmış baytkod/şifreli
akış" tek-blok tanımı düzeltildi: SING .UzA2 çiftlik mimarisinin x64 büyük kardeşi.
Tablo RVA'ları adalara da düşmüyor (0 ada-isabeti; 42 'diğer' RVA'dan 41'i imajın
dışında — sentetik-grid kanıtı güçlendi). Tüketim talimatı adalarda da YOK (bütün-kalıp
0 — dürüst sınır sürüyor). **(3) MOB REZERVİ TERS PROFİL:** Y191 ikiz testi **0 eşleşme**
(tek-çiftlik mimarisi içerik-düzeyinde doğrulandı — ikiz kopya yok); site-merkezli kod
ayak-izi ölçümüyle (Y194) ana rezerv 3.845 KB'nin **%99,4'ü GERÇEK AKIŞ** (3.824 KB) —
kod-bulaşması yalnız %0,6 (21 KB / 61 site). SING'in %91 kod profiline KARŞIT: ailenin
gerçek bekleyen-akış rezervleri **SING 308 KB ↔ MOB 3.824 KB** (12×). **(4) BAŞARI-YOLU
YOKLAMASI ÜÇ KOŞUYLA KAPANDI:** v398c (cmp-günlükçü, doğal akış birebir deterministik) —
çağrı öncesi yapısal karşılaştırma YOK (son 40 cmp çöp-obfuscation; tek yapısal koşul
poll-döngüsünde: `cmp byte [edi+0x20000],0` @0x1000029d); v398z (geniş ZFPF+ZFLO
#139.7-141.32M) — **12 pushfd-zorlamada savrulma** (#139.707.612, doğaldan 1,6M erken):
VM bayrak-yuvaları taşıyıcı akış, "kapı biti" tek-bit olarak YOK, .UzA0'a **0 okuma**;
v398y (dar ZFLO, yalnız çağrı-öncesi+poll) — **dar ZFLO bile savrulma** (#141.306.362,
çağrıdan 1.423 talimat önce): son-faz "çöp" cmp'leri de bayrak besliyor (V392'nin
"sonuç-kullanılmıyor" bulgusu sentinel-cmp'e özeldi). **Hüküm: başarı-yolu ancak orijinal
(çatlak-öncesi) .UzA0 baytlarıyla girilebilir — yanlış özet → yanlış anahtar →
çözülemeyen faz. Bu kopyada yapısal sınır, şimdi ÜÇ bağımsız çalışma-zamanı deneyiyle
kanıtlandı.** Yöntem kataloğu **Y195'e** ulaştı (Y192-Y195 eklendi).

---

## GÖREV 1 (V398-1) — K[0] TOHUMU + P KÖKENİ: TAM KAPANIŞ + AİLE FORMÜLÜ

### 1a. shld makinesi (izden, pencere genişletmesi GEREKMEDİ)

`mov dx,[edi]` @0x10aa0a1e sabit 0x751d yüklüyor (çevrim parametresi — tohum değil).
Tohum üretimi #135.512-135.516M arasında, mevcut v397t izinde:

```
#135.512.122  [0x2f6e98] = SEED                    (shld kaynak-sözcüğü)
#135.512.128  shld(SEED, SEED, 1) = 0x68787b84     @0x10571757 (EAX=EDX=SEED, CL=1)
#135.513.215  add: 0x68787b84 + sayaç(1) = 0x68787b85  @0x10bc3a8e ([edi]+[edi+4])
#135.515-516  0x7b85 → üç yuvaya sahneleme (0x2f6e8c/8e/90)
#135.516.193  mov dx,[edi] @0x105644f2 · not dx @0x1059f1bb · not cx @0x106068c7
              · or dx,cx @0x10bb1287 (De Morgan) · K[0]=0x847a @0x10bb128a
```

**shld @0x10571757 izde 29 kez**: EAX=EDX=**0x343c3dc2** (her seferinde — iz
penceresinin tamamında sabit), CL=0,1,2,3,... (çevrim+1), çevrim aralığı TAM 33.934
(T-çevrimi) → `shld(S,S,n) = ROL(S,n)`: **32-bit SEED dönüşü çevrim başına 1 adım.**

### 1b. Kapalı form + P türetimi + b_j

| Bileşen | İfade | Doğrulama |
|---|---|---|
| anahtar çizelgesi | **K[j] = NOT((ROL(SEED,j+1)&0xFFFF) + (j+1))** | **125/125** birebir (SING K dizisi) |
| şifre | pt[m+1] = XNOR(ct[m], K[m]) | (V397'den) 124/124 ileri-üretim |
| P'nin kimliği | **P = NOT(ror(bitrev(SEED),1)) = 0xDE21E1E9** | **BİREBİR** — P bağımsız sabit DEĞİL |
| b_j | b_j = NOT(SEED bit (30-j mod 32)) | 124/124 |
| V396 hipotezi | "32-bit boru zincirinin 16-bit görünümü" | somut kimlik = **isim-KDF SEED'i** |

### 1c. AİLE TESTİ — MOB 20/20 (V381-1k enc/char çiftleri + MOB SEED)

MOB'un çözülmüş 20 (enc,char) çifti (" won't work anymore." — aynı mesaj şablonunun
kuyruğu), ofset taraması: **gecikme=0, j0=105 → 20/20 birebir**. Hizalama: enc[0]=ct[105],
char[0]=pt[106] — SING konvansiyonuyla ÖZDEŞ. **Aile şifresi:**
`pt[m+1] = XNOR(ct[m], NOT((ROL(SEED_aile, m+1)&0xFFFF)+(m+1)))` — SING SEED=0x343c3dc2
(125/125), MOB SEED=0x37a93a62 (20/20). SEED'ler imajlarda statik sabit (her ikisi 5 kez).

### 1d. Y181 çaprazlaması

P (0xDE21E1E9) ve SEED, δ-edi-zinciri verisinde YOK (v395_sing_delta_edi_zincir.json) —
δ-boru zinciri ayrı anahtar (k-zinciri EBX) kullanıyor; köprü shld GİRİŞİNDEDİR: SEED
doğrudan mesaj-anahtar makinesine akar. V398 önerisindeki "tohum ↔ δ-boru zinciri / isim-KDF
köprüsü" sorusu yanıtı: **köprü = SEED'in kendisi; δ-hattı bu köprüden geçmiyor.**

**Hüküm:** V397'nin iki açık sabiti de isim-KDF SEED'inin fonksiyonları olarak KAPANDI.
Mesaj şifresi artık aile çapında TEK parametreli (SEED) kapalı formül — üç boru hattı
(isim-KDF, mesaj şifresi, b-seçici) tek sabitte birleşti.

---

## GÖREV 2 (V398-2) — VMP394 TABLO-SONRASI 14,6 MB: İKİ-YARIM COĞRAFYA

### 2a. Y192 kalibre pencere-sağlık katografisi

Kalibrasyon referansları (ölçülmüş): motor kütüphanesi (gerçek kod) 122-218 insn/KB ·
sağlık %82-88 · ort-uz 4-5 · ent 6,6-6,9; şifreli-veri kontrolleri 1-24 insn/KB · ent
7,69-7,79; bilinen ada 0x7178fc karışık. Sınıflar: KOD = ≥80 insn/512B ∧ sağlık ≥%70 ∧
ort-uz ≥3,0 ∧ ent ≤7,35; ŞİFRELİ = ent ≥7,55 ∧ <60 insn; GEÇİŞ = kalan.

| Ölçüm | Sonuç |
|---|---|
| pencere (512B/256 ilerleme) | 60.269 · KOD %41,9 · ŞİFRELİ %15,9 · GEÇİŞ %42,1 |
| KOD pencerelerinde çağrı yoğunluğu | ort 2,9 call/pencere (veri olsaydı ~0) |
| ada envanteri | **964 ada · 8.093.440 bayt (%52,5 bölge)** |
| boyut dağılımı | ≥64KB: 25 · 16-64KB: 132 · 4-16KB: 109 · 1-4KB: 144 · <1KB: 554 |
| en büyük ada | 0x9a4ac2-0x9d4ac2 (196.608 bayt) |
| doğrulanmış giriş noktası | **1.578** (674/964 adada) |

### 2b. İki-yarım yapısı (MB-bant profili)

| Bant | KOD | ŞİFRELİ | GEÇİŞ |
|---|---|---|---|
| +0..+6 MB | %1-6 | %22-39 | %60-76 |
| **+7..+14 MB** | **%76-80** | **~%0** | ~%21 |

**Bölge = şifreli akış yarımı (0x239fc2-0x939fc2, ~6,5-7 MB) + mutasyon kod çiftliği
yarımı (0x939fc2-0x10f0e00, ~7,5 MB).** GEÇİŞ alt-sınıfları: 22.917 veri-benzeri ·
1.934 sınır · 500 kod-benzeri (yoğun mutasyon). V397-3'ün "sanallaştırılmış
baytkod/şifreli akış" tek-blok tanımı DÜZELTİLDİ — mutasyon kod çiftliği, SING .UzA2
çiftliğinin x64 büyük kardeşi (aile mimarisi üçüncü örnekte: imza → coğrafya → bayt-içerik
→ şimdi ölçek).

### 2c. 0x7178fc zinciri + tüketim talimatı avı

0x7178fc: `push rcx;push rbp;push rsi;push rdi; call 0x630984; call 0x45f405; ...` — çok
çağrılı bağlayıcı; 0x630984: `pushfq; add [rsp+8],0x1adc9b; push r15; movabs rbp,...;
call 0x6be635` — mutasyon handler gövdesi (VM bayrak-kaydı + sabit-karıştırma). BFS
doğrusal-tarama hizalama sınırı nedeniyle 24 talimat (zincir elle doğrulandı — gerçek
çiftlik girişi). **Tüketim talimatı adalarda da YOK**: bütün-kalıp (mov r,[r]; mov
r16,[r+4]; add r,6) 0; +6 ilerleme adayları 93 (junk-mutasyon içinde — örnek 0xeb7c3f
`add r10,6` komşuluğu çöp); word[r+4] 165; imul-6 30. Dürüst sınır sürüyor: tüketim
bağlam-göstericileriyle (C++ vektör yürüyüşü) veya sanallaştırılmış kodda.

### 2d. Tablo RVA'ları — sentetik-grid kanıtı güçlendi

1.563 tekil RVA: 1.521 → .text, **0 → .qWo adaları**, 42 'diğer' — 41'i imajın TAMAMEN
dışında (örn. 0x4166dbf7, 0x1024648d). Tablo hesaplanmış hedef akışı — adalara da
işaret etmiyor.

---

## GÖREV 3 (V398-3) — MOB REZERVİNİN Y191 SINAMASI: TERS PROFİL

### 3a. Y194: sayfa-sayaç ↔ bayt-harita ikilisi

MOB .retard1 4KB sayfa-sayaçları: TÜM sayfalar dokunulmuş. img-kanalı (v378m, 400K kayıt,
#118,5-128,2M penceresi — v389 ile aynı kaynak) bayt-düzeyi: **%2,37 okunmuş** — iki
ölçüm çelişmez: fail-yolu working-set'i sayfalara yayılıyor, baytların %97,6'sı hiç
okunmuyor. Ana rezerv 0x10782736-0x10b43a18 (3.845 KB) bayt-düzeyinde gerçek
hiç-okunmayan bölge.

### 3b. Y191 ikiz testi: 0 eşleşme

Rezerv blokları (okunmamış ≥%95 ∧ ent>7.5: 1.546 blok / 6.184 KB) ↔ tüketilmiş bloklar
(okunmuş ≥%20 ∧ ent>7.5: 62 blok / 248 KB): **32-mer çapraz-eşleşme 0** — MOB'da ikiz
çiftlik KOPYASI yok (tek-çiftlik mimarisi içerik-düzeyinde doğrulandı). SING'deki
292.550 eşleşmenin yokluğu anlamlı: karşılaştırma küçüldüğünden değil, kopya olmadığından.

### 3c. Site-merkezli kod ayak-izi (kalibrasyonlu)

Yürütülen siteler (462): ort sağlıklı-koşu 389 bayt (kod profili). Hiç-yürütülmemiş
siteler (2.360): 2.303'ü sağlıklı-çevreli → retard1 genelinde **865 KB** kod ayak-izi
(çiftlik makinesinin yürütülmemiş kısmı). **ANA rezerv içinde yalnız 61 site / 21 KB
kod (%0,6) → 3.845 KB'nin %99,4'ü GERÇEK AKIŞ (3.824 KB).**

| | SING (V397-4) | MOB (V398-3) |
|---|---|---|
| "rezerv" sayısı | 3.028 KB | 3.845 KB |
| kod-bulaşması | **%91** (2.772 KB ikiz çiftlik kodu) | **%0,6** (21 KB) |
| gerçek akış-rezervi | 308 KB / 21 bölge | **3.824 KB** (ana) — 91 bölge toplam |
| mimari | ikiz-çiftlik (.UzA0+.UzA2) | tek-çiftlik |

**V396-3'ün "benzer ölçek" karşılaştırması çözüldü:** ailenin gerçek bekleyen-akış
rezervleri SING 308 KB ↔ MOB 3.824 KB (12×) — MOB tam-donanımlı kopya (521 isim, tam
faz makinesi), SING tembel-kilitli kopya. Kapasite: 3.824 KB ≈ ~7.123 site potansiyeli
(yürütülen 462'ye karşılık). Yan bulgu: **.retard0 (4 MB) img kanalında 0 okuma** —
çalışma-zamanında hiç dokunulmamış (gelecek çalışma notu).

---

## GÖREV 4 (V398-4) — BAŞARI-YOLU SİMÜLASYONU: ÜÇ DENEYLE YAPISAL SINIR

### 4a. RUN C (v398c — cmp-günlükçü, doğal akış)

Bütçe 145,5M · 577 sn · crash #141.315.897 **birebir** (v396a/v397t determinizmi) ·
keylog 43.539 (#140M+) · cmp-log 42.740 (#141.0-141.316M). **NtRaiseHardError çağrısı
(#141.307.785) öncesi son 40 cmp/test: TAMAMI çöp-obfuscation** (cmp bh,bh · test di,cx
· cmp bx,0x45ef...) — yapısal "özet↔beklenen" karşılaştırması YOK. Son aday `test
ebx,ebx` @0x10aad2e9 (#141.307.744, ebx=6 — çağrıdan 41 talimat önce). Çağrı sonrası
tek yapısal koşul: **poll-döngüsü `cmp byte [edi+0x20000],0` @0x1000029d** (edi=0x15900000
→ 0x15920000 bayrağı hep 0 — "asla gerçekleşmeyen koşul", V392).

### 4b. RUN Z (v398z — geniş ZF-force: ZFPF+ZFLO #139.7-141.32M)

**Savrulma #139.707.612** (531 sn; doğal sonlanmadan 1.608.285 talimat erken) —
FETCH-UNMAPPED 0x0f3b6785. Zorlama günlüğü: yalnız **12 pushfd ZF-zorlaması** görüldü
(#139.700.093-139.701.360 arası) → pencere başlangıcından ~7,6K talimat sonra kontrol
kaybı. **.UzA0 img-okuma: 0** (tek kayıt #48.031 erken-init, 0x101deec0). Mesaj olayı
YOK (akış mesaj-fazı sonuna hiç ulaşamadı).

### 4c. RUN Y (v398y — dar ZFLO #141.30-141.32M, ZFPF yok)

Yalnız çağrı-öncesi çöp cmp'ler + poll koşulu hedefli (penceredeki tüm cmp/test atlama
+ ZF=1; VM bayrak-yuvalarına dokunulmadı). **Sonuç: savrulma #141.306.362** (529,5 sn;
FETCH-UNMAPPED 0x327d285c) — doğal NtRaiseHardError çağrısından (#141.307.785) **1.423
talimat ÖNCE** kontrol kaybı; mesaj olayı yok. → Çağrı-öncesi "çöp" cmp'ler de bayrak
besliyor: sonuçları pushfd üzerinden VM dispatch'ine akıyor (V392'nin "sonuç kullanılmıyor"
bulgusu sentinel-cmp içindi; son-faz cmp'leri TAŞIYICI). Poll koşuluna hiç ulaşılamadı.

### 4d. Sentez — yamalanabilirlik sınırı ÜÇ deneyle kapatıldı

1. **Karar-yoklama (v398c):** kapı kararı yerel cmp'de değil — hash-as-key tasarımı
   (V392 modeli çalışma-zamanında cmp-coğrafyasıyla doğrulandı).
2. **Pertürbasyon-duyarlılığı (v398z + v398y):** VM bayrak-yuvaları VE son-faz cmp'leri
   TAŞIYICI akış — geniş zorlama 12 pushfd'de, dar zorlama çağrıdan 1.423 talimat önce
   savrulmaya yol açıyor; "kapı biti" tek-bit olarak YOK; karar çözülen talimat
   akışının kendisi.
3. **Etkisizlik yok (v398y):** dar ZFLO bile savrulmaya yol açtı (#141.306.362 —
   çağrıdan 1.423 talimat önce): son-faz "çöp" cmp'leri de bayrak besliyor — V392'nin
   "sonuç kullanılmıyor" bulgusu yalnız sentinel-cmp için geçerliymiş; son-faz
   cmp'leri TAŞIYICI.

**Hüküm:** başarı-yolu ancak ORİJİNAL (çatlak-öncesi) .UzA0 baytlarıyla girilebilir —
yanlış özet → yanlış anahtar → çözülemeyen faz. .UzA0 ikiz çiftliği + 308 KB rezerv bu
kopyada bayrak-manipülasyonuyla erişilemez (0 okuma). "Rezerv = başarı-yolunun bekleyen
akışı" hipotezi korunuyor ama tüketimi bu kopyada gözlemlenemez — yapısal sınır.

---

## SİSTEM DURUMU GÜNCELLEMESİ

| Kanal | V397 | V398 |
|---|---|---|
| mesaj şifresi | formül + 124/124 (K[0], P serbest sabitler) | **KAPALI FORM + AİLE: K[j]=NOT((ROL(SEED,j+1)&0xFFFF)+(j+1)) · MOB 20/20 · P=SEED türevi** |
| VMP394 tablo-sonrası | "sanallaştırılmış baytkod/şifreli akış" | **İKİ YARIM: 6,5 MB şifreli + 7,5 MB mutasyon-kod çiftliği (964 ada, 1.578 giriş)** |
| MOB rezervi | 3.845 KB (sınanmamış) | **%99,4 gerçek akış (3.824 KB) — SING ters profili; aile rezervleri 308 KB ↔ 3.824 KB** |
| başarı-yolu | hipotez (ZF-force önerisi) | **ÜÇ deneyle yapısal sınır: kapı biti yok · bayraklar taşıyıcı (geniş+dAR ZF da savrulma) · .UzA0 0 okuma** |
| aile mimarisi | ikiz-çiftlik 3 kanıt | **+ ölçek-üçlüsü: SING ikiz / MOB tek / VMP394 x64 büyük çiftlik** |

---

## TESLİMATLAR

- `DURUM_RAPORU_V398.md` (bu dosya) · `v398_kritik_bulgular.json`
- Betikler: `v398_1_tohum_kokeni.py` · `v398_2_ada_harita.py` · `v398_2b_ek.py` ·
  `v398_3_mob_y191.py` · `v398_4_basari_yolu.py` · koşu betikleri `v398_kosu_c.sh` ·
  `v398_kosu_z.sh` · `v398_kosu_y.sh`
- Çıktılar: `work/v380/` → `v398_tohum_kokeni.json` · `v398_vmp394_ada_harita.json` ·
  `v398_mob_rezerv_y191.json` · `v398_basari_yolu.json`; `work/v379/` → v398c (cmp-log
  42.740 · keylog 43.539) + v398z (ZF-force savrulma kaydı) + v398y (dar ZFLO)
- `Yontemler.md` → **Y192-Y195** eklendi (katalog Y195'e ulaştı)

---

## SIRADAKİ ADIMLAR (V399 ÖNERİSİ)

1. **VMP394 mutasyon-kod çiftliğinin iç yapısı:** 964 adanın 1.578 girişinden
   sağlık-hizalı (mid-block yeniden-hizalama) sistemik çözümleme — handler-gövde
   şablonlarının sınıflaması; SING/MOB handler imzalarıyla aile-örtüşmesi (x64↔x86
   karşılıkları). 0x7178fc→0x630984→0x6be635 zincirinin elle-derinleştirilmesi.
2. **MOB .retard0 (4 MB hiç-dokunulmamış):** içerik profili + Y191 karşı-sınaması —
   ana rezervin (3.824 KB) ötesinde ikinci bir bekleyen-akış katmanı mı? Statik
   şifreli-akış yapısı (SING şablonu gibi statik çözümleme yolları).
3. **MOB'un 3.824 KB rezervinin tüketim-fazları:** hangi fazlar (isim-KDF · el-sıkışma ·
   fail-yolu dışı) hangi rezerv bölgesini okur — v378 koşu kanallarının faz-pencereli
   yeniden koşusu (rezerv↔faz eşleşme tablosu).
4. **SING şablon-taraması 0x10ae1b4a çevresinin yapısal haritası:** şifreli şablonun
   dosya-içi komşuluğu (0x10ae1000 sayfası) — 126 u16'lık bloğun öncesi/sonrası ne var
   (diğer mesajlar? faz-parametreleri?) — statik tarama, koşu gerekmez.
