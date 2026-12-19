# DURUM RAPORU V417 — SING İNİŞ MODELİ (Y298): MOB FORMÜLÜYLE BİREBİR · 1-BAYT + 2-BAYT SINIF KAPANIŞLARI BOŞ (POZİTİF KONTROLLÜ) · DAĞITIM-SAPMA KANITI (RUN A) · BÖLGE-FAZ ÜRETİMİ İCRA DÜZEYİNDE DOĞRULANDI (10.300 BİREBİR) · 7 İZ-PİNLİ MOTOR DÜZELTMESİ

**Tarih:** 6 Aralık 2026 · **Önceki:** V416 (GitHub 925d7a8..3d57709 + c53c692)
**Hedef (kullanıcı V417 önerisi):** (1) orijinal dosya operasyonu; (2) SING ≤2-bayt
sınıflarının kesin taraması (Δk_sing kapanışı); (3) SING iniş-modeli aynası (Y293
transferi); (4) bölge-faz param üretiminin VM emülasyonu; (5) MOB 3-bayt kesin
taramasının tamamlanması (survivor-chunk).
**Talimat:** "full devam — neresi eksikse nereler geliştirilmeliyse nereler
tamamlanmalıysa ne yapılması gerekiyorsa devam".
**Not:** Ortam üçüncü kez geri döndü (pip paketleri yine silindi; work/v378 ham
koşu verisi KAYBOLDU — GitHub arşivinde rapor var, ham veri yok). Her şey geri
yüklendi; V416 teslimat iddiaları bağımsız yeniden üretildi (2b: delta 819/819
+ k birebir; 2d: 19/19 + 7/7 MEMPATCH yörüngeleri).

---

## ÖZET

Üç yeni analiz dalgası (2a/2b vektörel derleyici + 3a iniş modeli + 4a/4b
emülasyon) + üç arka plan koşusu (run A zemin gerçekliği + 4b çift shard) +
arşiv denemesi. Turun başlıkları:

**(A) SING İNİŞ MODELİ TÜRETİLDİ — MOB'LA BİREBİR AYNI KAPALI FORMÜL (Y298,
Görev 3):** Tam izden (v414s3) EBP yörüngesi çıkarıldı ve model kapatıldı:
**EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ iniş-adımları] — 818/818, sıfır ihlal**
(MOB: 360/360 aynı formül). 517 iniş adımı, iniş noktaları 820/820 imaj-içi;
model bölge-faz CRC süpürme penceresinden (adım 793→795) geçişte de sürekl.
**Dağıtım anatomisi keşfedildi:** `add ebp, <dönüşmüş-fetch=delta>; jmp ebp`
(veya `push ebp; ret` varyantı) — iniş = göreli zıplama; **delta HEM anahtarı
HEM inişi besler (çift-besleme)**. Y293 transferi TAM BAŞARI: iniş grameri
aile-yasası.
- Ders (sütun eşleme): iz formatında p[9]=EBP, p[7]=EDI — ilk analiz yanlış
  sütunla "yığın-dilbilgisi" sanıyordu; `add edi,4` ile yakalandı. Boru-kayması
  dersinin (Y294) iz-hali: her eşleme bağımsız doğrulanmadan model kurulmaz.

