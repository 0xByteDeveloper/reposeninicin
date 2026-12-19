# DURUM RAPORU — V456 (2026-12-09) — KAMPANYA KURTARMA + RESTART TURU

## Turun Kanıtlanmış Başlıkları

### EN SERT GERİ-DÖNÜŞÜM: TAM KURTARMA (V456-0) — turun ana bulgusu
- 16:14 geri-dönüşümü öncekilerden sertti: work/binaries/ (4 DLL),
  v414s3_* (SING tam iz), v416_2a_yuruyus + etki_haritasi, log/, **ckpt_s1**
  ve .gh_token GİTTİ; ckpt_s0 (426 birim) + sing_runtime_dump.bin KURTULDU;
- geri kurulum GitHub arşivinden (blobless klon, HEAD=f2907b2 — zincir
  doğrulandı): v427u2 üçlüsü → **v433_0 birebir regen**;
- **regen sha üçlüsü V433 kayıtlarıyla TAM** (tamiz c7b759c8… · keylog
  c218600b… · olay 96858844…);
- **DETERMINİZM KANITI #7**: orijinal V414s3 koşusu (V418-6a arşivi, 7.653
  kayıt) ↔ v427u2 koşusu (7.657 kayıt) — tam-dosya farklı (iz-pencere
  farkı, BEKLENDİ) ama **WALK BANDI 820/820 BİREBİR** (band sha
  d11adc2d0fb56b41 iki koşuda özdeş) + olay_okuma bandı 1.378/1.378;
- UNPACKED DLL sha a5f7a7bf… TAM (V449-0 kaydıyla) · venv bağımlılıkları
  (capstone 5.0.7 / numpy 2.1.3 / unicorn 2.1.4) yeniden kuruldu.

### POZİTİF KONTROL: KURTARILAN ZİNCİR DOĞRULANDI (V456-1)
- v418_2c kontrol: yasal 1-bayt 3.352/3.352 · taban k=0x8128c1fc ✓ ·
  kısıtlı tarama **TEK hit** (k=0x8128c102 skalar doğrulandı) ·
  çapraz c1=0 c2=0 · 24 sn;
- ardından **s0 (ckpt-ten 427. birimden) + s1 (sıfırdan) paralel başlatıldı**
  — 2 çekirdek 2 shard, hedef k=0x0702c7c1.

### İNDİRME: EGRESS HARİTASI ÇİZİLDİ (V456-2) — 429'ün kimliği
- 429 gövdesi `nginx/1.30.7` = **sandbox egress katmanı** (archive.org
  değil!) · ana etki alanı archive.org: TCP RED · erişilebilir 3 düğüm
  (ia801607/ia601607/ia801500) HEPSİ 429 — **1KB Range ve dizin indeksi
  dahi 429** → kıstım boyut-değil örüntü-tabanlı;
- example.com/github.com 200 · **disk.yandex.com.tr 302 (erişilebilir!)** ·
  WebSearch'te yansı YOK → otomatik tek yol archive.org;
- 29. tur watcher: 3 düğüm dönüşümlü · 900sn aralık · `-C -` (pencere
  açılırsa kaldığı bayttan sürer) — 259 deneme/4 gün 429 deseni bozulursa
  otomatik yakalar.

### İZLEME (V456-3) — restart sonrası ilk anlık görüntü
- s0: **426/1303** (medyan 45sn · ort 160,5sn — V455 profiliyle özdeş) ·
  ETA ~39 sa; s1: **1/1303** (137sn) · ETA ~49 sa (paralel);
- kapsam **%16,4** (427/2606) · λ=0,49 · **P(0 hit)=%61** — V455
  öngörüsüyle birebir; hit 0 (beklenen aralıkta);
- ağır kuyruk 9 birim (530 dk toplam) — profilden biliniyor, sürpriz yok.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING **100,0 (korundu — V456 altyapı/operasyon
uru)** · GENEL **%99,3 (korundu)** · çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
oracle 5.901/5.901 · bağımsız üretim 126/126 (hepsi korundu) +
**determinizm kanıtı #7 (yeni)**.

## Canlı
- kampanya SING: s0 426/1303 · s1 1/1303 · paralel · hit 0 · hedef
  k=0x0702c7c1;
- indirme 29. tur (3 düğümlü watcher, 900sn).

## Arşiv
… → f2907b2 (V455-8) → V456 push'u (bu teslimat): rapor + JSON'lar +
v456_0/2/3 betik ve çıktıları + kurtarma/izleme kayıtları.

## V457 Önerisi
- HANDLER VERİ-AKİŞ GRAFİĞİ L1 (105 handler — V447 önerisi): her L1
  handler'ın çalışma penceresindeki FETCH/STORE hücre kümesi → handler
  düzeyinde girdi→çıktı haritası; 126 turda küme değişmezliği (birebirlik
  testi) → tur-grafının bileşimi;
- (izleme sürer: s1 ilk 50 birim dolunca hız profili güncellenir.)
