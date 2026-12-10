# DURUM RAPORU — V462 (2026-12-10) — L2 SÖZLÜK TAM DÖKÜM TURU

## Turun Kanıtlanmış Başlıkları

### L2 SÖZLÜĞÜNÜN İLK TAM SÜRÜMÜ (V462-1)
- **41/41 L2 handler** TAM kayıt: rol · çalışma-tur sayısı · **oku/yaz
  HÜCRE KÜMELERİ (tam listeler)** · oku/yaz çekirdekleri (kesişimler) ·
  per-tur Jaccard min · değer aileleri (en sık 6);
- 40/41 tam tur-değişmez (J_oku=J_yaz=1,0) — V458'in sayı-tutan
  'roller' bölümünün hücre-listeli TAM sürümü;
- **bud ≠ tam ÇÖZÜLDÜ**: v447_1 sabit sözlüğü (1.029 sabit +
  dönüştürücü dağılımı shr/rcl/ror) — L2 handler ADRES SÖZLÜĞÜ
  İÇERMİYOR; bu döküm = L2 handler sözlüğünün ilk tam hali.

### FRINGE 0x1060533d TAM KARAKTERİZASYON (V462-2)
- J(oku)=0,143 · J(yaz)=0,083 (V458 ile birebir tutarlı); oku 14 hücre ·
  yaz 12 hücre TAM LİSTE ile;
- örnek döküm (t=0..3): kuyruk 0x2f7058 ← İŞLEYİCİ ADRESLERİ
  (0x1060533d, 0x105e4647, 0x10bd2a62, 0x10571be9, 0x106baaeb,
  0x107231db…) + sayaç yazmaları (0x2f7060←0 · 0x2f7070←0x2f791a ·
  **0x2f705c←t+1** · 0x2f7084←0x2f7b48 · 0x2f7088←0x10000000 ·
  **0x2f7094←0x83-ailesi**) — tur-geçiş işleyicisinin trafik dökümü
  ilk kez hücre+değer düzeyinde kayıtlı;
- **#17 (t+1) kanalının YAZARI = fringe 0x1060533d** — V461'in 17/17
  kanal sentezi bu bulguyla mühürlendi.

### KANAL-KÖK HÜCRE KARAKTERİZASYONU (V462-3, V461 uzantısı)
- 0x2f70f8 (#1 kaynağı): 2.306 yazma/126 tur · yazarlar 6+ talimat ·
  değerler {0x0(515), 0x2(377), 0x6(367), işleyici adresleri, 0x86,
  0x3025e198, 0x97(80), 0x93(80)} — tip trafiği + işleyici geçişleri;
- 0x2f710c (#11 kaynağı): 7.325 yazma/126 tur · değerler {0x0(524),
  0x1057d291(504), 0x10b865c1(504), …} — VM işleyici yazmacı.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING **100,0 (korundu)** · GENEL **%99,3
(korundu)** · çatlak yok. V462 ile handler veri-akışı cephesi (V447
önerisinden beri): L1 75/75 → L2 41/41 TAM SÖZLÜK → kanal kimlikleri
17/17 → fringe hücre-dökümü — DERİN KARAKTERLENDİRME BLOĞU TAMAMLANDI.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65
· oracle 5.901/5.901 · bağımsız üretim 126/126 · **DFG L1 75/75 + L2
41/41 (tam sözlük)** · karakter 126/126 · ızgara 126/126 · kanal 17/17
· determinizm 8 kanıt.

## Canlı
- kampanya SING: s0 426/1303 (ağır birim sürüyor) · s1 5/1303 · hit 0;
- indirme 30. tur.
