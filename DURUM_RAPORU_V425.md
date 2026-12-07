# DURUM RAPORU — V425

## Turun Kanıtlanmış Başlıkları

### b111 TESTİ: CRC TAM İSABET, YASA 113/113 (V425-1)
- v425u1 koşusu: bütçe 97,6M (≥97.438.939 şartı sağlandı), TAM İZ #40.5M'den
  — **57.100.000 satır, baştan sona 1:1, Δ≠1 sayısı 0** (Y358 taraması).
- **b111 commit @#97.334.622 crc 0x87dc6c02** — CRC öngörüsü SIFIR FARK
  (öz-checksum yasası 111/111). Konum öngörüsünden −4.317: hız-oranı bandının
  saptığı nokta (16,097 tahmin ↔ 16,000 gerçek; 44.553 × 0,097 = 4.322 ✓).
- **b112 @#97.374.313 crc 0x8cc43768** (taban 0x10bba1a4, 12 bayt) — statik
  eşleşti → **112/112**. **b113 @#97.414.260 crc 0x6db0cf02** (taban
  **0x10000000 = PE başlığı**, 28 bayt) — statik eşleşti → **113/113**.
  Paket KENDİ PE başlığını da checksumlıyor.
- **b114 öngörüsü**: yürüyüş-başı @#97.453.754, taban 0x106c8c73, 42.469
  bayt, statik crc **0x19547699** (kesin), commit bandı
  **#98.133.258-#98.151.094** (Y359: crc kesin, konum bantlı).
- Çapalar: 27/27 commit hizası b84-b110 (konum+crc sıfır fark) · yazma
  210.031/210.031 · okuma 201.772/201.772 · rdtsc 30/30 · keylog birebir.
- Sonlanma serisi: 4M→16 · 8M→28 · 16M→65 · 32M→83 · 97M→110 · **97.6M→113**.

### İZ-BÜTÜNLÜĞÜ SIRRI ÇÖZÜLDÜ — Y352'nin HG YORUMU GERİ ÇEKİLDİ (Y357)
- v424u1'in "35.552.153 HG 64-bit talimat" boşluğu **dosya-düzeyi veri
  kaybıymış**: p8 taraması TEK sıçrama buldu — #55.691.331 (EIP 10721d73)
  → #91.243.485 (EIP 105813d1), Δ=+35.552.154 TEK ADIMDA.
