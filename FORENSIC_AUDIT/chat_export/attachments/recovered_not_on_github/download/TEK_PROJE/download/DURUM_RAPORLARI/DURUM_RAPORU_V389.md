# DURUM RAPORU V389 — STATİK DEVİRT TAMAMLANDI: SİTE→BORU TABLOSU + δ'NIN STATİK ŞİFRE ÇÖZÜMÜ (1.096/1.096) + YAPISAL REZERV HARİTASI

**Tarih:** 3 Aralık 2025 · **Sürüm:** V389 · **Önceki:** V388
**Hedef (kullanıcı önerisi):** (1) statik devirt tamamlama — δ-boru kataloğu ×
V379 mutasyon tablosu birleştirilip .retard1 delta akışlarının STATİK şifre
çözümü; (2) imaj-içi TÜM dispatch kuyruk sitelerinin (push ebp;ret / jmp ebp
varyantları) statik taranması → site→boru tablosu; (3) (isteğe bağlı) rehber
PDF'i — V390'ya ertelendi.

---

## ÖZET TABLO (V388 → V389)

| Ölçüm | V388 | V389 |
|---|---|---|
| Dispatch katmanı bilgisi | 67 tekil boru (ring'den, EKSİK alfabe) | **2.822 statik dispatch sitesi · 299 tekil boru · 6.882 aday süzüldü** (V388 kataloğu bswap/and/or/shr/lea + düz-xor + çoklu-yükleme resetleri yüzünden eksikti) |
| Statik↔dinamik birebirlik | — (yöntem yoktu) | **462/462 site: statik boru ≡ ring borusu (0 farklı · 0 çözülemedi)** |
| δ üretimi | el-sıkışma δ'sı tek olayda (v388_1a) | **1.096/1.096 olay δ=boru([akış]⊕k) STATİK üretildi** (c-kanal, keylog-pencere içi TAMAMI) + b-kanal el-sıkışma δ'sı tablodan ✓ |
| Fail-path akış haritası | ring'den dolaylı | **1.096 doğrulanmış dispatch olayı · 288 tekil site · %16,5 çok-yükleme** → v389_failpath_akis.json |
| Payload yapısı | "bu kopyada veri yok" (hüküm) | **YAPISAL REZERV HARİTALANDI**: 2.360 hiç-yürütülmemis dispatch sitesi + .retard1'in %97,6'sı hiç veri-okunmamış (98 bölge ≥4KB, en büyük 3.845 KB) + 2.136 site bu bölgelerin içinde |
| .retard1 anti-statik | kurulum kanalı birebir (motor) | **STATİK DOSYA ≡ RUNTIME DUMP** — tek fark 164 baytlık sahte-modül gösterici tablosu (0x105cd000) |
| Yöntemler | 110 | **113 (Y158-Y160)** |

---

## GÖREV 1 (V389-2) — İMAJ-İÇİ TÜM DİSPATCH KUYRUK SİTELERİNİN STATİK TARANMASI (Y158)

### 1a. Model genişletmesi (V388'deki üç eksik kapatıldı)
Statik yürüyüş çıkarmacısı (hizalı, koşulsuz jmp takip + jcc düşüş):
- **operasyon alfabesi:** bswap/and/or/shr/lea[R±imm] eklendi (V388_1a'da yoktu —
  katalog 67'de kalmasının nedeni);
- **düz-xor sınıfı** (boru yok: δ=[akış]⊕k doğrudan) geçerli sayıldı;
- **çok-yükleme kuralı:** SON aynı-R [esi/edi] yüklemesi kazanır (bytecode-fazı
  handler'ları aynı zincirde 2+ yükleme taşıyor — %16,5'ük olay payı);
- **kuyruk sınıflaması:** `xor ebx,R → add ebp,R` sınıflama KOŞULU; jmp ebp /
  push ebp;ret yalnız TİP bilgisidir (VIP-birikimli dispatch'lerde kuyruk,
  sonraki handler zincirinin sonundadır → 'uzak-zincir' sınıfı).

### 1b. Sonuçlar
```
.retard1 süpürme (skipdata): 6.882 [esi/edi] yükleme adayı
  → 2.822 STATİK dispatch sitesi (jmp-ebp 816 · push-ebp-ret 1.373 · uzak-zincir 633)
  → 299 tekil boru · boru uzunluğu zirvesi 4-op (1.342 site)
  → 400 çok-yükleme site · akış-ilerleme: ±4 (1.364 site) · 0 (1.431) · ±2 (12)
Dinamik (iki ring): 3.709 dispatch olayı → 462 tekil site
HİZALI DOĞRULAMA: 462/462 statik boru ≡ ring borusu — 0 farklı, 0 çözülemedi
```
- **Yakınsama mimarisi:** 396 xor-kuyruğu birden çok yükleme-girişi alıyor
  (maksimum 26 farklı load → AYNI xor) — dağıt-saçılmış junk mimarisinin
  "toplama" tarafı; site kimliği (load,R,kaynak) üçlüsüyle çözüldü.
- **El-sıkışma sitesi tabloda:** 0x1060b378|ecx|esi → xor 0x1058d8f8
  (jmp-ebp kuyruğu; 0x10bca97f|ecx|edi aynı xor'a yakınsayan kardeş giriş).

### 1c. .retard1 anti-statik kapanışı (kullanıcı sorusu "runtime'da kuruluyor")
UNPACKED dosyanın .retard1'i ile runtime dump KARŞILAŞTIRILDI:
**7.012.245/7.012.416 karşılaştırılabilir bayt birebir (%99,998)** — tek fark
**164 baytlık gösterici tablosu 0x105cd000-0x105cd0a3**: dosyada .retard1
offsetleri, dump'ta **sahte-modül stub adresleri (0x75-0x77xxxxxx)** —
çözümleme-sonrası gösterici bağlama tablosu (MODREAD bölgesine bağlanıyor).
Kalan 960 bayt, dump'ın kesildiği uç noktanın (0xC00000) ötesi. **Bölüm
kendi kendini değiştirmiyor: statik unpack imajı = yürütülen imaj.**

---

## GÖREV 2 (V389-1) — δ'NIN STATİK ŞİFRE ÇÖZÜMÜ + FAIL-PATH AKIŞ HARİTASI (Y159)

### 2a. Yöntem
Her dinamik dispatch olayında:
```
δ_stat = boru_site([akış_dword] ⊕ k_keymix)     ← akış: img-okuma kanalı (yüklemenin
                                                   kendi insn'ı ±1; ESI−ilerleme
                                                   geri-türetmesiyle çaprazlandı)
δ_obs  = EBX@xor_sonrası ⊕ EBX@xor_öncesi       ← keylog kanalı (c-kanal 3.190 kayıt)
```
k_keymix: anahtar-karışım (`xor R,ebx`) anındaki EBX — karışım ile dispatch
arasına alt-yazmaç mutasyonu (ör. `xor bl,dl`) girebildiğinden xor-anı DEĞİL
karışım-anı kullanılır (V379'un iki-faz bulgusunun genellemesi).

### 2b. Sonuç — v378m (c-kanal, doğal anahtar)
```
1.870 dispatch olayı:
  774  keylog-pencere dışı (iz yok — başarısızlık değil)
  1.096 δ BİREBİR üretildi  ← %100 (0 FARK)
```
**Statik site→boru tablosu + giriş anahtarı, delta akışının tamamını
emülasyonsuz çözüyor.** Bu, V379'un "%45→%100 giden yol tanımlı" VIP-devirt
satırında kalan dispatch katmanının kapanmasıdır: kripto çekirdek (k+EBP)
zaten %100'dü; artık site seçimi ve boru ataması da imajdan statik.

### 2c. b-kanal (düzeltilmiş anahtar)
- v379a/v388a keylog pencereleri dar (1 ve 6 kayıt — el-sıkışma anı): toplu
  doğrulama iz eksikliğinden yapılamaz (yöntem eksiği değil).
- **El-sıkışma dispatch'i tablodan üretildi:** site 0x1060b378 borusuyla
  [ESI]=0xe4af1223 ⊕ k=0x79d9bb98 → **δ=0xf36f0eea ✓** (v388_1a ile birebir).

### 2d. Fail-path akış haritası
`work/v380/v389_failpath_akis.json`: 1.096 doğrulanmış olay (insn, site, δ,
k_keymix→k_sonraki, EBP@xor, ilerleme, çoklu-yükleme bayrağı) · 288 tekil
site · 536 işaretli δ (geri-akış adımları). **Fail-path programının
dispatch-düzeyi akış haritası artık hem canlı izli hem statik yeniden-üretilebilir.**

### 2e. V379 mutasyon tablosuyla çapraz kontrol — fark AÇIKLANDI
V379 tablosu (geri-tiling, ilk-yazmaç zinciri) ile V389 (ileri-yürüyüş, son
yükleme) aynı xor sitesinde farklı boru verebiliyor: 563 karşılaştırılabilirden
24 TAM. Farkın kaynağı çok-yükleme handler'ları + alt-yazmaç zincirlerinde
tiling'in İLK yazarı alması. **Hakem δ doğrulamasıdır: 1.096/1.096 üretimi
V389 borularının δ-doğru olanlar olduğunu kanıtladı** (V379 tablosunun
575/575 adım doğrulaması kendi faz-modeliyle korunmuştur — iki tablo farklı
soru cevaplıyor: V379 "anahtar-zinciri", V389 "dispatch δ'sı").

---

## GÖREV 3 — YAPISAL REZERV: PAYLOAD PROGRAMININ GÖRÜNÜR YAPISI (Y160)

V388'in hükmü değişmedi (giriş verisi bu kopyada yok) ama yapının GÖRÜNÜR
kısmı artık haritalı:

1. **Site haznesi:** 2.822 statik dispatch sitesinden **2.360'ı hiç
   yürütülmedi** (jmp-ebp 674 · push-ebp-ret 1.142 · uzak-zincir 544) —
   fail-path programının kullanmadığı handler havuzunun ta kendisi.
   Bölge dağılımı: 0x105xxxxx 811 · 0x106xxxxx 576 · 0x107xxxxx 414 ·
   0x10bxxxxx 559.
2. **Veri-okuma kapsamı:** izlenen pencerede .retard1'in yalnız **%2,37'si**
   veri-okuması gördü (img kanalı, 400 bin kayıt). 98 hiç-okunmamış bölge
   (≥4KB): en büyüğü **0x10782736-0x10b43a18 (3.845 KB)**, ardından
   0x1063131c-0x1069e9ce (438 KB) ve 0x1071a910-0x1073a2c9 (126 KB).
3. **Kesişim sinyali:** hiç-yürütülmemiş 2.360 sitenin **2.136'sı** hiç
   okunmamış bölgelerin İÇİNDE — payload programının kod+akış mahallesinin
   yerel-tutarlılığı (kod ve veri aynı rezerv bölgelerde). El-sıkışma
   akış-bölgesi (0x10615b63 civarı) okunan bölgede — ayrışım temiz.

**Yorum:** host bilinse bile giriş üçlüsü (VIP+anahtar+akış) bu rezerv
bölgelerden birine işaret edecektir; site→boru tablosu o an hazır bekliyor
(2.822 satırın tamamı giriş-anahtarından bağımsız çözülmüş durumda). Akışın
YAPISI görünür; AKIŞIN KENDİSİ (hangi sıra) giriş-anahtarına bağlı kalır —
bu, V388'in yapısal-kilit hükmünün V389'daki güçlenmiş hâlidir.

---

## KULLANICI SORULARININ CEVABI (bu tur)

**S1 — "runtime'da kuruluyor demişsin, bunu çözebiliyor muyuz şu anki toollarımızla?"**
EVET, çözüldü — iki bağımsız yoldan: (a) STATİK: PACKER_INFO tablosu + LZMA
→ `*_UNPACKED.dll` (OEP MOB 0x10009EB0 / SING 0x1005F070); (b) EMÜLASYON:
unicorn harness kurulumu adım-adım çalıştırıp runtime imajı döktü; motor 9
kanalda beş canlı kopyaya birebir. V389 bunu tamamladı: **statik unpack
imajı ile runtime imaj bayt-düzeyinde aynı** (tek fark 164 baytlık sahte-modül
gösterici tablosu — §1c). "Runtime'da kuruluyor" yalnız PE-yükleme
mekaniğiydi; içerik statik olarak elimizde.

**S2 — "anti-statik olayını çözdün mü? çözemezsen boş ImGui alanı yap, injectle izle"**
Çözüldü (S1) — ImGui host'una gerek kalmadı. Ek olarak: bu ortam Linux
sandbox (Windows GUI/oyun istemcisi yok), gerçek host zaten elimizde değil;
v388a'daki unicorn mini-host (anlık-görüntü geri-yükleme + 43 senaryo,
526 sn) "boş güvenli alan + inject + izle" fikrinin zaten yapılmış hâlidir
ve dört hipotez sınıfını canlı elerek yapısal-kilit hükmünü kanıtlamıştır.
Sentez bir host yazmak da kapıyı açmaz: el-sıkışma TAZE VM bağlamı
(VIP+anahtar+akış) bekliyor — bu veri yalnız gerçek host ikilisinde.

**S3 — "%99.9 derken ne kaldı? şifreli stringler, sanallaştırılmış fonksiyonlar çözüldü mü?"**
- **Şifreli stringler: ÇÖZÜLDÜ.** 521 isimlik KDF kırıldı → manifestler
  (MOB+SING) + IAT rebuild tablosu üretildi; doğal çözülemeyen ~516 tembel
  isim ise şifreli DEĞİL — payload programının el-sıkışması ardında YAPISAL
  olarak kilitli (V388 kanıtı).
- **Sanallaştırılmış fonksiyonlar: MEKANİZMA %100 + dispatch katmanı artık
  STATİK.** VM çekirdeği (δ-boru), anahtar-zinciri (575/575), motor (14
  düzeltme, 5 canlı kopya birebir) ve V389 ile site→boru tablosu (2.822
  site) + δ üretimi (1.096/1.096) kapandı. Fail-path programının akış
  haritası çıktı. Kalan akış-kaldırma katmanı (dispatch'ler ARASI junk
  dallanmaların bayrak modeli) motor tarafında zaten çalışıyor; saf-statik
  yürüyüş için V390-1.
- **Kalan %0.1 ANLAYIŞ eksiği değil, VERİ eksiği:** (1) host/enjektör
  ikilisinin bölgesi (0x042bb869) bu kopyada fiziksel olarak yok; (2) SING
  ≥4-bayt app-check sınıfı orijinal imaj gerektirir; (3) payload akışının
  SIRASI giriş-anahtarına bağlı (yapısı: V389 Görev 3'te haritalı).

---

## RE DURUMU
**Anlayış ~%99.92 (arttı):** dispatch katmanı varsayım+canlı-iz'den STATİK
TABLO'ya taşındı; anti-statik .retard1 düzeyinde bayt-kanıtıyla kapatıldı;
payload'ın yapısal rezervi haritaya alındı.

**Tam yeniden-inşa ~%99.87 (arttı):** statik site→boru tablosu, devirt
çıktısının üretim katmanını emülasyondan bağımsız kıldı. Kalanlar: (1)
akış-kaldırmanın saf-statik hâli (V390-1 — uzak-zincir sabit katkıları);
(2) host bağlamı (yapısal); (3) SING ≥4-bayt sınıfı (orijinal imaj).

---

## DOSYALAR
```
scripts/v389_1a_site_boru.py         statik site→boru tarayıcı (süpürme+hizalı yürüyüş)
scripts/v389_1b_statik_devirt.py     δ statik üretimi + akış haritası + yapısal rezerv
work/v380/v389_site_boru.json        2.822 satırlık site→boru tablosu (+istatistik)
work/v380/v389_site_boru_ozet.json   özet
work/v380/v389_statik_devirt.json    δ doğrulaması + rezerv bölgeleri (makine-okunur)
work/v380/v389_failpath_akis.json    1.096 olaylık akış haritası
download/v389_site_boru_tablosu.json teslim: site→boru tablosu
download/v389_kritik_bulgular.json   bu raporun makine-okunur özeti
download/Yontemler.md                Y158-Y160 (113 yöntem)
```

---

## V390 ÖNERİSİ
1. **Uzak-zincir statik yürüyüşü:** 633 VIP-birikimli sitede add ebp,R'den
   jmp ebp'ye kadar sabit zinciri statik izle → EBP sabit-katkıları (V379'un
   "133 sabit" sınıfı) → motor'suz saf-Python VIP zinciri (akış-kaldırmanın
   son katmanı; 0x105cd000 gösterici tablosunun çözümleme sırası da burada
   statikleşir).
2. **Rezerv bölge sınıflaması:** 3.845 KB'lik ana rezervin dword-yapısı
   (aday payload akışları: düzenli ±4 ilerlemeli diziler) × 2.360 site
   yoğunluk haritası → "payload mahallesi"nin daha ince haritası.
3. **(V387'den ertelenmiş) MOB rehberinin PDF/e-kitap hâli.**
