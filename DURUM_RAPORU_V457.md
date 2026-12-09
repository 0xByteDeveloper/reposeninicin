# DURUM RAPORU — V457 (2026-12-09) — HANDLER VERİ-AKIŞ GRAFİĞİ TURU

## Turun Kanıtlanmış Başlıkları

### GRAF TAM TUR-DEĞİŞMEZ (V457-1) — turun yapısal ana bulgusu
- 105 L1 handler sözlüğünün 76'sı bölgede çalışıyor (21.169 çalışma);
  **75/75 handler'ın hücre kümeleri Jaccard 1,000** — saçak SIFIR:
  hangi hücreyi okuyup yazacağı turdan tura TÜMÜYLE sabit;
- tur çalışma seti: **37 oku + 38 yaz hücre** (tur0 ↔ tur125 özdeş);
  ikili graf 926 kenar · yoğunluk 0,312;
- roller: 76 handler'ın tamamı dönüştürücü (okur+yazar); hücre rolleri:
  0x2f7b40 yalnız-okunan (kaynak) · 0x2f710e/0x2f711c yalnız-yazılan
  (word, anahtar düzlemi);
- EBP (L1 imleci) deltası: tipik 4-37 bayt/çalışma · 2 geri-sıçrama
  (2,1e9/4,0e9 işaretsiz = imleç yeniden yükleme — dönem geçişleri).

### DEĞER-DÜZLEMİ AYRIŞMASI (V457-2)
- 38 yaz-hücresi: **5 ANAHTAR** (değer dizisi 126 turda özdeş: 0x2f70e0,
  0x2f70e4 dword + 0x2f70f2, 0x2f710e word + 0x2f711c) · **33 VERİ**
  (değer turdan tura değişir) — V448-1b'nin yazmaç-düzeyi ayrışmasının
  HÜCRE mekanizması çözüldü;
- genişlik: 33+3 dword · 2 word — byte-yazma yok (yığın trafiği dword).

### MESAJ KARAKTER KANALI ÇÖZÜLDÜ (V457-3) — turun derin bulgusu
- **0x2f705c'nin turdaki 9. yazması = mesaj karakteri**: 126 turdan
  okunan dizi koşunun KENDİ MessageBoxW metniyle **BİREBİR** (126/126
  karakter: "File corrupted! This program has been manipulated and
  maybe\nit's infected by a Virus or cracked. This file won't work
  anymore.");
- karakteri yazan: **L2 handler 0x1056fc2d** @ talimat 0x107187e6 —
  126/126 tur (tek yazar, tek talimat);
- **126'NIN KÖKENİ KAPANDI** (V448'in açık sorusu): 126 tur = mesajın
  126 karakteri — her tur TAM BİR karakter üretir; VM programı
  karakter-başına bir kez koşar;
- AİLE AYNASI: SING'de t-sayacı hücresi [0x2f705c]=t (V453), MOB'da
  karakter kanalı hücresi 0x2f705c — İKİ HEDEFDE AYNI YIĞIN ADRESİ:
  ailenin yığın-yerleşim imzası.

### TUR SAYACI + DİSPATCH KUYRUĞU (V457-3)
- **6 yedekli tur-sayacı**: 0x2f708c/ec/f4/fe/106 ilk-yaz değeri = t
  (0→125 ardışıl — 126/126) + 0x2f7088 = 0x2f7f00+t (taban+gösterge);
- **dispatch kuyruğu 0x2f7058**: 78.625 yazma (≈624/tur) · değerlerinin
  %55,8'i handler adresi (43.848 hesaplanmış-dispatch hedefi);
- **tur tabanı 0x10702ec6** her turda 0x2f705c'ye #16 yazmasıyla giriyor
  (126/126 sabit) — V447'nin "tur başı EBX:=EBP" kökeninin hücre izi.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING **100,0 (korundu)** · GENEL **%99,3
(korundu)** · çatlak yok. V457 MOB derin-karakterizasyon turudur: V447
önerisinin (handler DFG L1) tam kapanışı + iki açık sorunun (126 kökeni,
değer-düzlemi hücre mekaniği) çözümü.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65
(korundu) + **YENİ**: DFG L1 75/75 Jaccard-1,0 · karakter kanalı 126/126
birebir · tur-sayacı 6/6 ardışıl · tur tabanı 126/126 sabit.

## Canlı
- kampanya SING: s0 426/1303 (ilk restart-sonrası birim ağır — profilde
  bilinen kuyruk) · s1 5/1303 · hit 0 · hedef k=0x0702c7c1;
- indirme 29. tur (3 düğümlü watcher).

## Arşiv
b0a9e64 (V456-8) → V457 push'u (bu teslimat): rapor + JSON'lar +
v457_1/2/3 betik ve çıktıları + Y451.

## V458 Önerisi
- kampanya izleme-2: s1'in ilk 50 birimi + hız profili güncelleme +
  Poisson λ tazeleme (+hit varsa analizi);
- L2 kümesi (113 handler) DFG — V457 yönteminin L2 uyarlaması;
- kanal derinleştirme: 0x2f705c'nin #1-#8, #10-#17 yazmalarının anlamı
  (tur-yerleşim şablonu: 0x2,0x82,0x46,0x7 tekrarları ne üretiyor?).
