# DURUM RAPORU — V426

## Turun Kanıtlanmış Başlıkları

### TAM KONUM DENKLEMİ BULUNDU — YASA 116/116 (V426-1)
- **b114 testi (v426u1, bütçe 98,5M, iz #97,4M'den)**: commit @#98.133.263
  crc **0x19547699** — CRC öngörüsü SIFIR FARK (yasa 114/114), konum bant
  içi (+5). İz 1.100.000 satır, Δ≠1 = 0, 4 günlük çapası v425u1'e birebir.
- **DENKLEM (Y362): commit = yürüyüş-başı + 16×boyut + 5** — b84-b115
  arası **35/35 TAM SIFIR FARK**. Y355/Y359'un hız-oranı bandı artık
  gereksiz: konum öngörüsü kesin denkleme indirgendi (+5 = döngü-çıkış +
  sonlandırma/NOT + commit dizisi).
- **b115 aynı koşuda doğrulandı**: @#98.177.210 crc 0x0f7d04dd — statik
  öngörüyle SIFIR FARK → **YASA 115/115**; konum denklemle TAM.
- **b116 ÖRNEK-DIŞI SINAMA (v426u2, bütçe 99,6M, iz #98,2M'den)**: commit
  @#99.500.997 — **denklem farkı +0 (TAM)** · crc 0x2b4aa0bb — **SIFIR
  FARK → YASA 116/116 · denklem 36/36**. İz 1.400.000 satır Δ≠1=0, 4
  çapa birebir. Yasa artık iki eksende de kesin: crc statik (Y354),
  konum denklem (Y362).
- **b117 keşfi + V428 öngörüsü**: yürüyüş-başı @#99.540.491, taban
  0x1061a31c, 44.255 bayt, statik crc **0xc47251fc**, commit
  **@#100.248.576** (denklem) — bütçe ≥100,35M.

### Y361 SEMANTİĞİ İZ-PROVA: 3.494.659 ADIM, 0 UYUŞMAZLIK (V426-2, Y363)
- v425u1 izindeki **HER DONGU_A (0x10721d6d) satırında** ECX zinciri adım
  adım doğrulandı: ECX' = (ECX>>8) ^ MASTER[(bayt^ECX)&0xff].
- **3.494.659 adım EŞLEŞTİ · 0 uyumsuz** — dev bölge b84'ün ikinci yarısı
  (3,21M bayt) + b85-b113'ün TAM yürüyüşleri dahil. T tablosu imajdan
  yeniden 256/256 == MASTER^0x23824eda.
- Öz-checksum yasasının mikro-temeli artık ÜÇ katmanlı kanıtlı:
  statik tablo (Y361) + iz-yürütme (Y363) + commit değeri (Y354/Y362).

### BÖLGE MEKANİZMASI TAMAMEN ÇÖZÜLDÜ (Y364/Y365)
- **Bölge-başı ECX=0 yasası**: izdeki 30 bölge-başının TÜMÜ sıfır-init
  (30/30) — bölgeler ARASI CRC zinciri YOK; 'cur→nxt ECX devri' MOB
  için kapandı.
- **Commit üretimi**: 0x106141e9 final CRC'yi (son-NOT sonrası) yığın
  **0x2f7b58**'e yazar; 53 talimat sonra 0x105f1b75 aynı değeri
  **0x2f7a74**'e aynalar; ffbc (0x105df782) her commit'ten +111'de.
- **Bölge-yükleyici**: sonraki (taban,boyut) tanımlayıcısı VM yığınında
  (0x2f7b54/58); obfuscasyon zinciriyle çözülüyor (mov edx,[esp+eax] →
  xor-sabit/bts/cmc katmanı → [0x2f7b54]→EAX=taban, [ebp+4]→EDX=boyut).
  Geçiş segmenti: 39.494 talimat / 9.376 benzersiz EIP (push/ret dispatch).
- **Statik bölge tablosu YOK**: (taban,boyut) dword çiftleri imajda
  0/30 — bölge programı RUNTIME'da hesaplanıyor.

### SING VM-PROGRAM HARİTASI (V426-4, Y366)
- **İç çevrim: 21 handler × 12 tur — TAM 2 kalıp SIKI A/B dönüşümlü**
  ([0,1,0,1,…] mükemmel). Faz mekaniği: 6-handler alt-blok DAİRESEL
  KUYRUK — B fazı A'nınkiyle 2-pozisyon kaydırılmış; omurga 8 sabit.
- **Fetch**: tüm .UzA2 girişleri `movzx edx, byte ptr [ebp]`; omurgada
  2× `add ebp,1` → **tur başına 2 bytecode baytı** (12 tur = 24 bayt).
- **Dış gövde**: her uzunluk-sınıfında TEK kalıp (400: 5/5, 490: 4/4,
  525: 2/2, 576: 1) — hepsi aynı 5-handler prologla; uzunluk farkı =
  veri-bağımlı alt-döngü. Katmanlama temiz (dışta iç-blok 0/12).

### MOTOR-SOYU KURTARMA PROTOKOLÜ (V426-0, Y367)
- Sandbox geri-dönüşümü unicorn/capstone + 253 emülatör modülü + v414s3
  iz penceresini silmişti. Kurtarma: unicorn==2.1.4 + capstone kurulumu ·
  modüller arşivden sha-doğrulamalı (253/253) · **v414s3 birebir regen**
  (7/7 günlük; olay imzası özdeş: NtRaiseHardError @#141.307.785, crash
  @#142.988.310) · 3M determinizm sondası (4/4 birebir) — koşular öncesi
  zorunlu protokol oldu.
- Kampanya pozitif kontrolü: TEK hit doğrulandı (k=0x031244e6 ✓),
  c1/c2 çapraz 0/0 → shard-0 taraması güvenle sürüyor.

## Tamamlanma
- MOB 89,0 → **90,6** (b114-b116 üçlü doğrulama + denklem + iz-prova +
  mekanizma) · SING 77,0 → **78,0** (VM-program haritası + regen)
- GENEL 84,2 → **85,6** (MOB %60 + SING %40: 90,6×0,6 + 78,0×0,4 = 85,56)
- Çatlak yok — kanıt disiplini sürüyor.

## Canlı Durum (tur sonu itibarıyla)
- Kampanya shard-0: 1303 birim, ~126+ tamam, hit 0, beklenti ~3 (değişmedi).
- Orijinal dosya: 12. tur sürüyor — HTTP 429 devam ediyor.

## V427 Önerileri
1. **b117 testi** — bütçe ≥100,35M; commit @#100.248.576 (denklem KESİN)
   · crc 0xc47251fc (yasa KESİN) — her iki eksen denklem/yasa ile ilk test.
2. **Bölge programının kaynağı**: yükleyici mekanizmasının (Y365) okuduğu
   VM yığını tanımlayıcısını izde geriye doğru izle — bölge programını
   statik türetme denemesi.
3. Kampanya sürdürme (ilk hit beklentisi ~3).
4. SING dış-gövde semantiği: sabit prologun 5 handler'ının işlevleri.
5. Orijinal dosya — 13. tur.

Aynı disiplin: her iddia kanıtla, her tur arşivle, her ders kataloğa
(Y362-Y367 bu tur; geri çekme yok — tüm öngörüler tuttu).
