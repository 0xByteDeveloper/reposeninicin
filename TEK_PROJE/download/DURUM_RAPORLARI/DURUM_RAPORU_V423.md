# DURUM RAPORU V423

**Tarih:** 2026-12-07 · **Kapsam:** MOB 8M-16M emülasyonu (0-16M uçtan uca) ·
bölge-66 üçlü tam isabet · serbest-koşu 16M→32M eşdeğerlik · 32M iz-ufku
(bölge 66-83 + sonlanma) · DEV bölge-84 + iz-ötesi bölge 85-100 kestirimi ·
SING 683-liste semantiği · Y340 teşhis düzeltmesi + oku() hata-dedektörü
dersi

**Girdi durumu:** V422 arşivi doğrulandı (ana 0446156 · ham 34842bc ·
kapanış 55ea50e; bağımsız 23/23). Kampanya kontrol noktasından kayıpsız
(98 birim · hit 0). Disk krizi: kök dosya sistemi %98 dolu (219 MB) — V422
push/doğrulama sahneleleri silindi (+4,1 GB) + arşivlenmiş yedek izler
(v421t7 678 MB, v422t9 1,36 GB — GitHub'da SHA-doğrulamalı) kaldırıldı.

---

## 1. MOB 8M-16M EMÜLASYONU — BİREBİR %100 (Y343)

v422t9 16M izi ile #8.000.000 sonrası 8M talimat emüle edildi
(yazma-tekrarı tohumu: v421t7 TAM günlüğü 60.000 olay — tamamı
≤#7.991.281; okuma-ilk tohumu: v422t9 TAM okuma günlüğü 126.532 olay;
determinizm köprüsü: 16M izinin ilk 8M satırı 8M iziyle birebir):

| Segment (8×1M) | Birebir |
|---|---|
| 8M-9M … 14M-15M (7 segment) | her biri 1.000.000/1.000.000 |
| 15M-16M | 999.999/999.999 |
| **TOPLAM** | **7.999.999/7.999.999 (%100)** |

Sapma 0 · API 0 · rdtsc 0 · kod-fark 0 · tohum-boşluğu 7 (hepsi b63
PE-başlık sınıfı baytları — motor img_read VA<0x1000'de 0 döndürüyor,
oracle iyileştirdi; Y349-akraba gözetim notu).

**MOB 0-16M EMÜLASYONU UÇTAN UCA KAPALI:** 0-1M (V420-4a) + 1M-4M
(V421-3a) + 4M-8M (V422-1b) + 8M-16M (V423-1a). Bilinen izin tamamı
emüle-kanıtlı.

**Bölge 29-65 commit doğrulaması:** 37/37 crc değer-düzeyi + ffbc dizisi
eşleşti + v422_3b tablosuyla çapraz kontrol ✓ (beklenen commitler bu
kez İZDEN toplandı — previous-line deseni; olay-günlüğü halkası 8.36M'de
dönmüştü).

## 2. BÖLGE-66 ÜÇLÜ TESTİ — TAM İSABET (Y344)

16M izi bölge-66 yürüyüşünün 26.048/30.610. baytında bitmişti. Üç
bağımsız kaynak:

| Kaynak | crc | insn |
|---|---|---|
| Öngörü (V422, izden önek-CRC uzantısı) | 0x9d6e2a6d | ~#16.073.007 |
| Serbest-koşu (V423-1a faz-2, İZSİZ) | 0x9d6e2a6d | #16.073.007 |
| Zemin (V423-3a, 32M izi) | 0x9d6e2a6d | #16.073.007 |

**ÜÇLÜ TAM İSABET — değer VE talimat numarası sıfır farkla.** Bonus:
serbest-koşu bölge 67-70 commit'leri de yakaladı — 5/5 ham-imaj crc_aile
ile eşleşti (V423-1b): iz-ufkunun ötesinde motor-semantiği bağımsız
kanıtlı.

## 3. SERBEST-KOŞU EŞDEĞERLİĞİ 16M→32M (Y345)

**Deney (v423_1c):** faz-1 iz-sürülü (8M-16M, 7.999.999/7.999.999
birebir — emülasyonun kendisi de deterministik) + faz-2 İZSİZ serbest
koşu 16M→32M (16.000.001 talimat).

**Sonuç:** serbest-koşu 18 commit (bölge 66-83) üretti — 32M izinin zemin
gerçekliğiyle **insn VE crc birebir** (ffbc 18/18 dahil); dev yürüyüş
imleci (#32M'de işlenen 164.889 bayt) izle aynı.

**Anlam:** motor 16M talimat izsiz koşuda talimat-sayısı-düzeyinde doğru —
iz-ufku ötesi kestirim güvenilir. Bölge-84 ara-ECX (0x86faf975 @164.889
bayt) statik önek-CRC ile birebir — yürüyüş HAM imaj okur (b1-83
tutarlı).

## 4. 32M İZ-UFKU — DETERMİNİZM + BÖLGE 66-83 + SONLANMA (Y347)

**v423u1:** 31.999.999 satır · 2,87 GB · çökme yok · YAZRING/OKRING
800.000 konfigüre.

**Determinizm kanıtı:** ilk 15.999.999 satır (1.428.888.807 bayt) 16M
iziyle `cmp` ile BAYT-BAYT birebir.

**Bölge 66-83 (18 yeni):** 18/18 değer-kanıtlı (statik crc_aile =
runtime commit). Zamanlama yasası 18/18 **fark 0** (39.499+16×boyut).
Yürüyüş-başı tespiti maks-EDX yöntemiyle (bölge-30 dersi uygulandı).

**Sonlanma:** 4M→16 · 8M→28 · 16M→65 · 32M→83 bölge — hız YAVAŞLIYOR
(12/4M → 37/8M → 18/16M): bölge boyutları büyüyor, akış dev yürüyüşlere
yakınsıyor.

## 5. DEV BÖLGE-84 + İZ-ÖTESİ BÖLGELER 85-100 (Y346)

**Bölge-84:** taban 0x1078a33b · boyut **3.910.883** (önceki rekorun 8
katı) · commit **#91.935.893** · crc **0x389ecd08** — ÜÇLÜ kanıt: statik
crc_aile = serbest-koşu commit = iz önek-CRC (164.889 bayt birebir).

**Serbest-koşu 16M→95M (v423_1d, izsiz, 79M talimat):** 35 commit
(b66-b100) · **35/35 statik crc_aile kanıtı** (V423-1e). İz-sonu kontrol
noktası @#31.999.984: eip/eax/ecx/edx DÖRDÜ de izle tam eşleşti.

| Küme | Kanıt | Sayı |
|---|---|---|
| b66-83 | iz + serbest-koşu + statik (üçlü) | 18 |
| b84 (dev) | statik + serbest-koşu + iz-önek | 1 |
| b85-100 | statik + serbest-koşu (iz-ötesi, #91.97M-#94.81M) | 16 |

**Bölge envanteri: 100/100 değer-kanıtlı.** b87'nin tabanı 0x10721d86 =
yürüyüş döngüsünün KENDİ kodu (10.460 bayt) — motor kendi kodunu da
CRC'liyor (öz-bütünlük). Bekleyen: b101 (taban 0x106b3d53 · 13.225 bayt ·
commit ~#95,06M — V424 iz testi).

**ECX-zincir inversion (yeni araç):** döngü-A ECX zinciri ters
çevrilebilir (MASTER bijeksiyon) — izden 164.889 yürüyüş baytı geri
çıkarıldı, statikle **0 fark**. Runtime veri gezilen bölge çıkarsa hazır
kanal.

## 6. SING 683-LİSTE = VM DISPATCH (Y348)

V422-4b'nin 0x2f6de8 işaretçi akışının semantiği statik çapraz
doğrulamayla kapatıldı:

- **662/662 işaretçi .UzA2'de** (paketicinin 7,2 MB mutasyon bölümü) ve
  **662/662 geçerli x86 kod-girişi** (ilk 6 talimat disasm; mov 526 ·
  movzx 93 · lea 27 · sub 13 · **rdtsc 2** — anti-hata-ayıklama!)
- **Statik tablo YOK:** imajda ≥8 ardışık üye bloğu 0 adet — liste statik
  değil
- Gezinme monotone-oran 0.487 (ardışık tarama değil — dispatch sıralı);
  tüm 10.135 yazma-konak EIP de .UzA2 içinde

**"Korunan fonksiyon tablosu" hipotezi ÇÜRÜTÜLDÜ:** 0x2f6de8 = VM
dispatch yuvası (geçerli sanal blok işaretçisi); 662 işaretçi =
mutasyona-uğramış kod blokları.

## 7. Y340 TEŞHİS DÜZELTMESİ — DUMP-CAP (Y349)

32M koşusu YAZRING=800.000 ile yapıldı; olay_yazma **YİNE tam 60.000
olay** (ilk #12.787.196). Kök neden: `v373_diff.py:1105` döküm kodu
`list(stack_wr)[-60000:]` **dilimliyordu** — deque 800K dolabiliyordu,
DÖKÜM 60K kısılıyordu. Y340'ın "halka 60.000 kapasiteli" teşhisi
yanlıştı (okuma dökümü zaten tam: 156.628 olay). v373_diff.py yamalandı
(tam deque dökümü) — V424+ koşuları TAM yazma günlüğü üretecek. Bu koşuda
telafi: v421t7 (≤8M) + v422t9 (#8.36M-16M) + v423u1 (#12.79M-29.36M)
birleşimi + determinizm + izden commit çıkarımı — hiçbir analiz
etkilenmedi.

## 8. KANIT-ÇELİŞKİSİ HATA DEDEKTÖRÜ (Y350)

İlk analiz zinciri (sapma taraması + payload karşılaştırma + önek testi)
"runtime bayt değişikliği: kod .retard1'e açılmış yük yazdı" buldu. ANCAK
serbest-koşu commit 0x389ecd08 = statik crc_aile — **iki bağımsız kanıt
çelişti**. Kök: `oku()` kopyala-yapıştır hatası (döngü değişkeni `sva`
iken `d = img - va` — bölüm kurulum döngüsünden sızan eski `va` = son
bölüm VA'sı → yanlış ofset → yanlış baytlar) + bir indeks kayması. Üç
bağımsız test (ilk bayt 0x33 · önek 0x86faf975 · tam CRC 0x389ecd08)
düzeltmeden sonra HEPSİ eşleşti; **"runtime değişikliği" bulgusu geri
çekildi**. Ders: iki bağımsız kanıt çelişirse analiz hatalıdır (veri
değil); bölüm-eşlemeli oku() tek test-edilmiş yardımcı olmalı.

## 9. KAMPANYA + AĞ (Y351)

- Kampanya: 98/2606 birim · hit 0 (beklenti ~3) · kontrol-noktası
  disiplini kayıpsız · canavar birimler sürüyor
- Ağ: 429 — 8. tur 9 deneme (V422) + 9. tur zincirli başladı (V423-5a)

## 10. TAMAMLANMA

- MOB **84,5 → 86,0** (VM-emülasyon 99→100: 0-16M uçtan uca + serbest
  koşu 16M→95M izsiz kanıt; atıf 99→99: bölge tablosu 65→100; statik
  üretim 90→93: ECX-inversion kanalı + tablo MASTER^K kanıtı + öz-
  checksum bölgesi sınıflandırması)
- SING **75,2 → 76,0** (atıf 98→99: 683-liste semantiği kapandı)
- GENEL **80,8 → 82,0**

## 11. V424 ÖNERİSİ

1. **96M iz-ufku adayı** — b84-b100 commit'lerinin (#91.9M-#94.8M) iz
   zemin testi + b101+ keşfi; YAZRING dersi çözüldü (dump-cap yaması) —
   TAM yazma günlüğü; disk: 8,6 GB iz (arşiv sonrası yer açılmalı)
2. **MOB 16M-32M emülasyonu** (iz-sürülü) — serbest-koşu eşdeğerliğinin
   talimat-düzeyi doğrulaması (commit düzeyi 18/18 zaten kanıtlı);
   tohum: yazma günlüğü birleşimi (#8M-#8.36M boşluğu izden doldurulur)
3. **Kampanya sürdürme** — ilk hit beklentisi ~3 (değişmedi)
4. **SING 662 blok-ailesinin işlevsel analizi** — rdtsc'li 2 blok
   (anti-debug) öncelikli; dispatch EIP envanteri (0x1053b70b vb.)
5. **Orijinal dosya** — ağ 429 sürüyor (9. tur aktif)
