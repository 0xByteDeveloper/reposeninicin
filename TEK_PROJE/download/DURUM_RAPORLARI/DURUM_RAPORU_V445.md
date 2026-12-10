# DURUM RAPORU — V445 (2026-12-09) — VERDİKT DETERMİNİZMİ + DÖRT-TUR SEANS KAPANIŞI

## Turun Kanıtlanmış Başlıkları

### VERDİKT DETERMİNİZMİ KANITLANDI (V445-1) — turun ana bulgusu
v445u1 (bütçe 128,2M — tekrar koşusu):
- **MessageBoxW @#128.141.565 — İKİ bağımsız koşuda (v444u1 + v445u1) AYNI
  talimanda, aynı metinle** — koşu doğal bitişi de AYNI (128.178.817);
- **ON DOKUZUNCU tam-band çapa: 25.026.050/25.026.050 satır birebir** —
  v444u1'in TAMAMI (verdikt yolunu kapsayan İLK çapa; ondördüncü kez);
- b193-b197 beş üç-eksen yeniden üretildi (5/5) · 6 geçiş çifti · olay
  çapaları 4/4.
Bütünlük kapısının tam yolu (yürüyüş → stack-VM → verdikt) uçtan uca
DETERMİNİSTİK — çapa zinciri verdikte birleşti.

### HANDLER CENAZUSU (V445-2)
- **L1: 105 tekil handler** (22.316 dispatch; 104 veri + 1 arit);
- **L2: 113 tekil handler** (9.376 dispatch; 111 veri + 1 kontrol + 1 arit);
- **Kümeler TAMAMEN AYRIK (0 ortak)** — çift-işlemci tasarımı: üretici/işçi
  AYRIK komut kümeleriyle çalışıyor.

### ANAHTAR EVRİMİ (V445-3)
- Stack-VM fazı: **182.867 EBX değişimi** — 23.899/milyon talimat =
  **yürüyüş fazının 4,3 katı yoğunluk** (anahtar karıştırma devrede);
- 21.304 tekil değer; sık değerler 0x10702ec6 (imaj adresi), 0xef8dc6d3/d7
  (127'şer tekrar — döngüsel);
- Son yaklaşım: 0xbe46cd03 → 4 → 3 → 2 → 1 → 0 (verdict geri-sayımı).

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (zirve — verdikt determinizmi)** · SING 94,5→**95,0** (ayrık
handler kümeleri + anahtar evrimi) · GENEL 97,8→**%98,0** · çatlak yok.

## DÖRT-TUR SEANS ÖZETİ (V442 + V443 + V444 + V445)
- **V442**: sandbox kurtarması (118 dosya, sha kanıtlı) + b179/b180
  öncülleri (7. tur / 7. taban) + b179-b192 ON DÖRT üç-eksen + **Q KAPALI
  FORMÜLÜ** (Q = gövde & ~in1 · in2=~gövde) + 16. çapa 16,22M;
- **V443**: b193/b194 öncülleri (8. tur / 8. taban) + b193-b197 beş
  üç-eksen + **Q|δ = gövde bölüşüm yasası 18/18** + δ enjeksiyon noktası +
  **YÜRÜYÜŞ BÖLGESİ SONU b197** (zincir kanunu 81 blok sonra ilk kez
  kırıldı) + 17. çapa 18,78M;
- **V444**: **VERDİKT YAKALANDI** (MessageBoxW "File corrupted!"
  @128.141.565 — 9 hizalı koşunun ilki) + stack-VM iki imleç + 18. çapa
  21,70M;
- **V445**: verdikt DETERMİNİZMİ (iki koşu aynı taliman) + handler
  cenazusu (ayrık kümeler) + anahtar evrimi + 19. çapa 25,03M;
- **Seriler**: yasa 192→**197/197** · denklem 112→**117/117** · zincir
  85→**90/90** · A-çizelge 61→**65/65** (b133-b197 bölge tamamı) · RVA
  52→**56/56** · B-formül 200→**215/215**;
- **Öncül zinciri**: komit ÖNCÜL 8 tur üst üste (b141→b193) · TABAN ÖNCÜL
  8 kez (b148…b194) — bölge sonuna kadar kusursuz;
- GENEL **97,0 → 98,0** · Y418-Y424 (7 yeni yöntem).

## Canlı
Kampanya SING shard-0 sürüyor. İndirme 429 deseni sürüyor.

## Arşiv
1f1a365 → (V445: 8a + 8b ham + 8c doğrulama + 8d kapanış).

## V446 Önerisi
- stack-VM handler GÖVDE semantiği (105+113 handler tam talimat dökümü);
- verdikt anahtar soy analizi (EBX evrim ağacı — 21.304 tekil değer);
- Y-tablosu b198-b419 girişleri (ikinci bölge koşulu var mı?);
- orijinal dosya turları (crack lokalizasyonu).
