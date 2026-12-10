# DURUM RAPORU — V443 (2026-12-09) — BÖLÜŞÜM YASASI + YÜRÜYÜŞ BÖLGESİ SONU

## Turun Kanıtlanmış Başlıkları

### b193 KOMİT ÖNCÜLÜ + b194 TABAN ÖNCÜLÜ (V443-1)
v443u1 (bütçe 122,70M; iz #101,0M'den — 21.700.000 satır):
- **b193**: komit **@119.807.236 — ÖNCÜL BİREBİR (konum + crc 0x4478552e)
  — SEKİZİNCİ tur üst üste komit öncülü** (b141→b193) · gövde 29.110 ·
  465.760 talimat (modelin %33,65'i);
- **b194**: TABAN **0x10605e38 — SEKİZİNCİ koşu-öncesi TABAN BİREBİR**
  (b148…b194) · w_b193 = 0x44a65ff6 r=7 (shld kökü Y407 çözümüyle
  DOĞRUDAN birebir — tümleyen değil);
- **b193-b197: BEŞ blok ÜÇ-EKSEN TAM** → yasa **197/197** · denklem
  **117/117** · zincir **90/90** — çatlak yok;
- **ON YEDİNCİ ikili-katman çapası**: **18.780.000/18.780.000 satır
  TAM-BAND birebir** (on ikinci kez üst üste) · olay çapaları 4/4.

### YÜRÜYÜŞ BÖLGESİ SONU — b197 (V443-1/3) — turun ana bulgusu
**+39,494 zincir kanunu b116'dan beri İLK KEZ kırıldı**: b197 komitinden
sonra b198 yürüyüşü yok — 81 blokluk kesintisiz zincir b116→b197'de
tamamlandı. Ardından **6 far-jmp (0xEA) segment geçişi + 6 segment-yükleme**
(~2.116M sayılmayan talimat; boşluklar 490K→90K azalan) ve **YENİ FAZ**:
- stack-tarama döngüsü **8.183×** (0x10581137 → cmp esi,eax → push edi/ret);
- sabit-kontrol döngüsü **3.846×** (cmp ebp, **0x44c220fe**);
- **B=0x00000000 sentinel** (@123.207.352 — P=Q=0xFFFFFFFF girdisi);
- son EIP 0x106c2047: mov [esi],edx.
Bütünlük-yürüyüşü tamamlandı — mimarinin arkasındaki faza İLK kez girildi.

### Q|δ = gövde BÖLÜŞÜM YASASI (V443-2)
- **gövde = Q | δ** — **18/18** (13/13 v442u1 + 5/5 v443u1; b193 iki izde
  çapraz): gövde bitleri Q ve δ arasında TAM bölüşüm — Q≤gövde ve δ⊆gövde
  yasalarının üst-yasası (~w=P+Q aritmetiğinin gövde-yanı muadili);
- **δ ENJEKSİYON NOKTASI**: 0x106b7174-87 (`test cl,bl → not eax → cmp
  dx,0x7dd6 → cmc → test bp,di → and ecx,eax → mov [ebp+4],ecx`) —
  b193-b197'nin TÜMÜNDE aynı yazar: **in1 = ecx & ~x — ÜÇÜNCÜ De Morgan
  halkası** (w=~(P|q) · Q=gövde&~in1 · in1=ecx&~x);
- Üretim hattı: 0x106b7161-6f (ror/add/neg/rol) → 0x106bea8b → Q-bölgesi
  0x10be9651-69 — tam boru hattı tanımlandı.

### A-ÇİZELGE: 65/65 (V443-1/D)
- b133-b197 = **65/65** birebir (bölge tamamı!); b194 ÖNCÜL 1/1;
- RVA = A⊕B: **4/4** (toplam 56/56) · B-formülü **15/15** (toplam 215/215).

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (zirve)** · SING 93,5→**94,0** (bölüşüm yasası + δ enjeksiyonu)
· GENEL 97,4→**%97,6** · çatlak yok.

## Canlı
Kampanya SING shard-0 sürüyor. İndirme 26. tur (download-uçnoktası varyantı
dâhil).

## Arşiv
3f5364d → (V443: 8a + 8b ham [v443u1 iz gz — sha kanıtlı 21.700.000 satır]
+ 8c doğrulama + 8d kapanış).

## V444 Önerisi
- **Yeni faz uzatma koşusu** (bütçe 128M+ · TRACE_FROM=101.0M — ON
  SEKİZİNCİ çapa 21.700.000 satır): yeni yürüyüş bölgesi mi, el-sıkışma
  mı, bölüm-deşifre mi?
- Stack-tarama döngüsünün semantiği (8.183 iterasyon ne tarıyor?);
- cmp ebp, 0x44c220fe sabit-kontrolünün kimliği;
- Q=0 kısa-yolu (b180/b185/b196/b197 — bölge-dışı trivial üretim).
