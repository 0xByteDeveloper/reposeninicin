# DURUM RAPORU — V434 (2026-12-08)

## Turun Kanıtlanmış Başlıkları

### b136 KOMİT TESTİ + b137-b141 — TEK KOŞUDA 5 ÜÇ-EKSEN (V434-1)
v434u1 (bütçe 106,12M — Y385 üst-seviye yeni rekor gövde 45.024; iz
#101,0M'den — 5.120.000 satır, Δ≠1=0):
- **b136**: yürüyüş @#104.619.276 (zincir **22/22** +0) · taban
  0x1060f327 · **45.024 bayt (rekor)** · commit @#105.339.665 — denklem
  **+0 (56/56)** · crc 0x5845ff67 == statik → **YASA 136/136** · gövde
  **16.0** talimat/bayt.
- **b137** (@105.379.159 · 12 B) · **b139** (@105.464.237 · 6.577 B) ·
  **b140** (@105.608.968 · 12 B) — **ÜÇ-EKSEN TAM** → yasa **140/140** ·
  denklem **60/60** · zincir **27/27** (b141 yürüyüşü de görüldü, komiti
  bütçe dışı — 34.648 insn kısa).
- **SEKİZİNCİ ikili-katman çapa**: ham-iz **4.150.000/4.150.000 satır
  TAM-BAND birebir** [101,0M, 105,15M) — önceki izin (v433u1) TAMAMI;
  üçüncü kez (yeni rekor genişlik). 4 olay çapası önek birebir.

### A-ÇİZELGESİ EKSENİ — BLOK ZİNCİRİ İKİLİ DOSYADA GÖMÜLÜ (V434-2c)
Üretici A-payının kökü çözüldü: **A_k = img32[0x1074848f + 12×(k−120)]**
— `.retard1` bölümünde 12 baytlık girdiler (A·X·Y); boru imleci EDX'i
üreterek çizelgeden sırayla okur (mov ecx,[edx] @0x10561fc9, 13/13).
- **Doğrulama: b120-b141 = 22/22** (b137-b141 **ÖNCÜL** — çizelge iz
  analizinden ÖNCE okundu ve iz birebir çıktı).
- Çizelge geriye 97 girdi (b23'e dek) · ileriye 300+ girdi (b419'dan
  öteye) — **b142+ A-değerleri şimdiden biliniyor** (b142: 0x691453f8).
- B-payı (OR-bileşimi) aynı girdinin X/Y dword'larından boru
  dönüşümleriyle üretiliyor (basit X|Y çürütüldü 13/0 — kesin formül V435).

### b138 — YASANIN ALAN SINIRI (ÇATLAK DEĞİL) (V434-1)
**Tek istisna 141 blokta**: b138 (taban 0x10000120 — PE başlığı, 368 B):
statik crc 0xb61ec8e1 ≠ komit 0x9f90bc71. ÇÖZÜM: üretici CRC imzası
**0x9f90bc71 == komit** — öz-checksum **çalışma-zamanı belleği**
düzeyinde TAM; gövde bölgesi yükleyici-yamalı PE başlığı. Yasa iki
düzeyde formüle edildi: (1) KÖK (evrensel): komit crc == üretici imzası
== crc(runtime bellek); (2) statik alan: yalnız değişmemiş bölgelerde.

### İŞÇİ SABİTLERİNİN KÖKENİ (V434-2a/2b)
- Kaçak ailelerin İLK AL-değişimi **bellek-yüklemeleri** (lodsb [ESI]
  ağırlıklı) — "C sabitleri" kod-imm değil TABLO baytları.
- Tablo: **yığın çizik bölgesi 0x2f6e8a-0x2f6e98** (VM yığın slotları;
  96 bin yazma/koşu — okuma anlarında deterministik).
- İmza-başına okunan bayt **%100 kararlı** (6/6) → V433-3 küme-örtüsü
  küçük G'lerinin kökeni: VM veri akışının determinizmi. Model revizyonu:
  std aileler (0x48) kod-imm; kaçak aileler yığın-verisi.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 98,0→**98,5** · SING 88,0→**88,5** · GENEL 94,0→**%94,5** · çatlak
yok (b138 alan sınırı olarak karakterize). (Katman 1 değişmedi.)

## Canlı
Kampanya SING shard-0: 213/1303 · hit 0 · beklenti ~3. İndirme 19. tur:
deneme 1-6 — üç şema da 429 (desen korunuyor).

## Arşiv
a418100 → (V434: 8a ana + 8b ham [v434u1 iz gz ~36 MB, sha kanıtlı
5,12M satır] + 8c doğrulama + 8d kapanış). İz .txt'si sha-özdeşliği
sonrası silindi (465 MB → disk disiplini).

## V435 Önerisi
- **b141 komit testi** — bütçe 106,93M (Y385 üst-seviye: b141 komiti
  106.154.648 + zincir 39.494 + b142 komiti en kötü 720.389);
- **b142 A-çizelge ÖNCÜL testi** (0x691453f8 @ girdi 0x10748597) —
  çizelgenin öngörü gücü bir blok daha ileriye;
- B-payı kapalı formu (X/Y → OR-bileşenleri boru dönüşümü);
- çizelge b1-b22 öncesi mekanizma + geriye 97 girdi sınırının kökü;
- Kampanya sürdürme · indirme 20. tur.
