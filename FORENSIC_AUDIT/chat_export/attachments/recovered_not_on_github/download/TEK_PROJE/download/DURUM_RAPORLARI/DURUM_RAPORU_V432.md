# DURUM RAPORU — V432 (2026-12-08)

## Turun Kanıtlanmış Başlıkları

### b123 ÜÇ EKSEN KESİN #6 + b124-b132 BONUS — TEK KOŞUDA 10 DÖNGÜ (V432-1 / Y390)
v432u1 (bütçe 103,70M, iz #101,0M'den — 2.700.000 satır Δ≠1=0):
- **b123**: yürüyüş @#102.274.829 (zincir öngörüsü TAM: b122 commit
  102.235.335 + 39.494) · taban 0x10779921 · 4.904 bayt · commit
  @#102.353.298 — denklem **+0 (43/43)** · crc 0xd919b69b == statik →
  **YASA 123/123** · zincir +0 → **ZİNCİR 8/8** · gövde **16.0**
  talimat/bayt (78.464/4.904).
- **BONUS (Y385 üst-seviyesi)**: aynı iz b124-b132'yi de yakaladı —
  hepsi **ÜÇ-EKSEN TAM**: yasa **132/132** · denklem **52/52** · zincir
  **17/17**. Gövde boyutları 1 bayttan (b125!) 31.712 bayta; **b131'in
  tabanı 0x100000dc — PE başlık bölgesi** (yasa imge yerinde ne olursa
  olsun tutuyor).
- **ALTINCI ikili-katman çapa — tarihin en genişi**: 4 olay çapası önek
  birebir + ham-iz **1.260.000/1.260.000 satır TAM-BAND birebir**
  [101,0M-102,26M) — önceki izin (v431u1) TAMAMI.
- **b133 zincir öngörüsü**: yürüyüş-başı @#103.712.491 (V433 testi).

### ÜRETİCİ YAŞAMDÖNGÜSÜ YASASI — 5-İMZA (V432-2 / Y391-Y392)
Yazma dökümü arkeolojisi (GAP-4'ün [EBP]-bölgesi 251 yazması çözüldü) —
her döngüde üretici **[EBP+4] akümülatörüne** 5 imzalı yazma yapar:
1. **EAX_kolu** (@0x10bbb5fa) → 2. **ECX_kolu** (@0x10b6bd91) →
3. **RVA** = NOT(ECX_kolu)^EAX_kolu (@0x10556666) → 4. **CRC**
(@0x106db47f) → 5. **TABAN** = 0x10000000|RVA (@0x105da89a) — sonra
yürüyüş bu tabanla başlar. **14/14 bant** (13 v432u1 + GAP-4 v431u1);
imza sırası + değer eşleşmesi TAM.
- **ÖZ-CHECKSUM YASASININ KÖKÜ**: üretici crc'yi yürüyüşten ÖNCE
  hesaplar (GAP-4: crc @#101.801.272, yürüyüş @#101.805.015) ve yazdığı
  değer commit crc'siyle birebir — 132/132'nin açıklaması.
- **KOL-AND YASASI (üretici özyinelemesi)**: ECX_kolu =
  NOT([EBP]_eski) & NOT([EBP+4]_eski) — gerçek komut zinciriyle
  (mov/mov/not/not/and/mov, 0x1059459c→0x10b6bd91) **14/14**.
- **M=0x0605aa20 ÇÖZÜLDÜ**: sabit DEĞİL — M_k = ECX_kolu_k − tohum_k
  (bant-bant değişir; 0x0605aa20 yalnız GAP-4'ün aritmetiğiydi:
  0x0600962a − 0xfffaec0a). 0x0605aa20 GAP-4 izinde **hiçbir yazmaçta
  görünmedi** (39.495 satır tam-band tarama) → "gizli üretilecek değer"
  tezi çökertildi; V431-2d'nin 0x106a0e62 etiketi junk-okumaydı
  (komut: test bh,0xfa).

### İŞÇİ GÖVDELER — MODEL v3: ÇOK-SINIFLI BAYT GRAMERİ (V432-3 / Y393-Y394)
- **Sınıflandırma (120 aile)**: 59 TAM + 46 İMZA-KAÇAĞI + 15
  YAPISAL-BAYTSIZ.
- **Varyant avı (46 kaçak ailenin 467 adayı)**: 263'ü standart 0x48
  formülü (geniş pencereyle) · 87'si **dec** (C=0x01) · 28'i **dec2**
  (C=0x00) · 16'sı **not** (C=0xff) → **%84 dört dönüşüm sınıfıyla
  kapandı**. Kalan ~73 aday veri-bağımlı (V433).
- **BL-rulonun TEK istisnası karakterize edildi**: @#141.193.016 —
  AL_beklenen 0x27 · BL 0xc0→**0xc1** (+1 artış; XOR-rulo 0xe7 değil).

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 96,0→**97,0** · SING 85,0→**86,5** · GENEL 91,6→**%92,8** · çatlak yok.
(Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## Canlı
Kampanya SING shard-0: 211/1303 (ağır birim + CPU paylaşımı — sürüyor) ·
hit 0 · beklenti ~3. İndirme 18. tur: deneme 1-4 — üç şema da (birincil
ia801605 / yedek düğümler / http) HTTP 429. GitHub token'lı derin tarama:
Metin2_Brasil_v23 aynası YOK (kod+repo+release); GF CDN bağlantı askıda;
download.gameforge.com ayakta ama 2023 desenleri 404; archive.org ana +
web.archive.org bu IP'den 000 (politika).

## V433 Önerisi
- b133+ testi — bütçe ≥104,2M; zincir öngörüsü @#103.712.491 (tek
  koşuda 5-10 döngü daha — Y385 üst-seviyesi)
- Üretici: EAX_kolu üretim zinciri (0x10bbb5fa yazmasının kaynağı) +
  kol-değerlerin fetch akışından kapalı formu
- İşçi: 46 ailenin varyant grameriyle uçtan-uca kapanışı (dec/dec2/not)
  + kalan ~73 aday
- Kampanya sürdürme · indirme 19. tur
