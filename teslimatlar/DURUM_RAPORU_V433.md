# DURUM RAPORU — V433 (2026-12-08)

## Turun Kanıtlanmış Başlıkları

### b133 ÜÇ EKSEN KESİN #7 + b134-b136 BONUS (V433-1 / Y395)
v433u1 (bütçe 105,15M — Y385 üst-seviye: b133 komiti + b134 yürüyüşü +
b134 komiti en kötü durum; iz #101,0M'den — 4.150.000 satır, Δ≠1=0):
- **b133**: yürüyüş @#103.712.491 (zincir öngörüsü TAM: b132 commit
  103.672.997 + 39.494 → **18/18**) · taban 0x106c435b · 18.708 bayt ·
  commit @#104.011.824 — denklem **+0 (53/53)** · crc 0x3c8fbf45 == statik
  → **YASA 133/133** · gövde **16.0** talimat/bayt.
- **BONUS**: aynı iz **b134** (@104.051.318 · 0x10bf8e87 · 29.717 B) ve
  **b135** (@104.566.289 · 0x107497fe · 843 B) — **ÜÇ-EKSEN TAM**;
  **b136** yürüyüşü de görüldü (@104.619.276 · 0x1060f327 · zincir **21/21**
  +0) — **YENİ REKOR gövde 45.024 bayt** (b120'nin 42.737'sini aştı);
  komiti bütçe dışı (105.339.665 > 105.150.000 — 189.665 kısa kaldı).
- **YEDİNCİ ikili-katman çapa**: ham-iz **2.700.000/2.700.000 satır
  TAM-BAND birebir** [101,0M, 103,7M) — önceki izin (v432u1) TAMAMI;
  **üst üste ikinci kez** (tarihte ilk). 4 olay çapası önek birebir.

### ÜRETİCİ ÜÇLÜ KOL YASASI — KAPALI FORM (V433-2 / Y396)
EAX_kolu'nun üretim zinciri çözüldü (0x10bbb5fa kaynağı — V432'nin
kalan bilinmeyeni):
```
0x10bb16ff not ecx        ; ECX = ~A   (A = [EBP]_eski)
0x10bb1701 test bx,0x7979 ; (junk)
0x10bb1706 clc            ; (junk)
0x10bb1707 cmp esi,imm    ; (junk)
0x10bb170d not eax        ; EAX = ~B   (B = [EBP+4]_eski)
0x10bb170f cmp ebp,esp    ; (junk)
0x10bb1711 and ecx, eax   ; ECX = ~A & ~B  → 1. imza ECX_kolu
0x10bb1713 jmp 0x10bbb5fa
(paralel kol)             ; EAX_kolu = A & B (NOT'suz AND)
```
**ÜÇLÜ YASA (De-Morgan ailesi)**: EAX_kolu = A&B · ECX_kolu = ~A&~B ·
**RVA = A⊕B** · TABAN = 0x10000000|(A⊕B) — **14/14 eski + 17/17 yeni
koşu bandı = 18 benzersiz bant TAM** (b133-b136 taze doğrulama).
- **A** = V431 dword borusunun çıktısı (parmak izi 10/10: fetch→f^EBX→
  +imm→rol1/inc/not/ror1→EBX-rulo) — her döngüde taze.
- **B** = OR-pay bileşimi — **önceki döngünün GAP'ında üretilir**
  (yürüyüş−1.104), 8 komutluk yığın rölesiyle taşınır → **RVA = A⊕B
  zincirli-ikili-pay yapısı** (chained two-share).
- Fetch köprüsü **28/28**: üretici durum makinesi tamamen fetch akışından
  besleniyor. Öz-checksum yasasının kökü (132/132 → 136'ya taşındı) bu
  borudan crc imzasıyla yazılıyor.

### İŞÇİ MİNİMAL GRAMER — BAYT BORUSU AİLE-DÜZEYİNDE KAPANDI (V433-3 / Y397)
- **46/46 kaçak imza ≤3 sabitle kapanıyor** (|G|=1: 6 · |G|=2: 31 ·
  |G|=3: 9 — aç-gözlü küme-örtüsü); **veri-bağımlı (≥7 sabit) imza YOK**.
- Sabit sözlüğü 25 değer; ilk dördü (0x48/0x03/0x01/0x00) 95 dilimin
  67'sini kapsıyor; kuyruk 21 tekil sabit (1-3 imzada). Sabitler gövde kod-anlık-değeri değil (4/95) →
  **fetch edilen dword akışından** (aile-kararlı — V431 rolling-key
  birleşimiyle tutarlı).
- BL-türev hipotezi **reddedildi** (94/504 < %31 yanlış-eşleşme tabanı).
- V432'nin "~73 veri-bağımlı aday" kalıntısı çözüldü: **çok-sabitli
  ailelermiş**. İşçi modeli v4: 120 aile = 59 TAM + 46 kaçak (100%
  kapalı) + 15 yapısal.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 97,0→**98,0** · SING 86,5→**88,0** · GENEL 92,8→**%94,0** · çatlak yok.
(Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## Canlı
Kampanya SING shard-0: 212/1303 (ağır birim — CPU paylaşımıyle sürüyor) ·
hit 0 · beklenti ~3. İndirme 19. tur: deneme 1-2 — üç şema da (birincil
ia801605 / yedek / http) 429. Sandbox geri-dönüşümü notu: v414s3 iz
bağımlılıkları v427u2'den deterministik geri-kuruldu (sha kayıtlı —
kampanya iç assert'leri [819/819 EBP serisi, derleyici↔skalar 0 uyumsuzluk]
geri kurulumu bağımsız doğruladı).

## Arşiv
91fd4e7 → (V433: 8a ana + 8b ham [v433u1 iz gz ~29 MB] + 8c doğrulama +
8d kapanış). İz .txt'si sha-özdeşlik sonrası silinecek (377 MB → disk
disiplini).

## V434 Önerisi
- **b136 komit testi** — bütçe 106,12M (Y385 üst-seviye yeni rekor gövde
  45.024 ile: b136 komiti ≤105.339.665 + zincir 39.494 + b137 komiti en
  kötü 720.389) — tek koşuda 3-6 döngü daha;
- İşçi sabitlerinin fetch-kökeni (dword akışından sabit üretimin kapalı
  formu) + üretici A/B novelty kökü (boru girdisi [EDI] ve OR-pay
  kaynaklarının izi);
- Kampanya sürdürme · indirme 20. tur.
