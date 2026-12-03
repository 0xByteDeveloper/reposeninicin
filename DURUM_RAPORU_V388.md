# DURUM RAPORU V388 — V387 BAĞIMSIZ SAĞLAMASI (TAM DOĞRULAMA) + MİNİ-HOST EL-SIKIŞMA SİMÜLASYONU (PROTOKOL TAM KARAKTERİZE)

**Tarih:** 3 Aralık 2025 · **Sürüm:** V388 · **Önceki:** V387
**Hedef (kullanıcı önerisi):** (x1) V387 turunun yeniden sağlaması — hata bul,
bir şey çöz; (x2) mobware DLL'de neler gizliydi/çözüldü özeti; (x3) V388-1
mini-host el-sıkışma simülasyonu — 0x042bb869'ya sayfa eşleyip sürücüyle
kalan ~516 ismin tembel çözümlenmesini canlı izleme.

---

## ÖZET TABLO (V387 → V388)

| Ölçüm | V387 | V388 |
|---|---|---|
| V387 img-kanıtı | 175,452/175,452 (v387_3) | **BAĞIMSIZ yeniden: 175,452/175,452** · 0-yazma 3 kaynaktan · değer-doldurma 399,767+233 bayt-düzeyi · ring monotonik · determinizm 5/5+5/5 |
| V387 SING üç-bayt | 464↔454, 20/20 uçtan-uca | **AYNA-MITM 464↔464 · TÜM 464 uçtan-uca (keyed+düz) · ETAB 6/6 doğrudan** — hüküm DEĞİŞMEDİ |
| Bulunan hata | — | **2 kozmetik** (profil δ=0: kirici 13,104→13,014; kapsam etiketi 60=olay/30=ayrık talimat) + **2 harness hatası düzeltildi** (mem_invalid ÖLÜ KOD; aday VIP filtresi) |
| El-sıkışma protokolü | sözleşme + ret-deney (V379) | **MEKANİZMA TAM ÇÖZÜLDÜ**: δ=boru([ESI]⊕k) yeniden üretildi (boru-içi verdict sabiti!) · 43 canlı senaryo · 4 hipotez sınıfı elendi |
| .text payload kodu | bilinmiyordu | **TÜM kanallarda SIFIR** (anti-dump bölüm düzeyi) — native payload yok |
| Kalan ~516 tembel isim | 'yalnız host çağrılarıyla' (V379 varsayımı) | **YAPISAL KİLİT KANITLANDI**: dönüşsüz + zincir-devamsız + tek-giriş-yetersiz + native-yok → payload ayrı VM programı, giriş yalnız host'ta |
| Yöntemler | 107 | **110 (Y155-Y157)** |

---

## GÖREV 0 (x1) — V387 BAĞIMSIZ SAĞLAMASI: TAM DOĞRULANDI + 4 HATA BULUNDU

### 0a. İmaj-okuma kanalı (v388_0a_img_saglama.py — yeni algoritma, S1-S6)
- **S1** sıralı-iki-işaretçili birleştirme (defaultdict değil): **175,452/175,452
  birebir · yalnız-motor 0 · yalnız-canlı 0 · içerik-farkı 0** ✓
- **S2** 0-yazma değişmezliği (lazy-değerin temeli) ÜÇ kaynaktan: sayfa
  sayaçları 0 sayfa · son_yazma 200k kayıtta 0 imaj-yazması · olay_yazma 0 ✓
