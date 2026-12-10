# DURUM RAPORU — V444 (2026-12-09) — FAZ-UZATMA + VERDİKT TURU

## Turun Kanıtlanmış Başlıkları

### VERDİKT OLAYI YAKALANDI (V444-1/3) — turun ana bulgusu
v444u1 (bütçe 130M; iz #101,0M'den — 25.026.050 satır):
**MessageBoxW @#128.141.565 — "File corrupted! This program has been
manipulated and maybe it's infected by a Virus or cracked."** —
v435u1'den beri 9 hizalı koşunun İLK mesaj olayı. Bütünlük kapısının TAM
YOLU uçtan uca izlendi:
- yürüyüş b133-b197 (65 blok, üç-eksen) → bölge-sonu 6 geçişi →
- **stack-VM fazı ~7,7M talimat** (iki imleç) →
- **mesaj üretimi** [125.143.584, 128.136.725] — 4.125 u16 yazma (V396
  T-çevrim üreticisi ailesi) →
- **argüman geri-sayımı EBX 4→3→2→1→0** (V402 fail-başlatıcı modelinin
  birebir teyidi) → eax=0x77a02bc0 (MessageBoxW) → çağrı → 37K talimat
  kapanış (pops/popfd/jmp→ret · son EBX=0).
FAIL — bilinen çatlak kopya (V376'dan beri kanıtlı).

### DETERMİNİZM ÖNGÖRÜLERİ TAM (Y422 tipi ilk koşu — V444-1)
- **ON SEKİZİNCİ tam-band çapa: 21.700.000/21.700.000 satır birebir**
  (v443u1'in TAMAMI; on üçüncü kez üst üste) · olay çapaları 4/4;
- **6 geçiş çifti konum+SIRA birebir** · **B=0 sentinel yeniden üretildi**;
- **b193-b197 beş üç-eksen yeniden üretildi** (aynı konum+crc).

### STACK-VM FAZI KARAKTERİZE (V444-2)
- **İKİ İMLEÇ**: L1 (esi) 22.316 iterasyon · L2 (ebp) 9.376 — ikisi de
  yığını 0x2f7b58→0x2f70e0 aralığında çoğunlukla −4 adımla tarıyor;
- **push/ret dispatch: L1 105 · L2 113 tekil handler** — yığın-VM
  yorumlayıcı;
- **257 dönem dönüşümü** (129 L1 / 128 L2 dönüşümlü) — üretici/işçi
  çiftinin yığın katmanı;
- sabit 0x44c220fe dosyada 2 kez (0x17c843, 0x975c4e).

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (zirve — tam yol kanıtlı)** · SING 94,0→**94,5** (stack-VM
iki-imleç mimarisi) · GENEL 97,6→**%97,8** · çatlak yok.

## Canlı
Kampanya SING shard-0 sürüyor (355+/1303 · hit 0). İndirme 26. tur bitti
(429 + download-uçnoktası HTTP 000 — desen sürüyor).

## Arşiv
14fc998 → (V444: 8a + 8b ham [v444u1 iz gz — sha kanıtlı 25.026.050
satır] + 8c doğrulama + 8d kapanış).

## V445 Önerisi (seans kapanışı)
- **Tekrar koşu** (bütçe 128,2M): verdict determinizmi — ON DOKUZUNCU
  çapa 25.026.050 satır + MessageBoxW'NİN AYNI TALİMANDA yeniden üretimi;
- stack-VM handler cenazusu (L1/L2 dispatch hedeflerinin sınıflandırılması);
- verdikt anahtar evrimi (keylog 120,5M-128,1M);
- dört-tur seans kapanışı (V442+V443+V444+V445).
