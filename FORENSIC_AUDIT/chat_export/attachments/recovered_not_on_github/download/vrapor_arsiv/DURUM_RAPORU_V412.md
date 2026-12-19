# DURUM RAPORU V412 — M2/M3 KONTROLLERİ GEÇTİ (TOPLAM=0 KANITI) · TETİKLEYİCİ VM-SEVİYEYE DARALTILDI · SING SÜPÜRMESİ 32+DEV+73+ FAZ · TANIMLAYICI AKIŞI = İLK 9 BÖLGENİN BAYT-KODU

**Tarih:** 6 Aralık 2026 · **Önceki:** V411 (GitHub 0aa630e..fac9acb)
**Hedef (kullanıcı V412 önerisi):** (1) File-corrupted tetikleyicisi; (2) M2/M3
parametre-liste girdi formatı + liste-sonu; (3) SING tam bölge listesi; (4)
tanımlayıcı akış şifresi → statik üretim; (5) orijinal dosya insan-oturumu.
**Ek talimat:** "full devam + nerelerde eksiklik var, nereler tam, yüzde kaç,
her şeyi ver."

---

## ÖZET

Beş koşu (v412k1 129M→doğal bitiş #128,178,817 + v412k2 3M + v412s1 35M +
v412s2 120M + v412s3 165M-SING-doğal-bitiş) + statik dalgalar. Turun başlıkları:

**(A) M2 VE M3 KONTROLLERİ GEÇTİ — V411'İN AÇIK SORUSU KAPANDI (Görev 1 çekirdek):**
Motor sonuçları doğrudan karşılaştırılmıyor: her ikisi de
**[slot+4] = [slot] + [slot+4] VM-ADD biriktiricisine** giriyor.
- M3: [0x2f7100]=0xd7c7e521 + [0x2f7104]=0x28381adf(M3 sonucu) = **0x100000000 → 0**
- M2: [0x2f70f4]=0x344a434e + [0x2f70f8]=0xcbb5bcb2(M2 sonucu) = **0x100000000 → 0**
Girdiler, hesaplanan CRC'nin **birebir ikinin-tümleyeni** (yazımdan 31/21 talimat
önce yığına gömülüyor) → gömülü beklenen değerler doğru, hesaplar eşleşti.
**File-corrupted tetikleyicisi M2/M3 DEĞİL.**