**(B) ERKEN YAMA GERÇEK YÜRÜYÜŞÜ İLK ADIMDA SAPTIRIYOR (Y301, run A):**
MEMPATCH 0x1070e200: 0x30→0x95 @#141.198.249 (yürüyüş başı — en sert test).
Sonuç: gerçek koşunun ilk yazıcısı #141.198.271 EBX=0xefedabc4 (= reset⊕δ₀(yamalı)
— model öngörüsü birebir ✓), **sonrasında #143.869.819'a kadar hiç EBX değişimi
yok** (crash yok — kontrol akışı dağıtımdan tamamen saptı). Motor k_A=0x9581b41c
saf karşıolgusal. Anlam: **iniş-budası = fiziksel geçerlilik filtresi** (MOB
metodolojisiyle özdeş; s1'in FETCH-UNMAPPED çöküşü @0x32ae14b6 ile tutarlı).

**(C) SING 1-BAYT SINIF KAPANIŞI: BOŞ (Y299, Görev 2a):** 2606 baytlık atfüzyon
uzayının TAM 1-bayt taraması (664.530 aday) — v416_2b motorunun vektörel aynası
(tam-program derleyici; iz-geçişi dondurma planı yapısal türetimle — sessiz
dondurma keşfi: gecis sözlüğüne yazmaç değişmediyse KAYDEDİLMİYOR):
- **Budasız (saf Δk=0x862a063d): 0 hit / 664.530**;
- **İniş-budalı: 0 hit** — 661.178 aday iniş denetiminde öldü (%99,5), 3.352
  bitirdi;
- Kontroller: s1 k-uzantısı 0x031244e6 ✓ · s2 0xd2de0f0d ✓ · yamasız
  0x8128c1fc ✓ · derleyici↔skalar 0 uyumsuzluk.
- **Sonuç: Δk_sing tek baytla açıklanamaz — sınıf ≥2-bayta kaydı.**

**(D) SING 2-BAYT SINIF KAPANIŞI (İNİŞ-BUDALI): BOŞ (Y300, Görev 2b):**
C(2606,2)×255² ≈ 2,2e11 uzay, iniş-budası ile **2,08 milyar fork şeridine**
indi — **927 saniyede TAMAMLANDI: 0 hit** (3,65 milyar sonek şerit-adımı).
- **Pozitif kontrol:** s1+s2 bileşik 2-bayt yama (0x1070ec00:0x5A +
  0x1070ec23:0x5A → k=0x8704a541, skalar doğrulamalı) TEK hit olarak bulundu —
  çift-yama tabloları, fork mekanizması, sonek ve k-denetimi kanıtlı;
- Budalı gücün ölçümü: ilk inişte ~%95,4 ölüm (sürükleme tam-32-bit rastgele →
  P(iniş∈imaj)≈%4,6) — seviye-2 ortalama ömür ~2 adım;
- **Kalan: budsız (saf cebirsel) kapanış** ~5,8e11 şerit-adım (~40 CPU-saat;
  beklenen ~50 cebirsel çözüm — 2,2e11/2³² — ama tamamı dağıtım-sapmalı =
  gerçekleşemez) — V418 kontrol-noktalı arka plan işi.
- Birleşik sonuç: **Δk_sing'in gerçekleşebilir ≤2-bayt açıklaması YOK.**

**(E) BÖLGE-FAZ PARAM ÜRETİMİ İCRA DÜZEYİNDE DOĞRULANDI (Y302, Görev 4):**
İz-güdümlü replay: IV @#546.900 (T1 iz yazmaçları) + 84-bayt tohum (ilk-kapsayan
okuma disiplini) → v380 saf-Python motoru ile #547k-557k penceresinin oynatımı,
**her talimatta 8 yazmaç + EIP izle karşılaştırmasıyla**:
- **10.301 talimat · 10.300 birebir · SIFIR sapma;**
- **Üç param de üretildi ve birebir çıktı:** boyut=0x4559 @#551.260 ✓ ·
  crc=0xba42e463 @#552.959 ✓ · bas=0x105d9984 @#556.432 ✓;
- İki-yuvalı yığın makinesi icra teyidi: boyut yuva₀=0xa08f1a82 (V416
  geriye-dilim girdisi ile birebir!) · crc yuva₀=0x45ad0808 ✓ · bas
  yuva₀=0x5d9984 (+0x10000000 imaj-tabanı sabiti icra-teyitli) · ISA operasyon
  sayısı: 330 MOV-yuva + 334 NOT.

