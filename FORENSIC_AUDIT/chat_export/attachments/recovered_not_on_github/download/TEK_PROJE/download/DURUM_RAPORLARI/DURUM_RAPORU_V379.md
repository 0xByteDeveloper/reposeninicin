# DURUM RAPORU V379 — Statik Devirt Motoru KANITLANDI + Çatlak/Arayüz Kapanışları

Tarih: 2026-12-02 (V378 devamı — "DEVAM")
Hedef: metin2-mobware-v3.dll + Singularity_final.dll (VMProtect 3.9.4, Unicorn x86)
Plan (kullanıcıdan): (1) site-site mutasyon tablosu → tam statik devirt motoru,
(2) devirt doğrulaması, (3) IAT rebuild üretimi, (4) hash2 bölge-statikliği
(Y96 düzeltmesi), (5) SING sentinel ara-durum simülasyonu, (6) opsiyonel
enjektör-el-sıkışma simülasyonu.

## YÖNETİCİ ÖZETİ

**Bu turun ana başarısı: MOB'ın zehir yürüyüşü (slot fazı) VE bytecode fazı
artık TAMAMEN STATİK HESAPLANABİLİR — 575/575 adım birebir doğrulandı.**
VMP'nin anahtar-zinciri, imaj baytlarından + giriş durumundan başka hiçbir girdi
almıyor. Buna ek olarak: V378'in delta modeli düzeltildi (anahtar-girişli —
dairesel doğrulama yakalandı), V377'nin hash2 "dinamik bölge" bulgusunun gerçek
nedeni çözüldü (ölçüm artefaktı), SING çatlağının ≥2 bayt olduğu matematiksel
olarak kanıtlandı, ve DLL→host el-sıkışma sözleşmesi tamamen karakterize edildi.

## 1) GÖREV 1+2 ÇÖZÜLDÜ — SİTE-SİTE MUTASYON TABLOSU + STATİK DEVİRT MOTORU

### Model düzeltmesi (Y93 → Y100): delta = pipeline_site(D ^ k)
- V378'in anahtarsız modeli (rol/add/ror(D)) DÜZELTİLDİ: gerçek boru `xor reg,ebx`
  ile başlıyor — delta, D'nin AKTÜL ANAHTARLA XOR'lanıp site-boru hattından
  geçmesiyle oluşuyor. Tam site (0x105af16e-190): `mov edx,[esi]; xor edx,ebx;
  xor edx,0x14b93b02; rol edx,1; add edx,0x24fe7638; ror edx,3; xor ebx,edx;
  add ebp,edx; jmp`.
- ÜÇ KANALLI doğrulama (gözlem vs model): doğal delta 0x00614e3a = EBP ilerlemesi
  (0x105af12a→0x10bc3f64) ✓; flip delta 0x40614e3a / XOR-fark 0x40000000 = gözlenen
  EBX etkisi ✓; flip hedef 0x50bc3f64 = v378a FETCH-UNMAPPED adresi BİREBİR ✓.