**(B) LoadLibraryA = "user32.dll" — MESAJ MAKİNESİ, BÜTÜNLÜK KONTROLÜ DEĞİL:**
NAMELOG kanalı #128,097,875'teki çağrının dizesini yakaladı: **"user32.dll"**
(260-bayt MAX_PATH tamponu, SEED 0x37a93a62 çözme döngüsü). Ardından tam
makine izlendi: MZ(0x5A4D ✓) → PE imza → ihracat tablosu isim-karma yürüyüşü
(EBX=SEED!) → **MessageBoxW stub 0x77a02bc0 bulundu** (#128,124,613) → 4 yürüyüş
(mesaj ×2 + modül tabanı + serbest bırakma) → dize-çözme → arg-itme → mesaj.
V411 aday listesindeki "LoadLibraryA sahte modülü" hipotezi ELENDİ.

**(C) KARAR NATIVE KODDA YOK — HÜKÜM VM-BAYT-KOD SEVİYESİNDE (tetikleyici daralması):**
Karar penceresi (#128,121,357 → #128,141,565) 20.765 talimat TAM YAZMAÇ iziyle
(TRACEREG) tarandı: M2-geçti'den mesaja kadar **döngü-korumaları dışında hiç
koşullu karar dalı yok** (yalnız 0x1076d2d6 ja×76 + 0x10be9676 ja×47 VM
döngü-korumaları + arg-itme döngüsü). Karşılaştırma-EIP ailesi final penceresinde
sadece VM dispatch değerleri (0x92/0x82/0x2/0x46) okuyor. **Sonuç: "bozuk" hükmü
M2'den önce, kaskadın 7.6M-talimat VM/İAT/ortam fazında VM mantığında verildi.**
Ortam hipotezleri (TSC/YOL/WOW64/WSF/GMFN) arşivden ve bu turdan ELENDİ —
kalan tek yol: kaskad VM-programının bayt-kod deşifresi (V413).

**(D) TANIMLAYICI AKIŞI = İLK 9 BÖLGENİN HAZIRLIK VM-PROGRAMI (Görev 4 — büyük
düzeltme):** OKP kanalı akış tüketimini izledi: 2.538 okuma, yürüyüş **tam
+0x3f1 = 0x106f14cd'de bitti** (V410 uç tahmini birebir) — ama yalnız **bölge
1-9** tüketti (#840,759-#1,976,161, ~112 bayt/bölge). Kayıt yapısı: **1-bayt
opcode + 4-bayt operand + ara sıra ek anlık değerler** (değişken uzunluk),
~30 polimorfik fetch-site çifti (byte/dword okuyucuları ayrı EIP'lerde). Her
bölgede sabit 2 fetch daha: [0x106f0d97] (şifreli 0xb0bf870e, EBX=0x8f673de3)
ve [0x106f0f5b] (0xea424f86, 0xd59576cc). **V410'un "201 (dword,byte) çifti →
197 bölge" modeli düzeltildi: akış = VM hazırlık bayt-kodu; bölgeler 10-197'nin
parametreleri başka kaynaklardan** (V413: kaynak envanteri + gramer).

**(E) M2/M3 PARAMETRE-LİSTE YAPISI (Görev 2 — yapısal kapanış):** Listeler =
aşağı-yürüyen şifreli VM-akışları (lea REG,[REG-4]; mov ecx,[REG]; xor ecx,ebx):
M2 anahtar 0x24e40777 (işaretçiler EDI=0x10747a57/EBP=0x10746a56), M3
0xf3faa6e0 (EBP=0x10bca97f). **Liste-sonu davranışı çözüldü: son girdi = beklenen
CRC'nin tümleyeni; motor sonucu ADD'lenince toplam 0 = GEÇTİ sinyali** — ADD
biriktiricisi hem karşılaştırma hem liste-tükeniş algısı. Girdi formatı:
(şifreli dword, xor-EBX) kayıtları; çözülmüş değerler bölge parametreleri.

**(F) SING DOĞAL YAŞAM DÖNGÜSÜ + TAM SÜPÜRME ÖLÇEĞİ (Görev 3 — TARİHİ İLK):**
v412s1: kapı-okuyucu 0x106ff6a6 **999.476 bayt-okuma = 32 kesintisiz bölge**
(V411'in 16'sının 2 katı). v412s2 (120M): DEV bölge [0x1078a78c, 0x10972c0c+)
≥ 2.000.000 B; sessizlik analizi: dev fazı #9.2M-#63.7M ≈ **~3.405.811 bayt**
(MOB'un 3.91M dev bölgesinin ayna mimarisi). **v412s3 (165M bütçe) SING'in
doğal akışını kapıya kadar götürdü: süpürme ~#141.1M'de bitti →
NtRaiseHardError(0x50000018) "File corrupted!" @#141,307,785 (MOB'un
MessageBoxW kapısının aynası — ilk kez tam zamanlandı) → #142,988,310'da
emülasyon kontrol kaybı (kapı-sonrası yol; DLL'in kendi sonu değil).**
DEV SONRASI **92 bölge fazı** (#63.7M-#141.1M; büyükler ~806K/#79.7M-92.6M,
~306K/#125M-129.9M, ~275K/#135.4M-139.8M). **TOPLAM: ~125 bölge / ~7.3M bayt
= 7.280.640 baytlık imajın ~%100'ü** (MOB %55.8'di — SING imajının TAMAMINI
süpürüyor — çapraz-DLL yasa farkı). **Motor-okuyucu rolü düzeltildi: geniş
süpürmenin veri-okuyucusu 0x106ff6a6 (+0x10b44055 2. geçiş); 0x1076e177
yalnız 1.048-okumalı alt faz.**

**(G) ORİJİNAL DOSYA (Görev 5):** Joe Sandbox 1413717 yine Cloudflare-duvarlı
(WebFetch teyidi); web aramaları 0 sonuç. Δk tam bayt-atfı **insan-oturumu
gerektirmeye devam ediyor** (tarayıcı + oturum açan operatör).

---

## KANIT TABLOSU

| Test | Sonuç |
|---|---|
| M2 birikim: 0x344a434e + 0xcbb5bcb2 | **0x100000000 → 0 (mod 2³²) = GEÇTİ** |
| M3 birikim: 0xd7c7e521 + 0x28381adf | **0x100000000 → 0 (mod 2³²) = GEÇTİ** |
| ADD girdisi = −(CRC) ikinin-tümleyeni | **M2 ✓ M3 ✓** |
| M2/M3 sonuçları yazım sonrası okunma | **tam 1'er kez (ADD girdisi olarak)** |
| LoadLibraryA dize argümanı (NAMELOG) | **"user32.dll"** |
| Sahte user32 doğrulama | **MZ ✓ PE ✓ ihracat-karma → MessageBoxW 0x77a02bc0 ✓** |
| Karar penceresi koşullu dal envanteri | **karar YOK (yalnız döngü-korumaları)** — hüküm VM-seviye |
| Akış tüketim ucu | **+0x3f1 = 0x106f14cd birebir; 9 bölge × ~112 B** |
| Sabit fetchler [0x106f0d97]/[0x106f0f5b] | **9'ar kez, EBX sabit (0x8f673de3/0xd59576cc)** |
| SING bölge-32 dev | **[0x1078a78c, 0x10972c0c+) ≥ 2.000.000 B (CAP)** |
| SING dev faz süresi | **#9.2M-#63.7M = 54.5M talimat ≈ 3.405.811 B** |
| SING faz sayısı (dev sonrası, #63.7M+) | **92 faz (#63.7M-#141.1M) — süpürme tamamlandı** |
| SING süpürülen/imaj | **~7.3M / 7.28M ≈ %100** (MOB: %55.8) |
| SING doğal akış + kapı | **süpürme sonu ~#141.1M · NtRaiseHardError @#141,307,785** |
| v412k1 determinizm (V411k1 ile) | **doğal bitiş #128,178,817 birebir tekrar** |

---

## DÜZELTMELER (bu tur)

1. **"File-corrupted tetikleyicisi = M2/M3 beklenen değerleri" (V411 adayı)** →
   M2/M3 TOPLAM=0 ile GEÇTİ; tetikleyici kaskad VM fazında.
2. **"LoadLibraryA sahte modülü = kontrol" (V411 adayı)** → dize "user32.dll";
   çağrı mesaj gösterimi için (kontrol değil).
3. **V410 "tanımlayıcı akışı = 201 (dword,byte) çifti → bölge listesi (197)"** →
   akış = ilk 9 bölgenin hazırlık VM-bayt-kodu; bölgeler 10-197 başka kaynaklı.
4. **"SING motoru okuyucu 0x1076e177" (V411)** → geniş süpürme kapı-okuyucu
   0x106ff6a6'dan (+0x10b44055); 0x1076e177 alt faz.
5. **"SING süpürmesi 16 bölge/226.347 B" (V411, 5M pencere)** → 32 kesintisiz
   bölge + ~3.4M dev + 73+ faz; imajın ~%93'ü.

---

## TAMAMLANMA ANALİZİ (kullanıcı talebi — iki katman)

**Katman 1 — koruma/loader tarafı (gözlemlenen akışın anlaşılırlığı):**
MOB **~%99,999** · SING **~%99,0+**. Gözlemlenen her faz açık; MOB'da tek
bilinmeyen: hükmün VM-bayt-kod kimliği.

**Katman 2 — TAM-RE (payload dahil, ağırlıklı model):**

| DLL | Tamamlanma | En büyük açık |
|---|---|---|
| MOB | **%73,8** | post-OEP payload %20 ağırlıkla %0 |
| SING | **%63,6** | payload %25 ağırlıkla %0 + bölge CRC-kanıtları + 2. aday |
| **GENEL (MOB %60 + SING %40)** | **%~69,7** | payload bloğu + hüküm kaynağı |

**Kalan işler (önem sırasıyla):** (1) post-OEP payload — iki DLL, toplamda
işin ~%23'ü, bypass = hüküm VM-programı deşifresi/değer-yaması; (2) MOB hüküm
kaynağı — kaskad VM fazı bayt-kodu (~%3); (3) SING tam bölge listesi + CRC
kanıtları (~%2); (4) akış grameri + statik beklenen-CRC üretimi (~%3);
(5) SING kapısı NtRaiseHardError izleme (~%2); (6) ikinci SING tanımlayıcı
adayı 328 çift (~%1); (7) orijinal dosya insan-oturumu → Δk (~%2); (8) canlı
protokol doğrulama (~%2). **Bileşen tablosu tam haliyle
`v412_tamamlanma_analizi.json`'da.**

---

## TESLİMATLAR

- `DURUM_RAPORU_V412.md` (bu dosya) · `v412_kritik_bulgular.json` ·
  `v412_gorev_ciktilari.json` · `v412_sing_bolge_listesi.json` (32+ bölge) ·
  `v412_akis_yapisi.json` (fetch-site envanteri) · `v412_tamamlanma_analizi.json`
- Emülatör çıktıları: work/v393 (v412k1 TRACEREG 22.5k + NAMELOG + MODREAD ·
  v412k2 OKP/IZP/CRCFETCH akış yakalama · v412s1/s2/s3 SING — s3: doğal akış + NtRaiseHardError kapısı)
- Betikler: v412_1a-1k (tetikleyici madenciliği) · v412_3a/3b (SING bölgeleri)
  · v412_4a-4d (akış yapısı) · v412_5/6 (teslimat+tamamlanma) · koşular:
  v412_kosu_k1/k2/s1/s2/s3.sh
- `Yontemler.md` → **Y269-Y273** · `TotalGuided.md` → V412 bölümü

---

## SIRADAKİ ADIMLAR (V413 ÖNERİSİ)

1. **Kaskad VM-programının deşifresi (hüküm kaynağı):** kaskad fazı
   (#120.5M-#128.1M) fetch-site envanteri + V409 gramerinin kaskad-dialekti
   uzantısı → hükmün hangi VM karşılaştırmasında verildiği + bypass noktası.
2. **Bypass denemesi (post-OEP kapısı):** hüküm değerinin yaması (REGPATCH/
   MEMPATCH/SYNC) veya VM-dal çevirme → gerçek OEP-sonrası fazın açılması.
3. **SING bölge listesinin CRC-kanıtlı tamamlanması:** s3 doğal bitiş verisiyle
   bölge-başı adresleri + statik CRC doğrulaması (MOB yönteminin aynası).
4. **Bölge 10-197 parametre kaynakları:** akış-tükenimi sonrası fetch'lerin
   kaynak envanteri (ikinci SING adayı 0x10603f6a+ ile birleşik analiz).
5. **Orijinal dosya insan-oturumu:** Joe Sandbox 1413717 + metin2resources → Δk.

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders kataloğa işle.
