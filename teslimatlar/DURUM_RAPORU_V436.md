# DURUM RAPORU — V436 (2026-12-08)

## Turun Kanıtlanmış Başlıkları

### b147 KOMİT + b148-b150 — DÖRT ÜÇ-EKSEN + b151 (V436-1)
v436u1 (bütçe 108,75M — Y385/Y395 rekor gövde 59.653 ile yeniden kalibre;
iz #101,0M'den — 7.750.000 satır, Δ≠1=0):
- **b147**: yürüyüş @#106.749.045 (zincir **35/35** +0) · taban
  0x1070a63f · **59.653 B (REKOR)** · commit @#107.703.498 — denklem
  **+0 (67/67)** · crc 0x10c057bb == statik → **YASA 147/147**.
  **ÖNCÜL BİREBİR** (konum + crc — üst üste İKİNCİ tur).
- **b148**: yürüyüş @#107.742.992 (zincir öngörüsü birebir) · taban
  **0x106d325c — KOŞU-ÖNCESİ ÖNGÖRÜLEN TABAN BİREBİR DOĞRULANDI** (ilk
  kez) · 7.048 B · commit @#107.855.765 — **ÜÇ-EKSEN TAM**.
- **b149** (0x10556f88 · 8.538 B) · **b150** (0x105ddee1 · 34.150 B) —
  **ÜÇ-EKSEN TAM** → yasa **150/150** · denklem **70/70** · zincir **38/38**.
- **b151** yürüyüşü görüldü (@108.657.265 · 0x10718f48 · zincir +0); komiti
  denklemle 108.811.944 — V437'de.
- **ONUNCU ikili-katman çapası**: ham-iz **5.930.000/5.930.000 satır
  TAM-BAND birebir** [101,0M, 106,93M) — önceki izin (v435u1) TAMAMI;
  beşinci kez. Olay çapaları 4/4.

### Y-KÖPRÜSÜ — ÇİZELGENİN B-ÜRETİMİNE BAĞI (V436-2)
B-payının son yapısı çözüldü:
- **B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k, 7))** — çizelgenin Y hanesi (STATİK)
  B-üretimine doğrudan katkı veriyor: Y_k = w_k ⊕ s_k.
- **r = 7 SABİT** tüm bantlarda (shld cl=0x07 — PRE-state okuma
  düzeltmesiyle; 0x76 eski değerdi).
- Doğrulama: **B-zinciri kapanışı 12/12** (b120-b121, b141-b150) ·
  **u = ROL(w,r) 77/77** shld olayı · tüm D_k = w⊕ROL(w,7) değerleri
  tek-yörünge ailesinde çözülebilir (popcount-çift).
- **Birleşik üretici**: TABAN_{k+1} = 0x10000000 | (A_{k+1} ⊕ Y_k ⊕
  (w_k ⊕ ROL(w_k,7))) — çizelgeden iki statik katkı (A, Y) + tek 32-bit
  bilinmeyen w_k.
- w_k dizisi çıkarıldı (b141-b150) — çizelge dwordlarının tek-dönüşümü
  değil; üretimi boru-akışında (V437 hedefi).

### A-ÇİZELGE: 19/19 + ÖNCÜL 4/4 (V436-1/D)
- b133-b151 = **19/19** birebir; seri b117-b151 = **34/34**.
- **b148-b151 ÖNCÜL 4/4** (v436_pre_ongoru.json — koşu-öncesi).
- RVA = A⊕B kapalı çevrim: yeni 3 bant (b149-b151) + seri **11/11**.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 99,5→**100,0** · SING 89,5→**90,0** · GENEL 95,5→**%96,0** · çatlak
yok. (Katman 1 değişmedi.)

## Canlı
Kampanya SING shard-0 sürüyor (213/1303 · hit 0). İndirme 21. tur V437
kapanışında. v437u1 koşusu başlatılıyor (bütçe 109,86M).

## Arşiv
78711fd → (V436: 8a ana + 8b ham [v436u1 iz gz ~54 MB, sha kanıtlı
7,75M satır] + 8c doğrulama + 8d kapanış).

## V437 Önerisi
- **b151 komit testi** — denklem 108.811.944;
- **b152 TABAN ÖNCÜL testi** — A_b152 (çizelge 0x2271c188) ⊕ B_b152
  (0x22cae305 — v436u1 izinden üretildi!) → koşu-öncesi hesaplanacak;
- **w_k kökünün üretimi** — boru programı çözümlemesi (tek kalan
  bilinmeyen);
- ON BİRİNCİ tam-band çapası (v437u1 ⊇ v436u1 tamamı — 7.750.000 satır);
- kampanya sürdürme · indirme 21. tur.
