# DURUM RAPORU V413 — SING 197 BÖLGE CRC-KANITLI TAM LİSTE (MOB'LA AYNI SAYI — AİLE YASASI) · GİZEMLİ FAZIN VM MİMARİSİ ÇÖZÜLDÜ (ESP=AKIŞ İMLECİ, ÜÇ PARALEL AKIŞ BANKASI) · TSC HÜKÜMDEN BAĞIMSIZ KANITLANDI

**Tarih:** 6 Aralık 2026 · **Önceki:** V412 (GitHub fac9acb..38c6fb2)
**Hedef (kullanıcı V413 önerisi):** (1) kaskad VM-programı deşifresi → hüküm kaynağı
+ bypass; (2) bypass denemesi (post-OEP kapısı); (3) SING bölge listesinin CRC-kanıtlı
tamamlanması; (4) bölge 10-197 parametre kaynakları; (5) orijinal dosya insan-oturumu.
**Talimat:** "full devam + nereler eksikse nereler geliştirilmeliyse devam".

---

## ÖZET

Beş koşu (v413k1 127.5M→doğal bitiş + k2 120.55M + k3 TSC=0.75 + k4 TSC=8 + k5
tam-döngü izi) + statik dalgalar. Turun başlıkları:

**(A) SING = TAM 197 BÖLGE, İMAJIN %99,90'I CRC-KANITLI — MOB'LA AYNI BÖLGE SAYISI
(Görev 3 KAPANDI — tarihi ilk):** [0x2f78ec] yuvasunun imzaları keşfedildi:
bölge CRC'si @EIP 0x10b4988e, sonraki bölge tabanı @EIP 0x10549235. s2 (tam pencere
[100k, 119.7M]) + s3 ([63.75M, 142.75M]) yaz_pencere'lerinden 197 (taban, CRC) çifti
çıkarıldı; uzunluklar STATİK KOŞAN-CRC taramasıyla çözüldü (motor: poly 0xEDB88320,
init=0, final-NOT — v413_3a'da bölge-3'le kanıtlandı; süpürme hızı 17 talimat/bayt
üst sınırı taramayı hızlandırdı). **SONUÇ: 197 benzersiz bölge, birleşim
7.273.450 bayt = 7.280.640 baytlık runtime imajın %99,90'ı.** Dev bölge kesin uzunluk:
0x1078a78c × **3.208.589 B** (CRC 0x61a8983d). s1'in 32 bayt-kesin bölgesiyle çapraz
doğrulama **31/31 birebir** (32.'si dev bölge — CRC'si #63.75M'de yazılmış).
**MOB da 197 bölge süpürüyor (197 crc_write) — İKİ DLL DE TAM 197 BÖLGE: aile
bölge-sayısı yasası.** V412'nin "~125 bölge" tahmini düzeltildi.

**(B) GİZEMLİ FAZIN VM MİMARİSİ ÇÖZÜLDÜ (Görev 1 — yapısal deşifre):** MOB'un iki
GMFN arasındaki 6.93M-talimat fazı (#120.55M-#127.48M) tamamen haritalandı:
- **Alt-faz 1** (#120.55M-#123.25M, 2.7M talimat): ~20 küçük şifreli akış segmenti
  (~30KB; 0x10569940, 0x10571cd0, 0x1059c1e0, ... 0x10becc00 — 0.7-2.5KB'lik bloklar) yürünür.
- **Alt-faz 2** (#123.25M-#127.3M, 4.05M talimat): **ÜÇ paralel (dword,byte)-kayıt
  akış bankası** sabit tempoda okunur (500k başına ~7.750 okuma):
  **A**=[0x10702d40, 0x10703350) 1.552B≈310 kayıt · 49.027 okuma;
  **B**=[0x10b86200, 0x10b86510)+[0x10b865c0, 0x10b86680) 976B;
  **C**=[0x1057cee0, 0x1057d1e0)+[0x1057d290, 0x1057d350) 960B;
  **D**=[0x10607a70, 0x10607b80) 272B. Hepsi V410 tanımlayıcı-akış 5-bayt kayıt
  formatında; ~127 döngü iterasyonu × ~230 kayıt; dword:byte = 2:1 (V409 gramer oranı).
- **VM YAZMAÇ ROLLERİ TAKAS EDİLMİŞ: ESP = AKIŞ İMLECİ** (kayıt başına +4/+1 ilerler;
  izde ESP=0x10702f55 = akış-A içi görüldü), ESI/EBP = VM yığın yuvaları (0x2f7xxx).
  Fetch'ler `[esp+küçük-ofset]` polimorfik dönen sitelerde (~26 site / 5.000 talimat;
  `lea eax,[esp+0x60]` 39×/5k). Anahtar: EBX 161.725 kez değişir (1.913 polimorfik
  yazan-EIP; ~1.8 güncelleme/adım = bayt+DWORD XOR'u — V409 yasası).
- M2/M3 sonuç yuvaları (0x2f7100-0x2f710c) faz boyunca 50k+ kez yazılır ve içlerinde
  **akış işaretçileri** taşır ([0x2f710c]=0x1057d291 = akış-C uydusu adresi!).

**(C) TSC DİFERANSİYELİ — HÜKÜM TSC'YE DUYARSIZ (Görev 2 adımı):** V413k3 (TSC=0.75
"fast") ve k4 (TSC=8) koşuları: mesaj her ikisinde de "File corrupted!" — ama YOL
kaymaları informative: **k3:** SVM'de +12.882 → **+46.592'de sabitlenir ve süpürme +
gizemli faz boyunca (127M talimat) DEĞİŞMEZ** → M3 penceresinde -7.200 → mesaj +40.632.
**k4:** +3.572/+28.982 → +2.736 sabit → -11.484 → +7.616. Yani (a) TSC değerleri VM
döngü sayılarını etkiliyor (SVM + M3 penceresi + mesaj makinesi), (b) ama hüküm üç
çarpana da (0.75/4/8) aynı — **hüküm TSC-eşiği değil** (V375'in yavaş çarpanlarıyla
birleşik: dört çarpan, aynı hüküm). Fazda 10 rdtsc okuması envanterlandı; kritik olanı
**0x10BE1949 üçlüsü: faz-başı (#123.216M) + kalibrasyon (#123.219M) + faz-sonu
(#127.466M)** — zamanlama öz-denklemi yapısı; yol-değişimemesi mutlak-eşik olmadığını
gösteriyor (değer VM durumuna akıyor).

**(D) MOB BÖLGE 10-197 PARAMETRE KAYNAĞI — 400B'LIK ŞİFRELI TABLO (Görev 4 yapısal
cevap):** v413k2'nin IMGSZ=1 NPZ'si (6.072.718 kayıt) süpürme coğrafyasını verdi:
94 veri-yürüyüşü (≥100B); **DEV bölge [0x1078a33b, 0x10b4501d) = 3.910.883 bayt,
#29.4M-#91.9M arasında okundu** (~16 talimat/bayt — SING'in 17'siyle aile-tutarlı).
Yürüyüş-dışı 1-bayt okumalar (=parametre fetch'leri) tek noktada yoğun:
**[0x10741180, 0x10741310) — 400 baytlık tablo**, 16B bloklar halinde, okuma sayıları
**125'in katları** (500/375/250/125). Bölge tabanlarının imajda düz-metin varlığı:
**0/197** (hepsi şifreli/hesaplanmış). SING aynası: dört geçiş akışı
(0x10ae344f/0x10603f6a/0x10baeb49/0x1060491c) da tamamen şifreli (kanıtlı-197-tabanla
dword eşleşmesi 0). Bölge geçişinde EDI tanımlayıcı-akış tabanını (0x106f10dc) sabit
tutar; parametre imleci ESP-tabanlı — dword-fetch'ler IMGSZ=1 dışında (k5 iziyle).

**(E) DETERMİNİZM 3. KEZ + ORTAM:** Doğal bitiş #128,178,817 üçüncü kez birebir
(unicorn 2.1.4 sürüm geçişi sonrası bile — duman testi LocalAlloc #59,079
argümanlarıyla birebir). Sandbox yenilenmesi (eksik 61 modül + binaries eski konumdan
geri yüklendi; emulator bayt-bayt aynı). Joe Sandbox 1413717 yine 403-duvarlı
(genel erişim açık) — Δk insan-oturumu gerektirmeye devam ediyor (Görev 5).

**(F) K5 TAM-DÖNGÜ İZİ — DÖNGÜ YAPISI KESİNLEŞTİ (Görev 1 devam):** 120.000
talimatlık tam yazmaç izi (#123.3M+) + akış-A IZP (9.925 tetik × 40 talimat) +
oku_pencere (50.579 akış-A okuması, tüm faz). Sonuçlar:
- **DÖNGÜ = TESTERE-DİŞİ:** akış-A konumu [390, 1537) penceresini (229 kayıt)
  yürür ve başa döner — **126 büyük geri dönüş = 127 tam yürüyüş**; her yürüyüş
  ~33 bin talimat. (İlk yürüyüş 640k talimat — kalibrasyon/init fazı dahil.)
- **VM adım çıkarımı çalıştı** (v413_6a/6c borusu — V409 gramer uyarlaması):
  120k izden 1.433 adım (~83 talimat/adım); XOR 4.049 + ANAHTAR 3.970 (~2/adım —
  bayt+dword anahtar XOR'u ✓); çözülmüş dword'ların çoğu DEĞER (tekrarlı sabitler:
  0x603D67 ×20, 0x73CB1 ×20, 0x1495 ×16...), geçişler azınlıkta.
- **Döngüde bellek-ADD YOK** (120k izde sıfır `add [mem]`) → hüküm ADD-biriktirici
  deseniyle DEĞİL — değer-akışı semantiği (V409 "karar değerlerde" yasası).
- **AKIŞLAR SÜPÜRÜLEN BÖLGELERİN İÇİNDE:** akış-A tabanı 0x10702d40, süpürme
  bölgesi-15 [0x107023dd, ...) içinde — akış verisi de CRC'lenip sonra ÇALIŞTIRILIYOR.
- Yazmaç-rolleri site-bazlı döner: bazı fetch sitelerinde ESP=akış imleci
  (0x10702f55), bazılarında ESP=gerçek yığın (0x2f705c) + ECX=akış adresi —
  polimorfizm yazmaç-atamalarına kadar iner.
- M2/M3 alanı (0x2f7100-0x2f710c) izp parçalarında 415/409/334 yazımla en sıcak —
  değerler akış işaretçileri (0x1057cee7 = akış-C+7) + VM durumu; temiz sayaç yok.

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| SING bölge sayısı (CRC-kanıtlı benzersiz taban) | **tam 197** (= MOB 197 crc_write) |
| SING birleşim kapsama | **7.273.450 / 7.280.640 B = %99,90** |
| SING dev bölge | **0x1078a78c × 3.208.589 B (CRC 0x61a8983d)** — kesin |
| SING CRC motor formülü | **poly 0xEDB88320, init=0, final-NOT** (bölge-3: 0x66ca7cfc birebir) |
| s1 çapraz doğrulama | **31/31 birebir** (32. = dev, CRC @#63.75M) |
| Gizemli faz akış bankaları | **A 310 kayıt / B+C+D ~200 kayıt — hepsi (dword,byte) 5B** |
| ESP akış imleci | **ESP=0x10702f55 (akış-A+533) — kayıt başına +4/+1 ilerler** |
| Akış-lar imaja yazım | **0** (öz-değiştiren akış yok) |
| TSC=0.75 (k3) | mesaj AYNI; yol: SVM +12.882 → **+46.592 sabit (127M)** → M3 -7.200 |
| TSC=8 (k4) | mesaj AYNI; yol: +2.736 sabit → M3 -11.484 → mesaj +7.616 |
| rdtsc envanteri (faz) | **10 okuma; 0x10BE1949 ×3 (baş+kalibrasyon+son)** |
| MOB dev bölge yürüyüşü | **3.910.883 B, #29.4M-#91.9M (~16 insn/B)** |
| MOB param tablosu | **[0x10741180, 0x10741310) 400B; blok okumaları 125'in katları** |
| MOB taban düz-metin | **0/197** (SING akış dword'ları da 0/197) |
| Determinizm (4 koşu) | **#128,178,817 birebir** (k1 = k5 = v411k1 = v412k1) |
| Döngü yapısı (k5) | **testere-dişi: [390,1537) penceresi × 127 yürüyüş (~33k talimat/yürüyüş)** |
| Döngüde bellek-ADD | **0** (120k izde) — hüküm ADD-biriktirici değil |
| VM adım oranı (k5 iz) | **~83 talimat/adım · 2 anahtar-XOR/adım (bayt+dword)** |
| Akış-A ↔ süpürme bölgesi | **akış-A ⊂ bölge-15 [0x107023dd,...) — akış verisi CRC'lenip çalıştırılıyor** |
| Joe Sandbox | **403** (duvar; google 200) |

---

## DÜZELTMELER (bu tur)

1. **"SING ~125 bölge / ~%93-100" (V411/V412 tahminleri)** → tam **197 bölge /
   %99,90** CRC-kanıtlı; dev bölge ~3.4M tahmini → kesin 3.208.589 B.
2. **"Süpürmenin CRC yazımları yalnız [0x2f7b58] crc_write kanalından izlenebilir"
   (örtük V411 varsayımı)** → SING'de [0x2f78ec] @0x10b4988e imzası + statik
   koşan-CRC uzunluk çözümü = tam liste kanıt yöntemi (MOB'a da uygulanabilir).
3. **"Gizemli faz = bilinmeyen kara kutu" (V412)** → üç paralel akış bankası +
   20 segment + ESP-imleç mimarisi çözüldü; faz TSC-yol-duyarlı ama hüküm-duyarsız.
4. **"rdtsc yalnız karar penceresinde" (V412 1g izlenimi)** → 10 okuma fazın
   her yerine dağılmış; 0x10BE1949 faz-sarıcı üçlüsü envantere girdi.

---

## TAMAMLANMA ANALİZİ (V412 modeli güncellemesi)

| DLL | V412 | **V413** | En büyük açık |
|---|---|---|---|
| MOB | %73,8 | **%74,6** | post-OEP payload (%20 ağırlıkta %0) |
| SING | %63,6 | **%65,1** | payload (%25 ağırlıkta %0) |
| **GENEL (bileşen-ağırlıklı)** | %~69,7 | **%70,0** | payload bloğu + hüküm kaynağı |

Kalanlar (önem sırasıyla): (1) post-OEP payload — iki DLL, ~%23 — bypass = hüküm
kaynağı; (2) MOB hüküm kaynağı — k5 iziyle VM-program deşifresi (~%3); (3) statik
üretim — akış coğrafyası + param tablosu çözüldü, kayıt-çözümü kaldı (~%3); (4) SING
kapı izleme (~%2); (5) orijinal dosya insan-oturumu (~%2); (6) canlı protokol (~%2);
(7) ikinci SING adayı (~%1). Bileşen tablosu: `v413_tamamlanma_analizi.json`.

---

## TESLİMATLAR

- `DURUM_RAPORU_V413.md` (bu dosya) · `v413_kritik_bulgular.json` ·
  `v413_gorev_ciktilari.json` · `v413_sing_bolge_listesi_final.json` (197 bölge
  tam liste) · `v413_tamamlanma_analizi.json`
- Emülatör çıktıları: work/v393 (k1 KEYLOG/IMGRING2/SAYFAHARITA/tamiz · k2 NPZ 6M
  kayıt + keylog 276k · k3/k4 TSC diferansiyelleri · k5 tam-döngü izi 120k + IZP)
- Betikler: v413_1b-1k (faz analizi) · v413_3a-3d (SING bölge kanıtı) ·
  v413_4a-4e (param kaynakları) · v413_5a/5b/6b (teslimat) · v413_6a (VM adım borusu)
  · koşular: v413_kosu_k1-k5.sh
- `Yontemler.md` → **Y274+** · `TotalGuided.md` → V413 bölümü

---

## SIRADAKİ ADIMLAR (V414 ÖNERİSİ)

1. **Hüküm kaynağının kapanışı:** k5 tam-döngü izinden VM adım dizisi
   (v413_6a borusu) → hüküm karşılaştırması/biriktiricisinin kimliği → bypass noktası.
2. **Bypass (post-OEP kapısı):** hüküm değerinin yaması (REGPATCH/MEMPATCH/SYNC) veya
   VM-dal çevirme — V375'in konum-diverjansı dersine göre: tek-değer zorlama yerine
   TUTARLI durum üretimi (akış kayıt çözümünden tasarım-değerleri türetme).
3. **Param tablosu kayıt-çözümü:** [0x10741180+) 400B tablo + ESP-imleçli dword
   fetch'lerin iz-pencere yakalanması → 197 bölgenin (taban, uzunluk, beklenen-CRC)
   statik üretimi (SING yöntem-analizin MOB aynası).
4. **SING kapı öncesi karar penceresi:** NtRaiseHardError'ı besleyen yuva zincirinin
   izlenmesi (MOB M2/M3-sonrası aynası).
5. **Orijinal dosya insan-oturumu:** Joe Sandbox 1413717 + metin2resources → Δk.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