- **S3** değer-doldurma doğrulaması: img_okuma değerleri koşu-sonu bellekle
  (runtime dump) bayt-düzeyinde — döküm-içi 399,767 kayıtta **0 uyuşmazlık**;
  döküm-dışı 233 kayıt (.rsrc — dump 0xC00000'de kesik) motor-birebir kanalıyla
  kanıtlı. **Yeni mikro-bulgu:** canlı ring'in IV-öncesi kesiminde 233 adet
  .rsrc okuması var (motor penceresi tamamen .retard1 — çelişki yok).
- **S4** ring bütünlüğü: 400,000 kayıt · uçlar birebir · insn monotonik ✓
- **S5** boyut dağılımı iki tarafta aynı (4:113,464 · 1:60,200 · 2:1,788) ✓
- **S6** determinizm v378m↔v378l 5/5 + v378m↔v378m-run1 5/5 (yeniden) ✓

### 0b. SING üç-bayt (v388_0b_sing_saglama.py — ayna yöntem, A-G)
- **A** kapalı-form altı sayı da birebir yeniden ✓
- **B** kapsam etiketi ÇÖZÜLDÜ: '60 talimat' = 60 yürütme-OLAYI; ayrık talimat
  30, kaplı bayt 90 (V386'nın '30 talimat' ile tutarlı — etiket hatasıydı)
- **C** profil δ=0 HATASI: v387_2'nin kat=['kirici']*256 dizisinde indeks-0
  (δ=0) hiç güncellenmiyor ama toplam 256 girişin hepsi sayılıyordu → kirici
  13,104 içinde 90 hayalet δ=0 var; **düzeltilmiş: kirici 13,014** (toplam
  22,950 = 90×255). Sınıflama ve beklentiler δ∈[1,255] kullandığından hüküm
  etkilenmiyor. Betik düzeltildi (v387_2_sing_ucbayt.py).
- **D** ETAB doğrudan doğrulama: 6 (p,δ) örneği — yamalı bölgenin TAM CRC'si
  MODEL_FINAL⊕Etab ile birebir (yayılım matematiği uçtan uca) ✓
- **E** AYNA-MITM ((j,k)+i, dict-tabanlı): **464 ↔ 464** ✓
- **F** TÜM vuruşlar uçtan-uca: **464/464 keyed VE 464/464 düz-CRC = sentinel**
  (V387 yalnız ilk 20'yi doğrulamıştı)
- **G** süzgeç beklentileri + ara-durum beklentileri yeniden — tutarlı ✓

### 0c. Sağlamada bulunan harness hataları (bulundu + düzeltildi)
1. **mem_invalid ÖLÜ KOD (V378'den beri):** `h._on_mem_invalid = mem_invalid`
   ataması kancayı DEĞİŞTİRMİYOR (unicorn hook_add bağlı-metodu yakalar) —
   v373_diff'in IAT-TEMBEL FETCH yolu hiç tetiklenmemişti. Düzeltme:
   hook_del + hook_add. (Hiçbir önceki sonuçu etkilemedi — yol kullanılmıyordu;
   ama v388a için kritikti.)
2. **Unicorn semantiği (mikro-testle kanıtlandı):** FETCH-UNMAPPED'ta
   reg_write(EIP)+return True ÇALIŞMAZ (UC_ERR_MAP); **sayfayı eşle + içine
   jmp-rel32 yaz + return True ÇALIŞIR** — senaryo hata yönlendirmesi bu
   teknikle kuruldu.
3. **Aday VIP filtresi:** bölge sabiti (BASE+0xC100000) yerine GERÇEK
   SizeOfImage (0xC03000) — ilk koşuda 0x16266c9e eşlenmemiş VIP'i bunun
   yüzünden çökmüştü (VIP ön-doğrulaması da eklendi).
4. **v388_1a boru çıkarıcısı:** iki-işlenen regex hatası + [edi] kaynağı +
   lea[R±imm] eksikliği — düzeltildi (katalog 0→67 boru).

**Sağlama hükmü: V387'nin üç görevinin iddialarının TAMAMI bağımsız yöntemle
doğrulandı; bulunan 4 hata da kozmetik/altyapı düzeyinde — hiçbir hüküm
değişmedi.**

---

## GÖREV 1 (x3) — V388-1: MİNİ-HOST EL-SIKIŞMA SİMÜLASYONU (v388a — yedinci canlı koşu)

### 1a. Altyapı (Y155)
Harness'e mini-host SÜRÜCÜSÜ eklendi: el-sıkışma EIP'si ilk görüldüğünde
sözleşme yakalanır + TÜM eşlenmiş bölgelerin anlık görüntüsü alınır (~29MB);
her senaryo anlık görüntüden geri yüklenir, VIP'e dispatch edilir, 30k
talimat / 3.5sn butçeyle çalışır; isim-yuvası okumaları (521 yuva, sayfa-
indeksli), modül okumaları, API çağrıları insn-aralığıyla senaryoya atfedilir;
rapor her senaryo sonunda artımlı yazılır.

### 1b. El-sıkışma canlı yakalandı (b-kanal: REGPATCH EBX⊕=Δk @#128,066,700)
Sözleşme v379a ile BİREBİR: EAX=0 · EBX=0x8ab6b572 · ECX=0xf36f0eea ·
EDX=0x28381adf · ESI=0x10615b63 · EDI=0x2f7104 · EBP=0x042bb869 ·
ESP=0x2f705c · [ESP]=0. Koşu: 526 sn, koşu-sonu crash yok.

### 1c. VM dispatch çekirdeği TAM çözüldü (Y156)
```
δ = T_site([ESI] ⊕ EBX)   →   EBX ⊕= δ;   EBP += δ;   jmp EBP
```
- Ring kanıtı (#128,096,440-463): mov ecx,[esi] → xor ecx,ebx → (site
  dönüşümleri: sub 0x4b994f98, rol 1, not, [cmp ecx,0x5c454bb9], neg,
  add 0x68d63ccd, not, dec) → xor ebx,ecx → add ebp,ecx → jmp ebp.
- **δ yeniden üretimi:** [ESI](0xe4af1223) ⊕ k(0x79d9bb98) → boru →
  **0xf36f0eea** birebir; borunun İÇİNDE verdict sabiti **0x5c454bb9**
  göründü (V375 'cmp aldatmacası'nın mekanizması: sabit delta-borusunun
  ara değeridir); EBX evrimi 0x79d9bb98⊕0xf36f0eea=0x8ab6b572 ✓.
- **İki kanal, aynı dispatch:** doğal anahtar → VIP 0x106da258 (fail, imaj
  içi, MessageBoxW kolu); düzeltilmiş anahtar → VIP 0x042bb869 (host).
  Anahtar→delta→VIP zinciri mekanizmanın kendisidir.
- **Boru kataloğu:** iki ringden 1,047 [esi/edi]-dispatch → **67 tekil
  dönüşüm borusu**; delta akışı dump'tan okundu ([ESI-k], k≤16).

### 1d. 43 senaryoluk canlı süpürme — sonuç
| Sınıf | Senaryo | Sonuç |
|---|---|---|
| devam (δ-boru adayı) | 1 (0x104aa207 — katalog tek imaj-içi aday) | null-yürüyüş 6,126 insn → çöp |
| referans | 2 (fail-kolu 0x106da258; verdict handler 0x10bca97f) | 65 insn çöp-dispatch (0x0dedfbdd); 30k insn dar döngü (34 EIP) |
| sıcak handler | 40 (ring frekans sırası) | 39×butce + 1×null-yürüyüş; **hepsi dispatch'siz 10-talimat döngülerinde** (2-38 EIP) |
| **TOPLAM** | **43 · 1,188,437 talimat** | **isim-yuvası okuma 0 · modül okuma 0 · API çağrısı 0 · stub yazma 0** |

### 1e. Eliminasyon zinciri (Y157) — hüküm
- **(a) DÖNÜŞ YOK:** el-sıkışma yığını VM artıklarıdır ([ESP]=0 @#128,059,478;
  [ESP+4]=0x1058d892 = 'pop ss' çöp kodu, doğal koşulda hiç yürütülmedi,
  @#128,064,618) — protokol verisi değil → host DLL'e dönmüyor.
- **(b) ZİNCİR-DEVAM YOK:** [ESI-4/-8/-12]⊕EBX × 67 boru + düz → tek imaj-içi
  aday canlı denendi → çöp → host DLL'in delta zincirini sürdürmüyor.
- **(c) TEK-GİRİŞ YETERSİZ:** 43 senaryo sıfır çözümleme olayı — el-sıkışma
  durumu tek handler girişini kabul etmiyor (bytecode akışı tüketilmiş/
  uyumsuz; girişler döngüde kalıyor).
- **(d) NATIVE PAYLOAD YOK:** .text/.rdata/.data TÜM kanallarda sıfır-bayt
  (anti-dump bölüm düzeyi) — çağrılacak native kod mevcut değil.

**HÜKÜM: kalan ~516 tembel isim YAPISAL olarak kilitli.** El-sıkışma tek-yönlü
devirdir; payload, yalnız host ikilisinin bildiği TAZE VM bağlamıyla
(VIP+anahtar+akış üçlüsü) girilen AYRI bir programdır — bu kopyada giriş
verisi yoktur. 'Kalan isimleri canlı izleme' hedefi, dört bağımsız hipotez
sınıfının canlı eliminasyonuyla **kesin olumsuz** olarak kapatıldı; buna
karşılık el-sıkışma protokolü mekanistik olarak TAM karakterize edildi
(sözleşme yazmaçlarda, akış VIP-devriyle dışarıda, DLL tarafında sonrası yok).

---

## (x2) MOBWARE CEVABI — özet
V387'de teslim edilen `MOB_Birebir_Calisma_Rehberi.md` geçerlidir: gizlenen
7 katman (sanal bölümler/RSZ=0 · VM sanallaştırma 1.346 mutasyon sitesi ·
4 katman bütünlük · 521 isimlik KDF import gizleme + tembel çözümleme ·
6 ortam kapısı + anti-dump + 9 rdtsc tohumu · host el-sıkışması · üç-kanal
dal mimarisi) ve çözülenler (statik unpack + OEP · transform %100 · isim-KDF
kırıldı → manifest · zehir kaynağı lokalize · tek-yazmaç yaması → doğal
verdict · saf-Python motor 9 kanalda beş canlı kopyaya birebir). V388 bu
tabloya ekledi: **el-sıkışma mekanizması (δ-boru) tam çözüldü + protokol
dönüşsüz/zincir-devamsız kanıtlandı + .text anti-dump bölüm düzeyinde
doğrulandı.**

---

## RE DURUMU
**Anlayış ~%99.9 (kalite arttı):** el-sıkışma protokolü artık varsayımdan
MEKANİZMAYA taşındı (δ-boru + verdict sabiti + iki-kanal VIP ayrımı + dört
sınıf eliminasyon); V387'nin tüm kanıt iddiaları bağımsız doğrulandı.

**Tam yeniden-inşa ~%99.85 (değişmedi):** kurulum→MAGIC_RET talimat-düzeyi
dokuz kanalda beş canlı kopyaya karşı kanıtlı; host-sonrası faz bu kopyada
yapısal olarak veri dışıdır (artık KANITLANMIŞ sınır — V379'daki çıkarım
44 canlı senaryo + mekanizma doğrulamasıyla kesinleşti).

**Kalanlar:** (1) host/payload girişi — bu kopyada veri yok (yapısal, kapalı);
(2) SING ≥4-bayt sınıfı — orijinal imaj gerekir; (3) 1.346 sitenin statik
mutasyon tablosu → tam devirt (V389 ana adayı — Y156 kataloğuyla birleşebilir).

---

## DOSYALAR
```
scripts/v388_0a_img_saglama.py        V387 görev-1 bağımsız sağlaması (S1-S6)
scripts/v388_0b_sing_saglama.py       V387 görev-2 bağımsız sağlaması (A-G, ayna-MITM)
scripts/v388_1a_minihost_hazirlik.py  δ-boru yeniden üretimi + katalog + aday üretimi
scripts/v388_1b_analiz.py             v388a konsolidasyonu + eliminasyon zinciri
scripts/v388_kosu_a.sh                v388a canlı koşusu (yedinci — mini-host sürücü)
scripts/v388_host_senaryolar.json     43 senaryo listesi (1 devam + 42 giriş)
scripts/v373_diff.py                  V388 sürücüsü + 2 hata düzeltmesi (kanca/jmp)
work/v380/v388_0a_img_saglama.json    sağlama sonuçları (TAM DOĞRULAMA)
work/v379/v388_0b_sing_saglama.json   sağlama sonuçları (464↔464, düzeltmeler)
work/v378/v388a_host_rapor.json       canlı süpürme (sözleşme + 43 senaryo + olaylar)
work/v378/v388_1_sonuc.json           konsolide hüküm
download/Yontemler.md                 Y155-Y157 (110 yöntem)
download/v388_kritik_bulgular.json    bu raporun makine-okunur özeti
```

---

## V389 ÖNERİSİ
1. **Statik devirt tamamlama (Y156×V379 mutasyon tablosu):** δ-boru kataloğu
   (67 boru, canlı doğrulanmış) + 1.346-sitelik mutasyon tablosu birleştirilip
   .retard1 delta akışlarının STATİK şifre çözümü denenmeli — fail-path
   programının akış haritası tamamen çıkarılabilirse AYNI yöntem, payload
   programının .retard1'de gömülü akışına uygulanabilir (giriş anahtarı
   bilinmese bile akışın YAPISI görünebilir).
2. **El-sıkışma δ-borusunun .retard1 genelleştirilmesi:** imaj-içi TÜM
   dispatch kuyruk siteleri (push ebp;ret / jmp ebp varyantları) taranıp
   boru atamaları çıkarılır → site→boru tablosu (tam devirt'in ön adımı).
3. **(isteğe bağlı)** MOB rehberinin PDF/e-kitap haline getirilmesi (V387'den
   ertelenmişti).
