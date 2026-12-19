# DURUM RAPORU — V449 (2026-12-09) — MESAJ FABRİKASI TURU

## Turun Kanıtlanmış Başlıkları

### 126 TUR = 126 KARAKTER — MESAJ FABRİKASI ÇÖZÜLDÜ (V449-2/2b) — turun ana bulgusu
Tur-sonu son-yazım değerleri dizisi (Y435): **0x2f7102 hücresi 126 turda
sırasıyla mesajın 126 karakterini üretiyor**:

```
File corrupted! This program has been manipulated and maybe
it's infected by a Virus or cracked. This file won't work anymore.
```

(59. pozisyon 0x0A satır-başı; 126 karakter). **BAĞIMSIZ TEYİT**: v449s1
koşusunda emulator MessageBoxW kancası olayı yakaladı — olay_metin birebir
aynı; doğal bitiş **128.178.817** (V445 determinizminin yeniden üretimi).
V447'nin "126 tam tur" ve V448'in "iki-düzlem" bulgularının işlevsel kimliği
kapatıldı: **tur = verdikt mesajının bir karakterinin türetilmesi**.

### TUR YAZIM İSKELETİ UNIFORM (V449-2)
126 turun HER birinde **tam 1.423 yazım · 38 SABİT yığın adresi** (tek sapma
yok). İki-düzlem bellek-teyidi: 5 hücre tam sabit-değerli, 33 hücre veri
düzlemi. Sayaç hücreleri **0x2f705c + 0x2f70ec** (değer = t+1, 126 tekil);
imleç hücreleri 0x2f7104/08/24 (0x2f7f00+t ve 0x2f711e+2t); VM ana hücresi
0x2f7058 (624 yazım/tur, yalnız %2,7'si sayaç-bağımlı).

### KARAKTER YAZICI TALİMAT + UTF-16 TAMPONU (V449-5/2c) — 127/127 BİREBİR
- **0x10593048** = karakter yazıcı: tur başına TAM 1 kez, sabit konum
  **+22.033**; karakter EDX low-word'ünde (0x002f0046='F', 0x002f0069='i'…);
  0x10593044'te ESP−=2 push-sahneleme; talimat saf u16 store. Son ~45
  talimattaki EDX evrimi: …→002f005e→002f8f5a→002f3e5a→002f74ea→**002f0046**.
- **0x10789d5a** = tampon yazıcı: tur başına 1 kez, u16 → **[0x2f711c+2t]**;
  tampon [0x2f711c, 0x2f7218) = tam 126 kelime; imleç modeli **127/127**
  birebir; adreseş tampon içeriği = tam mesaj. 'F' ilk karakter #123,254,018'de
  (sahnelemeden 668 talimat sonra). **MessageBoxW lpText kaynağı çözüldü.**

### TUR GİRDİ HARİTASI TAMAMLANDI (V449-1/6 — iki tam-kapsam koşu, bütçe 127,6M)
- **TUR İÇİ toplam 52.542 okuma = 417 hücre × 126 tur**: taban bölgesi
  **385/tur** (0x10702ec6→0x10703341 doğrusal; 254 dword + 127 bayt + 4
  kelime) + orta bölge **32/tur** (0x106cf796-0x106cf7e8 · 0x106d3634-38 ·
  0x106d1ec2-0x106d1ee6). **tur-0↔tur-1 adres VE değer dizisi %100 özdeş**
  — girdi sabit; karakter farkı YALNIZ sayactan.
- **Erken evre**: orta bölge 256KB'nin TAMAMI çok-geçişli taranıyor
  (93.297 okuma, insn 1.088-18,2M, doluluk 2,50) + taban penceresi dolu
  (3.708, doluluk 1,02).
- **Yürüyüş-sonü**: V448'in görünen 26'lık 1B/4B zinciri aslında bölge-geniş:
  **2.020 okuma** (0x106c01bb→0x106f14cd, 396 tekil eip) + 92 okuma taban
  bölgesinde — bölge-sonu geçişi her şeyi yeniden okuyor (bütünlük yeniden
  doğrulaması).
- Tur-sonrası epilog: 427 + 973 okuma — aynı hücre kümelerinin kısmi yeniden
  okunması (ikinci geçiş).

### MESAJ İKİLİDE YOK (V449-4)
4 binary'de ASCII + UTF-16 arama: **0 isabet**. Sabit-XOR yalanlaması:
0x106c0000/0x10702ec6 blokları 88/87 tekil XOR; hizalama taraması en iyi 79;
tur-0'ın 127 1B taban-okuması ↔ mesaj XOR'u 105 tekil (≈rastgele).
**Karakterler tablodan 238-handler'lık dönüşümle türetiliyor** — kapalı form
V450 hedefi.

## Kurtarma (turun altyapı katmanı)
Sandbox geri-döngümü (9 Ara 12:22): work/binaries + v437-v448 ara çıktıları
silindi → **23 dosya geri yüklendi** (4 DLL sha-kayıtlı · v445u1 iz 182,5MB
**açılım-sha birebir** 9db0edf9… + 25.026.050 satır · 12 olay JSON · 7 v448
çıktısı) · SING zinciri v414s3 deterministik yeniden üretim (v433-0) ·
emülatör çekirdeği 6/6 sha-özdeş · V448 raporu (kapanışta kaybedilmiş) ham
verilerden yeniden yazıldı. OKPMAX env-yaması (200k sabit tavan →
yapılandırılabilir; erken-tarama taşması turları maskeliyordu).

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 96,5→**97,5** (+1,0 — mesaj fabrikasının tam
çözümü + girdi haritası + 127/127 imleç modeli + ikili-depolama yalanlaması)
· GENEL 98,6→**%98,8** · çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
tur-yazım 1.423×126 (0 sapma) · karakter üretimi 126/126 · u16 tampon 127/127 ·
tur girdisi 417×126 (0 sapma).

## Canlı
Kampanya SING shard-0 ckpt 387'den devam ediyor (hit 0). İndirme 28. tur
(V449 varyantı: dönüşümlü uç nokta) — 429 deseni sürüyor.

## Arşiv
… → 362c269 (V448-8b) → V449 push'u (bu teslimat): DURUM_RAPORU_V448.md
(gecikmiş kapanış) + V449 teslimatları + ham koşu ürünleri (v449s1/s2) +
betikler + Y434-Y437.

## V450 Önerisi
- KARAKTER TERS-ÇÖZÜMÜ: tur-0..83 iz pencerelerinde 0x10593044-48 öncesi
  ~50-talimat zincirlerinin tam yazmaç dökümü → sayacın EDX'e giriş noktası →
  char(t) kapalı formu (ana hedef);
- Y-tablosu ikinci bölge (b198-b419) girişleri — bölge-sonu sonrası faz;
- Epilog ikinci geçişi (427+973 okuma + karakter değerlerinin epilog
  yazımlarında yeniden görünmesi): mesaj checksum'ı mı?
- SING shard-0 bitişi (~916 birim) + shard-1 geçişi.