**(F) V380 MOTORUNA 7 İZ-PİNLİ/ÖLÇÜM-PİNLİ DÜZELTME (Y303) — yeni ISA bilgisi:**
1. ROL CF yazar: kaynak (bits-g). biti (@#547.043 sbb sapmasıyla pinli);
2. ROR CF = kaynak (g-1). biti;
3. CWD (66 99) unicorn/qemu: **DX←sext(AX), EDX üst-16 KORUNUR** (@#547.112:
   0x104009c4→0x10400000);
4. **16-bit SHLD/SHRD tanımsız-sayı bölgesi: değer YAZILIR, yön TERSİNE döner,
   sayı=32-c** (unicorn 32×2 doğrudan ölçüm: shld ax,sp,0x17 ≡ shrd ax,sp,0x09
   → 0x3259; çift-döndürme sarması; T1 @#547.663 iz-pinli) — V381'in
   "16-bit'te değer yazılmaz" ölçümü düzeltildi;
5. LAHF bit-5 (0x20) SIFIR okunur (@#551.252: AH=0x17, 0x37 değil);
6. RCL CF = v'nin (bits-g2). biti (@#552.484: rcl eax,0xdf);
7. CBW tüm AX'i yeniler — AH yok olur (@#553.854).
Düzeltmeler olmadan pencere 144 talimatta sapıyordu; sonuç 10.300 birebir.

**(G) MOB 3-BAYT KESİN TARAMASI — SURVIVOR-CHUNK + KONTROL-NOKTASI (Y305,
Görev 5):** v417_1a: sonek-replay'ler kuyrukta toplanıp aynı-j gruplarında tek
partide oynatılıyor; her seviye-1 dalı bağımsız iş birimi (JSONL kontrol-noktası
— sandbox geri-dönüşümüne dayanıklı); 2 shard. **Ölçülen hız 5,85e7
şerit-adım/sn** (v416_4c: 3,5e6/sn — **17× iyileşme**). m1 pozitif kontrolü
yeniden GEÇTİ (tek hit 0x10615b67→0xe3). Sınıf-A (aynı-fetch 3'lüler, 92 birim)
tamamlandı — 0 hit; sınıf-B/C sürüyor (~1,3e10 şerit-adımı tarandı, 0 hit).

**(H) ARŞİV — ÜÇÜNCÜ TURDA DA ENGELLENDİ (Y304, Görev 1):** Ana sunucu
archive.org (207.241.224.2): bağlantı reddi (HTTP 000 — sandbox politika teyidi,
üç tur üst üste). ia-sunucuları (ia801605/ia801504): **HTTP 429** (IP-temelli
kısıtlama — 3 deneme/3 dk, farklı dosyalar). Metadata API çalışıyor (WebFetch):
8 parça + stub MD5'li teyit (1a=4c39218f..., 349.413.248 B; stub=9cbaa99a...,
586.362 B; sunucu=ia801605, dizin=/15/items/metin2-clients). Operatör listesi
anında indirilemeye hazır. **Ortam dersi:** work/v378 ham koşu yapıtları geri
dönüşümde kayboldu (GitHub arşivinde raporlar + kritik bulgular VAR, ham iz
YOK) — bundan sonra ham koşu çıktıları da arşive.

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| SING iniş modeli | 818/818 · 517 iniş · 820/820 imaj-içi · süpürme sınırından sürekl |
| Dağıtım anatomisi | add ebp,delta; jmp ebp / push ebp;ret — delta çift-besleme |
| Run A (erken yama) | ilk yazıcı birebir (reset⊕δ₀ ✓) → sonra iz BOŞ — sapma kanıtı |
| Vektörel derleyici | 0 uyumsuzluk (819 adım × 12 şerit) · s1/s2/yamasız kontroller ✓✓✓ |
| Sessiz dondurma | gecis kaydı yazmaç DEĞİŞMEDİĞİNDE eksik — yapısal plan türetildi |
| 1-bayt kapanışı | 0 hit / 664.530 (budasız) · 0 hit (iniş-budalı, %99,5 ölüm) |
| 2-bayt kapanışı (budalı) | 0 hit · 2,08e9 fork · 3,65e9 şerit-adım · 927 sn |
| 2-bayt pozitif kontrol | s1+s2 bileşik TEK hit (k=0x8704a541, skalar doğrulamalı) |
| Bölge-faz emülasyonu | 10.301 talimat · 10.300 birebir · sıfır sapma |
| Param üretimi | boyut 0x4559 ✓ · crc 0xba42e463 ✓ · bas 0x105d9984 ✓ (üretim düzeyi) |
| Yığın yuvaları | yuva₀ girdileri V416 geriye-dilimle birebir (0xa08f1a82/0x45ad0808/0x5d9984) |
| v380 düzeltmeleri | 7 adet — 6'sı iz-pinli, 1'i unicorn 32×2 ölçümlü |
| 4b survivor-chunk | 5,85e7 şerit-adım/sn (17×) · m1 kontrolü ✓ · sınıf-A tamam 0 hit |
| Arşiv | ana: 000 (politik) · ia: 429 (kısıtlama) · metadata API çalışıyor |
| V416 yeniden doğrulama | 2b delta 819/819 + k birebir · 2d yörünge 19/19 + 7/7 |

---

## DÜZELTMELER (bu tur)

1. **İz sütun eşleme hatası (Y298):** İlk EBP analizi p[7]'yi okuyordu (=EDI) —
   "yığın-dilbilgisi" sanılan yapı EDI'nin akışıydı. `add edi,4` talimatıyla
   yakalandı; p[9]=EBP ile model türetildi. Ders: sütun eşlemesi talimat
   düzeyinde çapraz-doğrulanmadan modele dönüştürülmez.
2. **Vektörel derleyicinin dondurma planı:** Skalar motorun gecis SÖZLÜĞÜ
   eksik kayıt veriyor (yazmaç değişmediyse sessiz dondurma kayda geçmiyor) —
   derleyici planı yapısal türetimle kuruldu (adc/sbb/rcl/rcr bayrak-yoksunluk
   analizi + shld/shrd IMM-sayı denetimi). Çapraz-doğrulama 0 uyumsuzluk verdi.
3. **v380'ın 7 düzeltmesi (Y303):** Yukarıda (F). Her biri iz satırıyla
   veya unicorn ölçümüyle pinli; hepsi olmadan emülasyon 144/763/4.352/5.585/
   6.954 talimatta duruyordu — son durum 10.300 birebir.
4. **V416'ın "16-bit shld değeri yazılmaz" ölçümü düzeltildi:** Doğrudan
   unicorn ölçümü (32 sayı × 2 yön): değer YAZILIR ama yön tersine döner
   (sayı=32-c). Eski ölçüm muhtemelen hatalı kodlamayla yapılmıştı (ModRM
   rm/reg karışıklığı — bizim de başımıza geldi: 0xE4≠0xE0).
5. **v417_1a ilk launch zinciri:** arka planlaştırma `&` bağlanması yüzünden
   kontrol-koşusu zinciriyle birleşti; shard0 gecikti. Kontrol açıkça +
   ayrı komutla yeniden çalıştırıldı.

---

## TAMAMLANMA ANALİZİ (V416 modeli güncellemesi)

| DLL | V416 | **V417** | Değişim |
|---|---|---|---|
| MOB | %79,5 | **%79,9** | SVM gramer 97→98 (iniş modeli aile-yasası — iki diyalekt aynı formül) · Statik üretim 74→82 (param üretimi icra düzeyinde doğrulandı: 10.300 birebir, 3/3 param, ISA teyitli) |
| SING | %70,4 | **%70,9** | SVM 6.509 adım 93→96 (iniş modeli 818/818 + dağıtım anatomisi + iniş-budası) · Tanımlayıcı akışlar 58→60 (dağıtım zıplama biçimleri) · Atıf 90→93 (1+2 bayt kapanışları, pozitif kontrollü) |
| **GENEL (MOB %60 + SING %40)** | %75,9 | **%76,3** | +0,4 |

**Yapısal tavan notu:** SING Δk_sing sınıf kapanışı ≤2-baytta BOŞ çıktı —
hipotez uzayında kalan: (1) ≥3-bayt sınıfları (uzay C(2606,3)×255³ — iniş-budası
olmadan imkânsız, budamayla belki erişilebilir; ölçülen buda gücüyle V418
fizibilite); (2) Δk'nin atfüzyon DIŞINDA bir açıklaması (giriş-durumu/başka
bölge); (3) orijinal dosyanın bizzat karşılaştırılması (ağ engeli). MOB tarafı:
4b kesin taraması sınıf-B/C'de sürüyor (kontrol-noktalı); bitince MOB 3-bayt
sınıfı kapanır. Post-OEP payload hâlâ en büyük açık bileşen (MOB %10 · SING %8) —
orijinal dosya operasyonu bekliyor.
Bileşen tablosu: `v417_tamamlanma_analizi.json`.

---

## TESLİMATLAR

- `DURUM_RAPORU_V417.md` (bu dosya) · `v417_kritik_bulgular.json` (Y298-Y305)
  · `v417_gorev_ciktilari.json` · `v417_tamamlanma_analizi.json`
- Analiz çıktıları (work/v393): `v417_2a_sing_tekbayt.json` (1-bayt kapanışı +
  kontroller) · `v417_2b_sing_ikibayt.json` + `v417_2b_kontrol_sonuc.json`
  (2-bayt kapanışı + bileşik kontrol) · `v417_2b_fizibilite.json` ·
  `v417_3a_sing_inis.json` (iz-türetimi) · `v417_4a_bolge_emulasyon.json`
  (10.300 birebir + paramlar) · `v417_4b_shld_olcum.py` çıktısı ·
  `v417_ongoru_AB.json` (run A öngörüleri)
- Emülatör koşusu: work/v393 (v417A — erken-yama zemin gerçekliği, keylog 9
  kayıt)
- Betikler: v417_2a (vektör derleyici + 1-bayt) · v417_2b (2-bayt tarayıcı) ·
  v417_3a (iniş modeli) · v417_4a/4b (emülasyon + unicorn ölçümü) · v417_1a
  (4b survivor-chunk + checkpoint) · v417_5a (teslimat) · koşular:
  v417_kosu_A.sh · push_v417.py
- `Yontemler.md` → **Y298-Y305** · `TotalGuided.md` → V417 bölümü

---

## SIRADAKİ ADIMLAR (V418 ÖNERİSİ)

1. **4b kesin taramasının bitirilmesi:** sınıf-B/C birimleri kontrol-noktasından
   devam eder (geri dönüşümde kayıp yok); bitişte MOB 3-bayt sınıf kapanır.
2. **SING budsız (cebirsel) 2-bayt kapanışı:** ~5,8e11 şerit-adım —
   kontrol-noktalı arka plan işi (~40 CPU-saat); beklenen ~50 cebirsel çözümün
   gerçekleşebilirlik sınıflandırması (dağıtım-sapması hepsinde bekleniyor).
3. **SING ≥3-bayt fizibilitesi:** ölçülen iniş-buda gücüyle (%95,4/iniş)
   ağaç maliyeti modellemesi — MOB 3-bayt aynasının uzay ölçeklemesi.
4. **Bölge-faz emülasyonunun genişletilmesi:** pencere geriye/ileriye
   kaydırılarak (a) tam bölge LİSTESİ üretimi (döngü yapısı), (b) iki-DLL
   çapraz emülasyon (SING yürüyüş-içi üretim aynası) — IV/tohum yöntemi
   kanıtlandı, motor 7 düzeltmeyle sağlam.
5. **Orijinal dosya operasyonu:** operatör listesi hazır (ia801605 + MD5'ler);
   ağ politikası açılırsa anında; açılmazsa alternatif indirme yolları
   (proxy/yansı liste araştırması V418 kapsamı).
6. **Ham koşu çıktılarının arşivlenmesi:** work/v393 iz/keylog/olay dosyaları
   GitHub arşivine (v378 kaybının dersi).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