- V378'in "EBP=şifreli-VIP 0xf4ad1e5e" değeri dairesel geri-türetmeden geliyordu;
  gerçek EBP_before = 0x105af12a (keylog'dan).

### Motor (Y98 dilimleme + Y99 değerlendirici)
- İz-tabanlı geri-veriakışı: her yazar için GERÇEK yürütülen zincir (jmp saçılımına
  takılmaz), kaynak yükleme + karışım + boru + alt-yazmaç yazarları.
- Mini x86 değerlendirici: yükleme (bayt/kelime/dword, [esi]/[edi]), karışım,
  rol/ror/bswap/not/neg/inc/dec/lea/btc/bts/btr/xchg/imul, alt-yazmaç maskeleri.

### SLOT FAZI (zehir yürüyüşü): 361/361 ADIM BİREBİR ✓✓✓
- 260 dword adımı + 100 bayt adımı + 1 reset (mov ebx,esi @0x10bb2276).
- k-zinciri her adımda doğrulandı; **final k = 0xf3faa6e0 (zehir) saf statik
  hesap**; EBP zinciri 359/359 (226 delta-ilierlemesi + 133 sabit).
- 130 benzersiz site → **50 semantik şekil** (mutasyon = az semantik × çok kopya).
- Örnek şekiller: `xor^k; rol 2; not; dec; not` (61×), `movzx bayt; xor cl,bl;
  rol 1; inc; not; dec; rol 1` (73×), `xor^k; inc; bswap; rol 2; bswap` (31×).

### BYTECODE FAZI: 214/214 ADIM BİREBİR ✓ (Y101 — motorun genelleşmesi)
- Faz-özel kurallar keşfedildi: İKİ akış (EDI dword +4 ileri, ESI bayt +1 ileri —
  aynı bölge 0x10b87ed3+ dönüşümlü [dword][bayt]); dword boruları ANAHTARSIZ,
  bayt boruları ANAHTARLI (xor al,bl); ESI post-increment (yükleme esi_log−1).
- Değerler kdf_reads'ten enjekte (v378a — flip öncesi = doğal pencere).

### Kalan (tam devirt için): handler-girişi → yazar-site akışının statik kaldırılması
- EBP→site haritasında 232 çakışma: aynı EBP değeri farklı sitelere götürüyor —
  dispatch sonrası koşullu dallanmalar (ja, cmp edi,edx) akışı duruma göre seçiyor
  (V378 H-A'nın iz-düzey kanıtı). Bu katman: junk-bayrak modellemesi gerektirir.
  Kripto çekirdek (k + EBP) zaten %100 statik; akış-kaldırma mekanik ama derin.

## 2) GÖREV 3 ÇÖZÜLDÜ — IAT REBUILD ÜRETİMİ (statik sentez)
- **mob_iat_rebuild.json + mob_iat_rebuild.def** üretildi: 21 gerçek modül,
  458 modül-atamlı isim + 33 loader-envanteri (521 manifest girdisinin tam
  muhasebesi: 23 self-ref + 56 çapraz-modül tekrar), .idata yerleşim planı
  RVA 0x00C03000 / 9.900 bayt, descriptor-tablo sentezi, Hint=0 notu.
- PE import dizini orijinalde RVA=0/SIZE=0 — VMP tam-sanallaştırmanın imza kanıtı.
- Runtime çıpaları: 3 doğal çözümleme (kernel32!IsWow64Process #216k, user32!
  MessageBoxW #128.12M, + **ntdll yürüyüşü #151k = BULUNAMADI araması** — hedef
  isim sahte çiftlikte yok, koşu tolerance: tembel/opsiyonel model kanıtı) +
  40 yığın-slot yazması.
- Kullanım: rebuild DLL kendi tembel çözümleyicisini korur; bu tablo statik
  araçlar + bind + çağrı-yeri bağlama (devirt çıktısıyla) için.

## 3) GÖREV 4 ÇÖZÜLDÜ — hash2 SAF STATİK; V377 farkı = ÖLÇÜM ARTEFAKTI (Y102)
- hash2'nin KENDİ okuma dizisi (eip=0x105824db): v377b vs v378b — 1.653 okuma
  ADRES VE DEĞER birebir aynı; 1653/1653 statik imaj eşleşmesi (her iki koşu).
- V377'nin çapraz-koşu "raw" farkları (mkey11/12): ölçüm sitesi 0x1060b356
  ÇOKLU hash örneği tarafından paylaşılıyor — mkey11 penceresi 0x106c1d3c bölgesi
  hash'leyen örneği, mkey12 0x1078488a örneğini yakalamış (hash2'nin bölgesi
  0x10719ff1 DEĞİL). TSC pertürbasyonu koşu-içi hizayı kaydırıp farklı örnek
  yakalatmış. Y87'nin "dinamik çalışma-alanı" yorumu İKİ KERE çürütüldü (Y96+Y102).
- **BONUS — reset bağışıklığı**: mkey11'de EBX zehir değerine erken (#128,039k)
  değiyor (TSC pertürbasyonu akışı değiştirmiş) ama k@verdict yine 0xf3faa6e0 —
  walk reset'i (mov ebx,esi) TÜM yukarı-akış etkisini siliyor. Deterministik
  zehirin yapısal garantisi.

## 4) GÖREV 5 ÇÖZÜLDÜ — SING ÇATLAĞI ≥2 BAYT (matematiksel dışlama, Y103)
- Temel sim doğrulandı: final=0x1ab8c464 ✓ (formül+SBOX+bölge doğru);
  sentinel 0x6a8864dd doğal dizide 0 kez (FAIL teyit).
- Tarama: 32.136 bit-flip + 1.024.335 tam-değer simülasyonu (numpy vektörel,
  43+46 sn) — **HİÇBİR tek-bayt değişikliği sentinel durumunu üretmiyor**.
- HÜKÜM: .UzA0 handler-kod çatlağı ≥2 bayt — derleyici/yapı farkı hipotezi
  (V378 Görev 3) nicel destek; tek-bayt "çatlak nokta" araması kapanır.

## 5) GÖREV 7 (OPSİYONEL) YAPILDI — MİNİ-HOST EL-SIKIŞMA (Y104, v379a)
- Yeni kanca: **V373_MINIHOST=0xADDR** (sayfa eşle + ret doldur).
- El-sıkışma 0x042bb869 YAKALANDI (@#128,096,464). **DLL→host sözleşmesi**:
  EAX=0 (durum), EBX=0x8ab6b572 (= k_verdict ^ delta — anahtar sonuna kadar
  evrimleşiyor), ECX=0xf36f0eea (OK dispatch delta'sı), **EDX=0x28381adf
  (hash2 sonucu — host'a parametre!)**, ESI=0x10615b63 (verdict slotu),
  EBP=0x042bb869, ESP=0x002f705c, **yığın tepesi=0x00000000 (dönüş adresi YOK)**.
- ret → EIP=0x00000000 → null-sayfa sıfır-yürüyüşü (6.048 talimat `add [eax],al`)
  → 0x3000 FETCH-UNMAPPED. El-sıkışma sonrası 0 modül-okuma, 0 stub-yazma:
  **kalan ~516 isim yalnız host'un ihracat çağrılarıyla çözülür** — ret-host
  hiç tetikleyemedi.
- HÜKÜM: protokol PARAMETRELİ ama DÖNÜŞSÜZ (tek-yönlü devir). DLL-tek-başına
  emülasyon tavanı artık sözleşme düzeyinde karakterize: eksik olan şey davranış
  değil, host'un kendisi.

## KOŞU ENVANTERİ (bu tur — 1 koşu, ~8 dk saf x86 + ~4 dk offline tarama)
- **v379a** (MINIHOST+REGPATCH+MODREAD+SHIMLOG): #128,102,513'te null-yürüyüş
  çöküşü; el-sıkışma yazmaç dökümü + 77 mod-okuma + 26 stub-yazma + ring.
- Offline: v379_gorev1f/2b doğrulayıcıları (361+214 adım), gorev4 karşılaştırma,
  gorev5 sentinel taraması (1,05 M sim), gorev1a tablo, gorev3 sentez.

## ALTYAPI (v373_diff.py'ye eklenen 1 kanca)
- **V373_MINIHOST**=0xADDR — el-sıkışma bölgesine 0x2000'lik sayfa eşle + 0xC3
  (ret) doldur; el-sıkışma yakalanır, ret'e tepki gözlemlenir.
- Yeni betikler (13): v379_gorev1a (tiling tablo), 1b (model ayrımı), 1c/1d
  (ring boru + kümeleme), 1e/1f/1g (doğrulayıcı v1/v2), 2a/2b (bytecode fazı),
  3 (IAT rebuild), 4 (hash2 statiklik), 5 (SING sentinel), v379_kosu_a.sh.

## HATA/DÜZELTME LEDGERİ (bu tur)
1. **Y93 delta modeli anahtarsızdı + EBP dairesel türetilmişti** → Y100 üç-kanal
   doğrulama; doğru model pipeline(D^k), EBP keylog'dan.
2. **Geriye-tiling jmp-saçılımında yanıltır** (572 cl-rot + yanlış zincirler) →
   Y98 iz-tabanlı dilimleme.
3. **Dilimleyici karışımda takip-değiştirme bug'ı** (`continue` j-decrement'i
   atlıyordu) → pass; 260 adım birden düzeldi.
4. **`dwordptr[...]` regex ön-eki eksikti** → 260 "değerlendirilemedi" tamamı
   düzeldi (tek karakter!).
5. **Değerlendiricide R[ebx]=0** — bytecode bayt adımları karışımı ölüyordu →
   k geçişi; 214/214.
6. **V377 hash2 çapraz-koşu karşılaştırması farklı hash örneklerini
   karşılaştırıyordu** → Y102 girdi-bölgesi doğrulaması.
7. **Bytecode fazında ESI post-increment** — yüklemesi esi_log−1'de (slot fazında
   pre-dec, yüklemesi esi_log'da) → faz-bazlı adres kuralı.

## FAZ TABLOSU (V379 sonu — V378'den değişenler kalın)
| Katman | Singularity | Mobware |
|---|---|---|
| PE + LZMA/PACK (statik) | %100 | %100 |
| Ortam + 6 HG kapısı | %100 | %100 |
| Bütünlük mimarisi | %98 | %100 |
| Bütünlük GEÇİŞİ (bu kopyada) | imkânsız — **çatlak ≥2 bayt KANIT** | **doğal geçiş kanıtı + el-sıkışma sözleşmesi tam** |
| Statik imaj + VM giriş | %90 | %90 |
| Handler taksonomisi | %80 | **%88** (50 semantik şekil × 130 kopya; iki faz kuralı) |
| OEP | %100 | %100 |
| Uygulama profili | %94 | %94 |
| Uygulama import mekânizması | %95 | **%97** (rebuild ÜRETİLDİ + BULUNAMADI-tolerance kanıtı) |
| Anahtar-zinciri tam modeli | — | **%100** (iki faz da 575/575 statik; reset bağışıklığı) |
| VIP statik devirt | %45 | **%70** (kripto çekirdek kanıtlı; akış-kaldırma kaldı) |
| hash2/app-check katmanı | **%96** (çatlak ≥2 bayt; sentinel dışlaması) | **%100** (saf statik; artefakt çözüldü) |
| Runtime deşifre + IAT rebuild | statik yol **%85** (tablo üretildi) | aynı |

## TAM RE KALAN YÜZDE (V379 revizyonu)
- **Anlayış/RE-intelligence: ~%96** (+2: delta modeli doğrula-düzelt döngüsü
  kapandı, hash2/app-check determinizmi kanıtlandı, el-sıkışma sözleşmesi
  parametre düzeyinde çözüldü).
- **Tam yeniden-inşa (çalışan unpacked DLL): ~%82-84** (+4: IAT rebuild tablosu
  ÜRETİLDİ; anahtar/devirt çekirdeği kanıtlandı → unpacked akışın kritpto-bağımlı
  kısımları artık üretilebilir). Kalanlar: (1) handler-akış kaldırma (ja-bayrak
  modeli) — devirt'in son katmanı; (2) host/enjektör bağlamı — bu kopyada yapısal
  olarak yok (sözleşme biliniyor: EDX=hash2, ESI=slot, tek-yönlü); (3) SING
  tarafında tasarım akışı geri-üretilemez (≥2 bayt bilinmeyen çatlak).
- **Bu kopyada birebir çalışma (crack-geri-alma): MOB imkânsız DEĞİŞMEDİ ama
  verdict tek-yazmaç yamasıyla geçiyor; SING imkânsız + çatlak ≥2 bayt kanıtı.**

## SIRADAKİ ADIMLAR (V380 önerisi)
1. **Handler-akış kaldırma (devirt son katman)**: dispatch sonrası koşullu
   dallanmaların (ja/cmp edi,edx) junk-bayrak modellemesi → EBP→site haritası
   çakışmalarının çözülmesi → saf-python YÜRÜYÜŞ (ring'siz) slot+bytecode fazları.
2. **Bayt-adımı anahtarlı/dword anahtarsız ayrımının genelleşmesi**: segment-hash
   fazı (#123.2M-#128.0M kör pencere, ~4.8M talimat) aynı motorla dilimlenirse
   bütünsel VM akışı statik olur — hangi faz hangi bölgeyi hash'liyor haritası.
3. **IAT rebuild'in üretime bağlanması**: devirt çıktısındaki çağrı-yerlerinin
   tabloya bağlanması (ilk 3 doğal çözümleme zaten bağlı).
4. **El-sıkışma sözleşmesinden mini-host v2**: ret yerine parametreleri tüketen
   ve DLL ihracatlarını çağıran stub-host (export tablosu UNPACKED imajda mevcut
   — çağrı tetiklemesi kalan ~516 ismi canlı çözer).
5. SING: iki-bayt çatlak taraması (4.017² /2 × değer çiftleri — paralel/
   buluş-ortası gerekli; maliyet/yarar değerlendirmesi yapılmadan başlanmasın).
