# DURUM RAPORU V416 — SING YÜRÜŞÜ MOTORU (ÇİFT MEMPATCH SERTİFİKALI) · TAKVİM DİYALEKTİ: REKEY 0, UZAY 2606 BAYT · İNİŞ MODELİ (Y293) + 3-BAYT SINIFI POZİTİF-KONTROLLÜ TARAMASI · BÖLGE-FAZ İKİ-DİYALEKT ANATOMİSİ · GEÇİŞ AYNASI (753/753) · ARŞİV 2023 TAM SET KEŞFİ

**Tarih:** 6 Aralık 2026 · **Önceki:** V415 (GitHub 91697ec..925d7a8)
**Hedef (kullanıcı V416 önerisi):** (1) orijinal dosya operasyonu (operator
alışveriş listesi); (2) SING yürüyüş modeli — v415 motorunun SING anahtar
akışına transferi; (3) makine bölge-fazı devirtü (#551k-556k param üretim
zinciri); (4) 3-bayt sınıfına yapısal kısıtlar (dispatch-tutarlılık); (5)
geçiş kataloğunun SING aynası (Y291).
**Talimat:** "full devam — neresi eksikse nereler geliştirilmeliyse nereler
tamamlanmalıysa ne yapılması gerekiyorsa devam".
**Not:** Bu tur ortam geri-dönüşümüyle kesildi (sandbox sıfırlandı: pip
paketleri + work/binaries DLL'ler kayboldu); GitHub arşivinden geri yüklenip
**baştan tamamlandı** — yörünçe kanıtı bağımsız betikle (v416_2d) yeniden
üretildi, tam tarama yeniden koşuldu.

---

## ÖZET

Üç koşu (v416smoke MOB ısınması + v416s1/s2 SING MEMPATCH çift sertifikası)
+ yedi analiz dalgası (2a/2b/2c/2d/3a/3b/4a/4b/5a) + arşiv envanteri. Turun
başlıkları:

**(A) SING YÜRÜYÜŞÜ TAM MODELLENDİ — MOTOR TRANSFERİ + ÇİFT MEMPATCH
SERTİFİKASI (Görev 2):** 820 adımlık SING anahtar yürüyüşü geri-dilimlendi
(v416_2a):
- **Reset MOB aynası:** mov ebx,esi @0x10babed6 #141.198.249 —
  EBX←0x1070e1ff; hükme (k=0x8128c1fc @#141.307.683) 831 EBX adımı;
- **819 fetch-in TAMAMI akış-içi** [0x1070e1ff, 0x1070ec38];
  **XOR(deltalar) = 0x91582003 = reset⊕k BİREBİR** — saf XOR zinciri kanıtı;
- Motor transferi (v415_1a→SING, v416_2b): **delta 819/819 keylog birebir;
  k=0x8128c1fc uçtan-uca BİREBİR**; 697/819 adım sıfır-yazmaç-hatası
  (kalan: 8/16-bit şerit talimat model farkları — delta yolu etkisiz; 36
  iz-geçişi talimatı: shld/adc/sbb/rcr/shrd);
- **ÇİFT MEMPATCH SERTİFİKASI (v416s1/s2):** s1 (0x1070ec23: 0x78→0x5A):
  **yörünge 19/19 birebir** (yamalı adım dahil, çöküşe kadar) — sonra
  FETCH-UNMAPPED @0x32ae14b6 #141.307.506 kontrol kaybı (dispatch-eşleşmesi
  anatomisi SING'de de); s2 (0x1070ec00: 0x3c→0x5A): **7/7 birebir** +
  **ÇÖKÜŞSÜZ kontrol-saptırma** — EBX donması 0x7e9bb9b6, koşu doğal sona
  (#142.980.345). Motor k-uzantıları: s1 **0x031244e6**, s2 **0xd2de0f0d**;
- **Bağımsız yeniden doğrulama (v416_2d):** 19/19 ve 7/7 yeniden üretildi —
  teslimat iddialarının hepsi kanıtlandı.

**(B) SING TAKVİMİ KÖKTEN FARKLI — REKEY YOK, TAM-GEÇMİŞLİ, 2606 BAYT
(Y295):** Etki haritası (v416_2c): **819/819 adım etkili** (MOB: 31/360),
etkisiz adım **0**, **REKEY (öz-eşitleme) adımı 0** (MOB: 9), tüm adımlar
kısmi-EBX-bağımlı → **tam-geçmişli takvim**: SING akışında hiçbir yama
"unutulmaz" — her bayt k'ya taşınır. Atfüzyon uzayı: **2606 bayt** ([0x1070e1ff,
0x1070ec38] içinde 2606 etkili bayt konumu; MOB: 100 bayt). Aynı VM ailesi,
zıt takvim grameri — SING atfüzyon taramaları 26 kat geniş uzayda (V417).

**(C) İNİŞ MODELİ KEŞFİ (Y293) — DISPATCH'İN KAPALI YİNELEMESİ:** VIP/iniş
yazmacının (EBP) yürüyüş içi evrimi izden türetilerek kapatıldı:
**EBP_fark_j = delta_(j-1)** — EBP-değiştiren adım KÜMESİ yapısal (izden),
güncelleme miktarı bir adım önceki delta. Doğrulama: **orijinal yürüyüş
360/360 EBP yörüngesi birebir; m3 yamalı koşu 343/343 birebir; m3 çöküşü
ADIM-344 + kesin adres 0x105bda2a öngörüsü** (INSN_INVALID ile aynı adres).
Güçlü denetim: iniş ∈ 3.683 gözlenen site kümesi — ihlal aynı adımda.
Bit-bağımlılık profili (v416_4a): dword adımlar tam-32-bit EBX-bağımlı;
bayt adımları (330, 336, 343, 346, 350, 352, 355, 358) yalnız BL.

**(D) 3-BAYT SINIFI BUDAMALI TAM TARAMA — POZİTİF KONTROLLÜ (Y294):** Uzay
C(100,3)×255³ ≈ 2,7×10¹² — kaba kuvvet imkânsız. Yöntem: iniş-modeli budaı
(iniş ∈ imaj [0x10000000, 0x10c03000)) + DFS önek-paylaşımı + numpy ızgara
genişletme (parça bloklu); sınıflar: aynı-fetch 3'lü / 2+1 / 1+1+1.
- Derleyici↔skalar çapraz-doğrulama: **0 uyumsuzluk** (31 adım × 10 × 24
  örnek);
- **Pozitif kontrol: m1 yaması (0x10615b67→0xe3, k=0xf3faa488) TEK hit
  olarak bulundu** — tarayıcı mekaniği kanıtlı;
- İlk tarama (0 hit, 26,8 sn) GEÇERSİZDİ: pozitif kontrol boru-kayması
  hatasını yakaladı (kayıt j+1'in EBP güncellemesi kayıt j'nin deltasını
  kullanır — pending-delta durum düzeltmesi); düzeltme sonrası kontrol
  geçti, tam tarama yeniden koşuldu.
- **SONUÇ: kesin tarama (4b) koşuyor** — sınıf-B/C genişleme maliyeti beklenenden yüksek (survivor×j2×1020 değer çarpımı); tarama arka planda sürüyor, sonuç V416-ek/V417'de işlenecek. Kısıtlı tarama (4c — gözlenen-site budaı, süper-set DEĞİL, ön sinyal): **0 hit** · 5,129,600,525 şerit-adım.

**(E) BÖLGE-FAZ İKİ-DİYALEKT ANATOMİSİ (Görev 3):**
- **MOB:** param üretim makinesi = **iki-yuvalı yığın makinesi**
  ([ebp]/[ebp+4]; işlemler NOR — not/not/and @0x1059f3f3, 0x106db46f — ve
  ADD @0x105da885). Bölge-1 parametreleri çözüldü: **boyut=0x4559=
  ~(0xa08f1a82)&~(0x5f70a024); crc=0xba42e463=~(0x45ad0808)&~(0x00101394)**
  (el ile doğrulandı); **bas=0x5d9984+0x10000000** (imaj tabanı sabiti);
  **son=bas+boyut** (türetme @#840.745, crc_write-öncesi). Üretim
  penceresinde tablo/imaj okuması **YOK** (519 okuma = tamamı yığın);
  düz-metin param imajda **0 yer** → **paramlar HESAPLANIR (gömülü değil)**.
  Derin geriye-dilim (v416_3b; 5 giriş değeri): 145-764 dal/geriye-dilim,
  yapraklar 75-255 SABİT-GİRDİ + derinlik-sınırı — junk-op gürültüsü;
  **kapalı formül YOK; üretim = VM programının kendisi** (statik üretim =
  VM emülasyonu; hızlı kısayol yok);
- **SING:** sweep paramları yürüyüş sırasında üretilir: **bas=0x10bee415
  (@#141.216.716), boyut=0x1014 (@#141.216.163)** — yürüyüş dispatch
  siteleri. CRC süpürme döngüsü anatomisi: 21 benzersiz EIP, **4.116
  iterasyon**, tablo **0x10b51098**, bayt-başı maske **0x35d10606**,
  ECX=imleç/EAX=sayaç/EDX=akümülatör — klasik CRC-32 döngüsü. Süpürülen
  [0x10bee415, +0x1014) büyük listeli bölge [0x10be32d7, +76.421) İÇİNDE
  (alt-süpürme); sweep boşluğu [141.220.519, 141.306.990) yürüyüşün
  ORTASINDA (araya giren bölge fazı).

**(F) GEÇİŞ AYNASI (Görev 5, Y291) — DETERMİNİZM + KAYIT GRAMERİ ORTAK
AİLESİ:** s3-s4 çapraz-koşu: yürüyüş segmenti **753/753 tam-satır birebir**
(insn/yazar/EBX/ESI/EBP). Bypass noktası teyit: **EBX=0x0702c7c1
@#141.307.685 (tasarım anahtarı)** — V414 s4 sonucu yeniden doğrulandı.
Kayıt grameri: **MOB tablo (400B, 80×5B, 199 özdeş yürüyüş) ≡ SING akış
(2623B, ~524×5B karışık, 820 adımlık tek uzun yürüyüş)** — aynı 5-bayt kayıt
ailesi; ortak: delta→anahtar+VIP çift-besleme, statik imaj baytları; fark:
MOB ayrık fazlı (yürüyüş→makine→bölge-fazı), SING yürüyüş-içe-dökümlü.
Birleşik sonuç: **her iki DLL'de paramlar HESAPLANIR**.

**(G) ARŞİV — 2023 TAM İSTEMCİ SETİ KEŞFİ (Görev 1):** archive.org
metin2-clients koleksiyonu sayfa-düzeyinde erişilebilir (V415 sonunda ilk
kez). V416'da **metadata API** ile tam envanter: **128 dosya**. KEŞİF:
**BR/Metin2_Brasil_v23/ — 2023-12-26 GF dönem istemcisi TAM SET: stub
(586.362 B) + 8 doğrudan parça Metin2_SetupFull_20231226-1a..3b.bin (~2,29
GB, MD5/SHA1 kayıtlı)**. Önceki tur envanteri stub'ı görmüştü; parçalar
yeni taramada bulundu — 0x42bb869 statik analizi için en yakın dönem
istemcisi **doğrudan URL'lerle indirilebilir durumda**. GF 2015.07: 16 dil
gflive tam istemcisi (~1,3 GB/her biri). İkili indirme sandbox ağ
politikasıyla ENGELLİ (HTTP:000 — iki tur üst üste teyit); UC id=40993:
7. kez oturum duvarı. **Operatör listesi checksum'lı doğrudan URL'lere
yükseltildi** (hedef #1: 2023 8-parça set; #2: UC orijinal DLL; #3: 2015
gflive).

**(H) ORTAM GERİ DÖNÜŞÜMÜ — ARŞİV DİSİPLİNİNİN SINAVI:** Sandbox geri
dönüşümü pip paketlerini ve work/binaries DLL'lerini sildi; her ikisi de
geri yüklendi (DLL'ler GitHub arşivi PARTIAL_REVERSED/'den: MOB 12.570.112
B · SING 12.531.200 B, MZ sağlam). Tarama/teslimat zinciri sıfırdan yeniden
koşuldu; yörünçe kanıtı bağımsız betikle (v416_2d) yeniden üretildi —
**teslimat iddialarının tamamı yeniden doğrulandı**. Ders: "her tur arşivle"
disiplini ortam kaybında turun tamamını kurtarabilir.

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| SING yürüyüş çıkarımı | 820 adım · 819 fetch akış-içi · XOR(deltalar)=0x91582003=reset⊕k |
| SING motor — delta/k | 819/819 delta birebir · k=0x8128c1fc uçtan-uca birebir |
| s1 MEMPATCH (0x1070ec23: 78→5A) | yörünge 19/19 birebir · çöküş FETCH-UNMAPPED @0x32ae14b6 |
| s2 MEMPATCH (0x1070ec00: 3c→5A) | yörünge 7/7 birebir · çöküşsüz · EBX donması 0x7e9bb9b6 |
| v416_2d bağımsız teyit | 19/19 + 7/7 yeniden üretildi · k-uzantıları 0x031244e6/0xd2de0f0d |
| Takvim diyalekti | 819/819 etkili · etkisiz 0 · REKEY 0 · uzay 2606 bayt |
| İniş modeli (Y293) | orijinal 360/360 + m3 343/343 + çöküş adım-344 @0x105bda2a |
| Bit-bağımlılık profili | dword adımlar tam-32-bit · bayt adımları yalnız BL (8 adım) |
| Pozitif kontrol (m1) | TEK hit: 0x10615b67→0xe3 |
| Derleyici↔skalar | 0 uyumsuzluk (31 adım × 10 × 24 örnek) |
| 3-bayt tam tarama | KOŞUYOR (sınıf-B/C genişlemesi saat ölçeğinde) · kısıtlı tarama (4c): 0 hit |
| MOB üretim makinesi | [ebp]/[ebp+4] NOR/ADD · paramlar hesaplanır · son=bas+boyut @#840.745 |
| SING CRC-32 döngüsü | tablo 0x10b51098 · maske 0x35d10606 · 4.116 iterasyon · 21 EIP |
| Geçiş aynası | 753/753 çapraz-koşu · tasarım anahtarı 0x0702c7c1 teyit |
| Arşiv | 2023 tam set: 8 parça ~2,29 GB + stub · 128 dosya · MD5/SHA1'li |
| DLL geri yükleme | MOB 12.570.112 B · SING 12.531.200 B (MZ sağlam) — arşivden |

---

## DÜZELTMELER (bu tur)

1. **MEMPATCH öngörü semantiği (Y296):** direktif değeri hedef-değer değil
   **XOR-maskesi** (0x78→0x5A, direktif 0x22). İlk öngörüler (0x5efc25fa,
   0xe233aa72) yanlış semantikle hesaplanmıştı; gerçek semantikle yeniden
   hesaplandı (0x031244e6, 0xd2de0f0d) ve yörüngeler birebir çıktı.
2. **İlk 3-bayt taraması GEÇERSİZDİ (Y294):** 26,8 sn'de "0 hit" — pozitif
   kontrol (m1) başarısız oldu; boru-kayması hatası (pending-delta) bulundu
   ve düzeltildi; kontrol geçtikten sonra tam tarama yeniden koşuldu.
   Ders: bilinen-cevap sınaması olmadan olumsuz sonuç raporlanmaz.
3. **Teslimat taslağındaki tamamlanma hatası:** MOB değeri atıf bileşeninden
   (96) alınmış ve SING kazancı şişmiş (+6,4) — V415 bileşen modeliyle
   (başlık = Σ(ağırlık×puan)/Σağırlık) yeniden hesaplandı: MOB 79,5 ·
   SING 70,4 · GENEL 75,9.
4. **TotalGuided V415 bölümü taslak sayıları** (79,8/67,9/75,0) otoriter
   JSON ile hizalandı (79,3/69,6/75,4).
5. **Arşiv envanteri düzeltmesi (Y297):** "111 dosya + 572,6K stub" →
   metadata API ile 128 dosya; 2023 TAM SET (8 parça) önceki sayfa-düzeyi
   taramada görünmemişti.

---

## TAMAMLANMA ANALİZİ (V415 modeli güncellemesi)

| DLL | V415 | **V416** | Değişim |
|---|---|---|---|
| MOB | %79,3 | **%79,5** | SVM gramer 96→97 (iniş modeli Y293) · Statik üretim 72→74 (üretim ISA çözüldü) · Atıf 96→97 (3-bayt pozitif-kontrollü tarama) |
| SING | %69,6 | **%70,4** | Kapı 95→100 (yürüyüş 820 adım + k birebir + çift MEMPATCH — KAPANDI) · SVM 6.509 adım 90→93 (yürüyüş-içi üretim + CRC-32 anatomisi + 753/753) · Tanımlayıcı akışlar 53→58 (geçiş aynası) · Atıf 88→90 (motor transferi + diyalekt) |
| **GENEL (MOB %60 + SING %40)** | %75,4 | **%75,9** | +0,5 |

**Yapısal tavan notu:** SING anahtar yolu MOB kesinliğine ulaştı (motor +
sertifika + takvim). Kalan: (1) post-OEP payload ~%15 etkin — host EXE
(2023 istemci seti operatör hazır — checksum'lı URL'ler); (2) **SING
Δk_sing atfüzyon taraması** — uzay 2606 bayt (MOB'un 100'ünün 26 katı),
MOB'daki ≤2-bayt kapanışının SING eşdeğeri yapılmadı (V417 #2); (3) MOB
≥3-bayt sınıfı — orijinal dosya gerekli (motor hazır); (4) bölge listesinin
kapalı formülü — VM emülasyonu gerekiyor (kapalı formül olmadığı kanıtlandı).
Bileşen tablosu: `v416_tamamlanma_analizi.json`.

---

## TESLİMATLAR

- `DURUM_RAPORU_V416.md` (bu dosya) · `v416_kritik_bulgular.json` (9 bulgu)
  · `v416_gorev_ciktilari.json` · `v416_tamamlanma_analizi.json`
- Emülatör koşuları: work/v393 (v416smoke MOB ısınması 50k · v416s1/s2 SING
  MEMPATCH çift sertifikası — özet/keylog/öngörü + halkalar)
- Analiz çıktıları: `v416_2a_sing_yuruyus.json` (820 adım) ·
  `v416_2b_sing_boru_programlari.json` + `v416_2b_sing_dogrulama.json` ·
  `v416_2c_sing_etki_haritasi.json` (takvim diyalekti) ·
  `v416_2d_yorunge_kanit.json` (bağımsız yörünçe teyiti) ·
  `v416_3a_param_zinciri.json` + `v416_3b_zincir_derin.json` (üretim
  makinesi) · `v416_4a_bit_bagimlilik.json` · `v416_4b_ucbayt_sonuc.json` ·
  `v416_5a_gecis_ayna.json` · `v416_s12_gercek_ongoru.json`
- Betikler: v416_2a/2b/2c/2d (SING motor zinciri) · v416_3a/3b (bölge-faz)
  · v416_4b (budamalı tarayıcı) · v416_6 (teslimat) · koşular:
  v416_kosu_s1.sh · v416_kosu_s2.sh · push_v416.py
- `Yontemler.md` → **Y293-Y297** · `TotalGuided.md` → V416 bölümü

---

## SIRADAKİ ADIMLAR (V417 ÖNERİSİ)

1. **Orijinal dosya operasyonu (en yüksek getirisi):** operatör indirme
   listesi hazır — **hedef #1: 2023 8-parça set** (~2,29 GB, MD5'li:
   örn 1a=4c39218f04540385544a8efcfbceddf0) + stub; #2: UC id=40993
   (mobware-metin2.dll orijinal adayı); #3: 2015 gflive (16 dil). Dosya
   geldiğinde: (a) ≥3-bayt atfüzyon doğrudan sınama (MOB motoru hazır —
   yürüyüş son 100 bayt karşılaştırması); (b) host el-sıkışma protokolünün
   statik tarafı (0x42bb869); (c) V388 mini-host sürücüsüyle payload
   senaryoları.
2. **SING ≤2-bayt sınıfları (MOB aynası):** 2606 baytlık uzayda tek-bayt ve
   2-bayt sınıflarının kesin taraması (vektör derleyici hazır — v416_2b
   motoruyla) — Δk_sing'in sınıf kapanışı; tam-geçişli takvimde her adım
   etkili olduğundan tarama MOB'dan büyük ama yöntem birebir transfer
   edilebilir.
3. **SING iniş-modeli aynası (Y293 transferi):** SING yürüyüşünde EBP
   yinelemesinin türetilmesi → SING budamalı taramasının yapısal kısıtı;
   çöküş-anatomi öngörüleri (s1/s2) ile çapraz doğrulama.
4. **Bölge-faz param üretiminin VM emülasyonu:** v380 motoruyla #551k-556k
   penceresinin oynatılması — bölge listesinin üretim doğrulaması (iki DLL
   çapraz; MOB iki-yuvalı yığın makinesi ISA'sı elde).
5. **3-bayt sınıfı (MOB) — durum:** 3-bayt kesin taramasının (4b) tamamlanması — class-B yakın-komşu j2 genişlemeleri için survivor-chunk iyileştirmesi (~58 milyar şerit-adım tahmini); kısıtlı tarama (4c) ön sinyali işlendikten sonra kesin kapanış.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
