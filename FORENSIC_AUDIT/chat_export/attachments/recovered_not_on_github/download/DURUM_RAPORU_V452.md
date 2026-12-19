# DURUM RAPORU — V452 (2026-12-09) — SEMBOLİK YENİDEN-OYNATMA TURU

## Turun Kanıtlanmış Başlıkları

### SEMBOLİK YENİDEN-OYNATMA: 126/126 · SAPMA 0 (V452-4) — turun ana hedefi GERÇEKLEŞTİ
Mesaj üretim mekanizması bağımsız uygulamada yeniden oynatıldı:
- **char[t] = slot_içeriği · slot = 0x2f705c + ALU(img_t, bl_t)** — indeks
  HESAPLANIR (izden okunmaz), slot içeriği röleden alınır;
- üretilen 126 karakterin TAMAMI doğru → **sapma 0**;
- yeniden üretilen metin: *"File corrupted! This program has been
  manipulated and maybe\nit's infected by a Virus or cracked. This file
  won't work anymore."* — **özdeşlik TRUE**.
Mekanizma artık yalnız doğrulanmış değil, **YENİDEN ÜRETİLMİŞ** durumda.

### İNDEKS SABİTLİK TEOREMİ (V452-4/L1) — V451 hipotezi teorem oldu
- **ALU(img, bl) = 12 · 126/126** (yeniden-hesap = iz-EAX);
- girdilerin HEPSİ turlar arası sabit: **img = 0x99** (tekil) ·
  **bl@movzx = 0xc0** (tekil) · **EDI@movzx = 0x10607b5f** (tekil);
- sonuç: 27 talimatlık zincir (ret → movzx eax,[edi] → xor al,bl → ror →
  ^0xee → inc → ^0xb8 → neg → rol → not → neg → inc → xor bl,al → … →
  **mov edx,[esp+eax] @ 0x1061a460**) bir **SABİT-12 HESAPLAYICI** —
  indeks tiyatrosu. t-bilgisi YALNIZ tablo içeriğinden akıyor.
- EIP dizisi 126 turda özdeş (L2): 1077d1f4 → 106dfd73 → … → 1061a460.

### TABLO-DOLDURMA ENVANTERİ (V452-2/3) — 1.386 yazımın tam haritası
- slot **0x2f7068** (= ESP 0x2f705c + indeks 12 — ikisi de tekil 126 turda);
- tur başına **11 yazım**, offset/eip/boyut profili 126 turda özdeş;
- karakter slota **iki kez** yazılıyor: **+6287** (0x106d002d) ve
  **+21551** (0x106e6cc7 — doldurucu, okumaya 1961 insn kala) — ikisi de
  değer==char 126/126; diğer 9 yazım ara-değerler.

### KARAKTER RÖLESİ: 6 KONTROL NOKTASI × 126/126 (V452-4/L3)
```
+ 5901  YAZ 0x2f7108 (u16) 0x1074e857   ← veri düzlemine İLK GİRİŞ
+ 6287  YAZ 0x2f7068 (u32) 0x106d002d   ← slot doldurma #1
+21551  YAZ 0x2f7068 (u32) 0x106e6cc7   ← doldurucu (son yazım)
+22034  YAZ 0x2f7102 (u16) 0x10593048   ← sahneleme (tur-sonu değeri)
+22702  YAZ 0x2f711c+2t   0x10789d5a    ← UTF-16 tampon yazımı
+23512  OKU 0x2f7068       0x1061a460   ← üretim okuması (mov edx,[esp+eax])
```
Hepsi değer == char[t], 126/126. V450/V451'in "83+1 üretim yolu" ayrımı
kapandı: **okuma TEK ve evrensel** (+23512); tur farkları üretim öncesi
doldurma/sahnede.

### OLAY-İZ İSN HİZALAMASI (Y442)
Olay günlüğü insn sayacı = iz insn sayacı **+ 1** (üç bağımsız noktadan
doğrulandı: okuma 123288316↔123288315 · ret 123288290↔123288289 ·
doldurucu 123286355↔123286354). Olay↔iz birleştirmesi **EIP kimliğiyle**
yapılır.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 98,5→**99,0** (+0,5 — sembolik yeniden-oynatma
sapma 0 + indeks sabitlik teoremi + röle 6×126/126) · GENEL 99,0→**%99,1** ·
çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
üretim okumaları 126/126 (tek nokta) · röle 6×126/126 · tablo envanteri
1.386 yazım · ALU yeniden-hesap 126/126 · mesaj yeniden-üretim 126/126 sapma 0.

## Canlı
Kampanya SING shard-0: ckpt 387 (sandbox dönüşümü süreçleri durdurdu —
yeniden başlatılacak). İndirme 28. tur (yeniden başlatılacak).

## Arşiv
… → 69e46e0 (V451-8) → V452 push'u (bu teslimat): rapor + JSON'lar +
v452_1 iz-çekirdek cache'i + v452_2 envanter + v452_4 yeniden-oynatma
çıktıları + betikler + Y442-Y444.

## V453 Önerisi
- **char DEĞERİNİN KÖKENİ**: +5901 yazısının (0x1074e857 → 0x2f7108) yazmaç
  kaynağı — değerin hesaplama düzleminde nerede doğduğu (t-kanalın veri
  düzlemine girişinden ÖNCEKI halka; indeks düzlemi sabit olduğuna göre
  değerin kendisi t-kanalı taşıyor);
- EBX bl-yörünge çevrimi (c0→cc güncellemesi tur içinde geri alınıyor —
  geri alma noktasının bulunması);
- SING shard-0 yeniden başlatma + indirme turları.