- Kök neden: koşu sırasında eşzamanlı /tmp 32M-iz geri-yüklemesi (2,7 GB)
  diski doldurdu → #55.69M-#91.24M (3,09 GB) iz yazımı sessizce kayboldu →
  /tmp boşalınca sürdü. İniş satırındaki TEK 2-alanlı fallback
  (#91.243.485) kriz-çıkış kenarı.
- Kanıt zinciri: geçiş=0 + [HG] günlük yok; Unicorn 2.1.4'te jmp far 0x33
  UC_ERR_EXCEPTION (v425_0a saha testi); REP/x87/SSE/LOCK/jmp-kendine hepsi
  kanca-1:1 (v425_0b); v425u1 57,1M satır 1:1; **p6+p7 ↔ v425u1
  13.354.361 satır bayt-bayt birebir** (#40.5M-#53.85M).
- Sonuç: **yürüyüş saf 32-bit, TAM 16 talimat/bayt, tamamen izlenebilir.**
  h.insn koordinatları hiç yanılmadı — V424'ün tüm analizleri geçerli.
  "HG tarafının izi" hedefi gereksizleşti: dev bölge ARTIK tam izli.

### TANI KOŞUSU v425d1 (V425-0)
- Bütçe 40M, iz #31.9M'den: 8.100.000 satır TAM 1:1 — boşluk #40M'den
  SONRA açılıyor (4 günlük çapası birebir: yazma 163.159 / okuma 156.628 /
  rdtsc 30 / keylog 131.519).
- Yürüyüş döngüsü mikro-yapısı: **16 benzersiz EIP × 506.250** — döngü
  TAM 16 talimat/bayt, kusursuz uniform.

### SING DISPATCH DERİNLİĞİ (V425-3, Y360)
- 0x2f6de8: 10.135 dispatch yazması / 589 yazıcı (pencere #139,66M-#140,34M).
- Baş site doğrulandı: **0x1053b70b — 945 yazma, TAM 70 benzersiz hedef**
  (üst 12 sitenin tamamı .UzA2, hedefler %100 imaj-içi).
- Dispatch bağlı-liste DEĞİL: sonraki-yazıcı yalnız %0,7'de hedef blok
  içinde — yorumlayıcı paylaşımlı dispatch noktaları (12 üst site olayların
  %37'si).
- Hedef dağılımı DÜZ (en sıcak 66/7.317 = %0,9 — 662 girişe yakın uniform,
  dengeli opcode planlaması). 250 tek-hedef yazıcı = saf röle (merkezler
  küçük değerler 0x86/0x2/0x46). rdtsc hedefleri (0x10bb6316, 0x10bb9fc8)
  birer kez. 2-gram 31-tekrarlı çiftler = VM-düzeyi döngü gövdeleri.

### Canlı Süreçler
- Kampanya shard-0: 105 birim, hit 0 (beklenti ~3/2606 — değişmedi).
- İndirme 11. tur: 6 deneme — HTTP 429 sürüyor.

### YÜRÜYÜŞ SEMANTİĞİ ÇÖZÜLDÜ (V425-5 meyvesi, Y361)
- Dev-bölge yürüyüş döngüsü TAMAMEN çözüldü: **XOR-kamufle tablolu
  standart CRC32.** crc = (crc>>8) ^ T[(bayt^crc)&0xff] ^ 0x23824eda;
  T @ 0x1075d7e0.
- **KANIT: T[i] == MASTER_CRC32[i] ^ 0x23824eda — 256/256 giriş birebir.**
  Döngü K yı geri xorrowlayarak kamufleyi iptal eder → yürüyüş TAM
  standart CRC32. Öz-checksum yasasının (113/113) MİKRO-TEMELİ.
- Kamufle desenleri: tablo-XOR + 3 ölü yem talimat (clc/stc/test-junk).
  Ders: kamufleli tablo görülünce 'T[i]^T[0]==std[i]^std[0]' tek satır testi.

## Tamamlanma
MOB 87,4→**89,0** · SING 76,5→**77,0** · GENEL 83,0→**%84,2** (MOB %60 +
SING %40) · **çatlak yok**

## Dersler (Y357-Y360)
- Y357: iz-dosyası sıçrası = disk kaybı; HG yorumu geri çekildi.
- Y358: Δ≠1 taraması zorunlu + disk marjı ≥ iz×1,2 + /tmp yarış uyarısı.
- Y359: yürüyüş-hızı yasası — CRC kesin, konum bantlı [16,0-16,42].
- Y360: SING dispatch yazıcı-hedef grafiği.
- Y361: yürüyüş semantiği — XOR-kamufle CRC32 (T[i]=MASTER[i]^0x23824eda, 256/256).

## V426 Önerileri
1. **b114 testi** — bütçe ≥98,2M; crc 0x19547699 kesin, konum bantlı.
2. **Dev bölge b84 iç yapısı** — tam izli analiz (v425u1 izi): yürüyüş
   semantiği, tablo (0x1075d7e0) okuma deseni, commit üretim mekanizması.
3. Kampanya sürdürme — ilk hit beklentisi ~3.
4. SING 2-gram döngü gövdeleri → VM-program haritası.
5. Orijinal dosya — 12. tur (429 sürerse).

Aynı disiplinle devam: her iddia kanıtla, her tur arşivle, her ders —
geri çekmeler dahil — kataloğa işlenir.
