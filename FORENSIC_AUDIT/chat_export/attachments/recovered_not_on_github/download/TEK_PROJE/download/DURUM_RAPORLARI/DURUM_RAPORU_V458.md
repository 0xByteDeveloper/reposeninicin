# DURUM RAPORU — V458 (2026-12-09) — L2 DFG + ÇIKTI TAMPONU TURU

## Turun Kanıtlanmış Başlıkları

### ÇIKTI TAMPCNU BULUNDU (V458-2) — turun ana bulgusu
- **grid[t] = 0x2f711c + 2t**: her tur tam bir mesaj karakterini KENDİ
  yuvasına yazıyor — **126/126 karakter birebir** (koşunun kendi
  MessageBoxW metniyle);
- genişlik **word (2)** — tampon **GENİŞ KARAKTER** (LPCWSTR/MessageBoxW):
  mesaj yığında 0x2f711c'den başlayan wchar dizisi olarak MADDENLEŞİYOR;
- yazıcı: **L1 handler 0x1073b5cd** — 126/126 tur (çalışma seti: 29 oku
  hücresi + 158 yaz hücresi = çalışma seti + tüm ızgara);
- keşif yolu: takas analizi — her turun yaz-kümesi tur0'dan **0x2f711c
  düşürüp 0x2f711c+2t ekliyor** (+1/−1): 126 turla birleşim 163 hücre =
  38 çalışma seti + ilerleyen ızgara. İlk hipotez (L2-sadece 0x2f711e+2k)
  YANLIŞTI — düzeltildi (Y452 disiplini);
- zincir tamamlandı: **L2:0x1056fc2d karaktéri 0x2f705c#9'a (sahne hücresi)
  yazar → L1:0x1073b5cd onu 0x2f711c+2t'ye (çıktı yuvası) kopyalar** —
  V457-3'ün #9 kanalının nereye gittiği kapandı.

### L2 DFG (V458-1) — V457 yönteminin L2 uyarlaması
- bölgede **41 L2 handler** (8.820 çalışma) · **40/41 Jaccard 1,0**;
- TEK fringeli handler: **0x1060533d** (126 çalışma = tur başına 1) =
  **TUR-GEÇİŞ işleyicisi**: dispatch kuyruğu 0x2f7058'i 9 kez/tur +
  sayaç hücrelerini 1 kez/tur yazar — J(oku)=0,143 · J(yaz)=0,083:
  fringenin kaynağı ILERLEYEN ızgara + geçiş trafiiği;
- L1∩L2 bölge popülasyonu: 76 + 41 = 117 tekil = V447'nin 116'sı + kayma
  artığı (0x10605e32) — birebir tutarlı;
- not: v447_1'in '105 L1' sözlüğü BUDANMIŞ alt küme — bölgenin gerçek L1
  populasyonu 76 (0x1073b5cd dahil; bud dosyasında yok).

### 0x2f705c TUR-YERLEŞİM ŞABLONU (V458-2)
- 17 yazmanın kimliği: **12 sabit** (#2-#8,#10,#13-#15 + #16=tur tabanı
  0x10702ec6) · **#9 = karakter** · **#12 = 0x2f7f00+t · #17 = t+1**
  (t-türevli) · **#1 (2/6 — 69/57) ve #11 (0x83/87/93/97)** AÇIK
  kanallar (bit-3 uyumu 88/126 — zayıf; doğrusal değil);
- tur-yaz-kümeleri: her tur 38 hücre — değişen tek şey ızgara yuvası.

### KAMPANYA İZLEME-2 (V458-3)
- s0: 426/1303 — restart-sonrası ilk birim 85+ dk (ağır kuyruk üst ucu;
  V455 profili maks 91 dk — sınırda); s1: 5/1303 (1.399 sn; biri 1.000
  sn'lik doğal ağır — fork3 4,17e9 şerit);
- contentİon tespiti: analiz betikleriyle aynı pencere → %63 CPU;
  **çekirdek sabitleme uygulandı** (taskset 0/1) — bundan sonra temiz
  ölçüm; s1 son-3 ort 79 sn → ETA s1 ~28,6 sa (profil);
- kapsam **%16,5** (431/2606) · λ=0,50 · **P(0 hit)=%61** · hit 0.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING **100,0 (korundu)** · GENEL **%99,3
(korundu)** · çatlak yok. V458 MOB'ın mesaj makinesinin SON halkasını
kapattı: karakter üretiminden (V457) çıktı tamponuna (V458) uçtan-uca
hücre-yolları çözüldü.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65
· DFG L1 75/75 · DFG L2 40/41 (fringe=kimlik) · karakter kanalı 126/126
· **çıktı ızgarası 126/126 (YENİ)** · takas 126/126 +1/−1 (YENİ).

## Canlı
- kampanya SING: s0 426/1303 (ağır birimde) · s1 5/1303 · hit 0 ·
  hedef k=0x0702c7c1 · çekirdekler sabitlendi;
- indirme 29. tur (watcher).

## Arşiv
3cc80cc (V457-8) → V458 push'u (bu teslimat): rapor + JSON'lar +
v458_1/2/3 betik ve çıktıları + Y452.

## V459 Önerisi
- OTURUM KAPANIŞI: dört-tur özeti (V456+V457+V458+V459) + genel durum +
  kampanya projeksiyonu + push;
- izleme-3 (temiz hız ölçümü sabitleme sonrası);
- açık kanallar (#1, #11) sonraki oturuma not.
