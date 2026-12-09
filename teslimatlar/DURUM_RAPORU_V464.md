# DURUM RAPORU — V464 (2026-12-09) — İZLEME-5: AĞIR-BİRİM + İLK TEMİZ HIZ PENCERESİ

## Turun Kanıtlanmış Başlıkları

### KAMPANYA SAĞLIĞI: İKİ SHARD DA CANLI (V464-1)
- süreçler: s0 PID 3338 (%68,3 CPU) · s1 PID 3340 (%69,1 CPU) · uptime 62 dk
  · yeniden başlatma 18:54:55'ten beri kesintisiz;
- **s0 ağır-birim (427) durumu**: 3.724 sn (62 dk) çalışıyor — tarihsel ağır
  kuyruk maksimumu 5.495 sn (91,5 dk — V455) HÂLÂ AŞILMADI; rekor-adayı
  pencere açık, bitişte yeni ckpt satırı yazılacak;
- s0 tarihsel dağılım (416 birim-süre artışı, Y449 yöntemi): medyan 47,1 sn ·
  ort 164,3 sn · maks 5.495 sn · >20dk yalnız 9 birim.

### S1 İLK TEMİZ HIZ PENCERESİ (9 birim — restart-sonrası ilk ölçüm)
- birim süreleri: [945,7 · 12,4 · 165,2 · 33,9 · 1.604,3 · 164,6 · 12,0 ·
  147,1 · 38,6] sn → **medyan 147,1 sn · ort 347,1 sn**;
- **birim hızları: medyan 4,36 M-lane/sn · ort 4,29 M-lane/sn** (solo-çağ
  4,75-4,97 M/sn'ye göre ~%8-12 çift-süreç çekişme maliyeti — kabul);
- bulgu: s1 pencere medyanı (147 sn) s0 tarihsel medyanının (47 sn) ~3 katı ·
  >20dk oranı 1/10 (%10) vs s0 %2,1 — **küçük örneklem uyarısıyla**: shard-1
  birimleri gerçekten pahalıysa ETA uzar; birkaç yüz birimde netleşir.

### KAPSAM + POISSON (λ=3,0 modeli)
- kapsam **436/2.606 = %16,73** · λ(şimdi)=0,502 · **P(0 hit)=%60,5** · hit 0
  (alarm yok — beklenti içinde);
- ETA: s0 kalan 877 birim → medyan 11,5 sa / ort 40 sa · s1 kalan 1.293
  birim → medyan 52,8 sa / ort 124,7 sa · **tam uzay = max(s0,s1): ~2,2-5,2
  gün** (V455'in 2,5 günü ile uyumlu geniş aralık; s1 dağılımı netleşince
  daralır).

### İNDİRME CEPHESİ (izleyici-30 tasarımı)
- son denemeler 19:40: ia801607/ia601607/ia801500 → **Hepsi HTTP 429** —
  alan-adı düzeyi kalıcı kıstım (Y453 kanıtı) aynen sürüyor; otomatik cephe
  kapalı, insan-oturumu yolu bekliyor.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0** · SING **100,0** · GENEL **%99,3** (kampanya %16,7'ye çıktı) ·
çatlak yok. Bu tur OPERASYONEL: kampanya canlı + ilk temiz hız penceresi
ölçüldü + Poisson durumu güncellendi.

## Canlı
- kampanya SING: s0 426/1303 (birim 427 ağır — 62 dk) · s1 10/1303 (medyan
  147 sn) · hedef k=0x0702c7c1 · hit 0;
- hit gelirse ANINDA λ analizi (yamalı skalar doğrulama hazır — V460 pozitif
  kontrol tekniği).

## Arşiv
0787013 (V463-8) → V464 teslimatı: bu rapor + v464_1_izleme5.json +
v464_1 betiği.

## Sonraki Tur (V465)
- 0x2f70f8/0x2f710c VM durum makinesi tam haritası (V463 uzatma önerisi);
- s0 ağır-birim bitiş kontrolü (ckpt 427. satır yazıldı mı).
