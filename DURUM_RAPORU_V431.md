# DURUM RAPORU — V431 (2026-12-08)

## Turun Kanıtlanmış Başlıkları

### b121 ÜÇ EKSEN KESİN #5 + b122 ÜÇ EKSEN BONUS (V431-1 / Y385)
v431u1 (bütçe 102,26M, iz #101,0M'den — 1.260.000 satır Δ≠1=0):
- **b121**: yürüyüş @#101.805.015 · commit @#102.194.764 — denklem
  **+0 TAM (41/41)** · crc 0x7e61bb61 — **sıfır fark → YASA 121/121**
  · zincir +0 → **ZİNCİR 6/6** · gövde **16.0000 talimat/bayt**
  (389.744/24.359).
- **b122 (BONUS — bir tur erken)**: yürüyüş @#102.234.258 · taban
  0x106b3d0c · 67 bayt · commit @#102.235.335 — denklem **+0 (42/42)**
  · crc 0xf75a5a4e == statik → **YASA 122/122** · zincir +0 →
  **ZİNCİR 7/7** (b121 commit + 39.494 = 102.234.258).
- **b123 zincir öngörüsü**: yürüyüş-başı @#102.274.829 (V432 testi).
- **BEŞİNCİ ikili-katman çapa — en geniş**: 4 olay çapası + ham-iz
  **850.000/850.000 satır TAM-BAND birebir** ([101,0M-101,85M] — v430u1
  izinin tamamı).

### ÜRETİCİ ÜRETİM ZİNCİRİ KOMUT-SEVİYESİNDE ÇÖZÜLDÜ (V431-2 / Y386-Y388)
GAP-4 bandı (39.495 satır) + capstone çözümleme:
- **KELEBEK 5/5**: ECX_pre=0xf9ff69d5 · EAX_final=0xf9a30010 →
  RVA=0x5c69c5 = b121 tabanı ✓ (üst-bayt çifti 0xf9/0xf9 · M üst-baytı
  0x06 == EAX_mid üst-baytı).
- **17 adımlık gerçek komut zinciri**: `f=[EDI]` (baytkod imleci
  0x106f0d55) → `xor ecx,ebx` (ROLLING KEY) → `add 0x43cb2bf6` (anlık)
  → `rol1 → inc → not → ror1` → **EBX-rulo + ESI imleç ilerlemesi**
  (0x105d63b7) → çok-adımlı fetch zinciri → `[EBP]=0x0600962a`
  (yazma dökümü @#101.795.986 ✓) → `mov ecx,[ebp]` → NOT/NOT/XOR → RVA.
- **TOHUM DÜZELTMESİ (Y388)**: V430-2'nin "tohum 0xfffaec0a sabiti"
  HESAPLANIYOR: `ror1(not(inc(rol1(g+C))))` — sabit-görünümlü değerler
  zincir ürünü olabilir; komut-seviyesi doğrulama şart.
- **ROLLING-KEY BİRLEŞİMİ**: üretici dword borusu SING iç-çevrimiyle
  AYNI yapı (fetch[imleç] → xor EBX → dönüşüm → EBX-rulo → imleç+4;
  malzemeleştirici [ESP+EAX] da üreticide) — tek VM ailesi.
- 0x0605aa20 (GAP'a özgü) imge içinde YOK → baytkod fetch zincirinden
  hesaplanıyor (V432: kalan parça).

### SING İŞÇİ GÖVDELER EVRENSEL YAPI (V431-3 / Y386-Y387)
- **EBX ROLLING-KEY KEŞFİ**: dword borusu `ECX = 0x4fea55aa − (f ^ EBX)`
  — v1/v2'nin "aile sabiti C" yanılsaması = o andaki EBX durumu!
- **Kapalı form 1228/1228**: A1 (`not→add K→neg→dec→neg`) 756 ·
  X2 (`neg→ror17→dec→xor 0x271E77E2`) 472 + ror17-ailesi adres-artıllı
  208+ — hepsi kapalı-form birebir.
- **Bayt borusu 746/746**: AL = ((raw^BL−1)^0x48)−1 · BL-rulo
  720/721.
- **Terminal dispatch 634/634 · EBX kapanışı 634/634 · ESI+4 işaretçi
  tüketimi 757≈746**.
- 132 imza → 120 kanuni aile (45 gövde sınır-dışı) · 74 aile uçtan
  uca %100 (437 gövde) · tüm ailelerin boru yapısı tanımlı.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 95,0→**96,0** · SING 83,5→**85,0** · GENEL 90,4→**%91,6** ·
çatlak yok. (Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## Canlı
Kampanya SING shard-0: 211'den devam (arka plan) · hit 0 · beklenti
~3 · indirme 17. tur (deneme 3: 429 — sürüyor).

## V432 Önerisi
- b123 testi — bütçe ≥102,32M; zincir öngörüsü @#102.274.829
- Üretici: 0x0605aa20 üretim zinciri (bant-içi [EDI] fetch değerlerinin
  izden çıkarımı) + EAX_mid kolu → kapalı form
- İşçi gövdeler: kalan 46 ailenin uçtan-uca kapanışı + model v3
- Kampanya sürdürme · indirme 18. tur
