# DURUM RAPORU — V455 (2026-12-09) — KAMPANYA HIZLANDIRMA TURU

## Turun Kanıtlanmış Başlıkları

### ÇİFT-KOŞU TESPİTİ + SHARD-1 PARALEL BAŞLATMA (V455-0) — turun ana bulgusu
- **eski oturumdan kalan İKİNCİ shard-0 süreci** tespit edildi (PID 1572,
  %83,9 CPU) — iki süreç AYNI shard'ı tarıyordu, 2 çekirdeğin tamamı tek
  shard'a gidiyordu;
- çift koşu kapatıldı → **shard-1 (1303 birim) ilk kez paralel başlatıldı**;
- pozitif kontrol GEÇTİ: k=0xd2de0f0d (beklenen değer) ✓;
- uzay taraması **2× hızlandı**: her çekirdek bir shard.

### KÜMÜLATİF SÜRE YANILSAMASI DÜZELTİLDİ (V455-1→2, Y449)
- V455-1 ETA'yı 691 saat hesapladı — **HATALI**: ckpt `sure_sn` alanı
  birim-süresi değil **süreç-kümülatif** süre (9 restart = 10 segment);
- gerçek birim süreleri segment-içi artışlardan: **medyan 47 sn · ort
  164 sn · toplam 19,0 sa CPU** (691 sa değil);
- dağılım: %56 <1dk · %37 1-5dk · ağır kuyruk yalnız 9 birim >20dk
  (maks 91 dk).

### DÜZELTİLMİŞ ETA: TAM UZAY ~59 SAAT ≈ 2,5 GÜN (V455-2)
- shard-0 kalan 877 birim × 164 sn ≈ 40 sa;
- shard-1 sıfırdan 1303 × 164 sn ≈ 59 sa (paralel);
- medyan-tabanlı iyimser senaryo ~17-24 saat;
- **k-hit beklentisi (model λ=3,0) bu pencerede sınanacak** — kampanya
  artık uzun vadeli değil, GÜNLER içinde tamamlanır.

### POISSON DURUMU: 0 HİT ALARMSIZ (V455-2)
- kapsam %16,3 (426/2606) · λ(şimdiye kadar)=0,49 → **P(0 hit)=%61**;
- shard-0 tamamlanınca λ=1,5 → P(0)=%22; tam uzayda λ→3,0 — asıl sınama
  bitiştedir.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0** · SING **100,0 (analitik eksen — korundu)** · GENEL
**%99,3** · çatlak yok. V455 OPERASYONEL turdu: kampanya 2× hızlandı,
ETA 2,5 gün.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
oracle 5.901/5.901 · bağımsız üretim 126/126 (hepsi korundu).

## Canlı
- kampanya SING: **shard-0 426/1303 (~40 sa kaldı) · shard-1 0→çalışıyor
  (~59 sa) · hedef k=0x0702c7c1 · hit 0**;
- indirme 28. tur · 429 sürüyor (8+ deneme).

## Arşiv
… → 482cef6 (V454-8) → V455 push'u (bu teslimat): rapor + JSON'lar +
v455_1/2 analiz çıktıları + betikler + Y449.

## V456 Önerisi
- kampanya izleme turu: iki shard ilerleme + hız profili + hit analizi
  (tam uzay bitince λ=3,0 sınaması);
- handler veri-akış grafiği L1 kümesi (105 handler — V447 önerisi);
- indirme: alternatif arşiv düğümleri + zaman penceresi stratejisi.
