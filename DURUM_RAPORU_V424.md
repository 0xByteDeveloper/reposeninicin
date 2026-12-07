# DURUM RAPORU V424

**Tarih:** 2026-12-07 · **Kapsam:** 96M iz-ufku (bütçe 97,1M · iz #1'den)
· b84-b100 zemin testi + b101-b110 keşfi · öncül faz b1-b28 statik
haritası · MOB 16M-32M iz-sürülı emülasyon · SING rdtsc işlevsel
sınıflandırma · döküm-kapak yaması saha doğrulaması (Y349 kapanışı)

**Girdi durumu:** V423 arşivi doğrulandı (ana 12e10a1 · ham e5d9112 ·
kapanış 8f38423; bağımsız 44/44). Disk krizi planlandı ve çözüldü: 32M
izi (2,7 GB) kullanım sonrası silindi (fd canlı kalır — v424_2b kesintisiz
okudu); 97,1M koşusu 5,2 GB izle tamamlandı; parçalar GitHub'dan
bayt-bayt geri yüklendi (4×56 MB, SHA-eş).

---

## 1. 96M İZ-UFKU — UÇTAN UCA KAPALI (Y352/Y356)

v424u1 koşusu: bütçe 97.100.000 talimat, TAM İZ #1'den, yazma/okuma
pencere 0-97,1M, YAZRING/OKRING 2M (dönmedi — 210.031 < 800K).

| Kanıt katmanı | Sonuç |
|---|---|
| A) İlk 32M satır cmp (v423u1 iziyle, akış-_cmp) | **rc=0 BİREBİR** |
| B) Tek geçiş tarama | 61.547.846 satır · 110 commit · 110 ffbc · 112 yürüyüş-başı |
| C) Yazma günlüğü çapası | 163.159/163.159 BİREBİR (yeni +46.872 → 210.031) |
| C) Okuma günlüğü çapası | 156.628/156.628 BİREBİR (yeni +45.144 → 201.772) |
| E) rdtsc | 30/30 BİREBİR |

**DÖKÜM-KAPAK YAMASI SAHADA DOĞRULANDI (Y349 kapanışı):** yazma günlüğü
İLK kayıttan TAM — ilk kayıt #1 (EP yazması 0xd6b883b1 → 0x2f7fec),
son kayıt #96.621.767. v373 yamasından önce bu döküm 60.000 olaya
kısaltılırdı; şimdi 210.031 kaydın tamamı duruyor.

**KOORDİNAT DERSİ (Y352):** iz 61.547.846 satır ama bütçe 97.099.999 —
fark **35.552.153 HG (Heaven's Gate 64-bit) talimatı** ve tamamı b84
aralığında (#29,32M-#91,94M). İz yalnız 32-bit tarafı yazar; konum
karşılaştırmaları daima izin 1. alanından (h.insn) alınır. Yan not:
b84 = 62,6M talimatlık aralık — koşunun %64'ü tek bölgede.

**Tolerans kaydı:** tam 1 satır NF≠10 @#91.243.485 (yazmaç-okuma
istisnası → 2 alanlı minimal satır). Ayrıştırıcılar NF≠10 atlar.

## 2. ZEMİN TESTİ b29-b100 — TÜMÜ EŞLEŞTİ (72/72)

Hizalama otomatik: k0=28 (öncül faz 28 commit). b29-b100 commit
**konumu (h.insn) + crc — sıfır fark**. b84-b100 (V423'te yalnız
serbest-koşu statik kanıtlıydı) artık **İZ ZEMİNLİ**.

| Bölge | iz (h.insn) | crc |
|---|---|---|
| b84 (dev) | #91.935.893 | 0x389ecd08 |
| b100 (tablo sonu) | iz=tablo | iz=tablo |
| **72/72** | **TÜMÜ EŞLEŞTİ** | |

## 3. b101+ KEŞFİ — ÖNGÖRÜ TAM İSABET + 10 YENİ BÖLGE

- **b101 @#95.061.984** — Y346 öngörüsü "~#95.06M" **TAM İSABET**
  (konum farkı ~0). crc 0x4eb64392 = statik CRC32(0x106b3d53, 13.225).
- b102-b110: 9 bölge daha — **10/10 statik öz-checksum ✓** (b104: 1
  bayt! crc 0xbf20f499 — b2/b12 ile aynı tek-bayt ailesi; b107: taban
  0x10550000 = .UzA2 tabanı, 28.548 bayt; b110: 13 bayt @#96.582.275).
- **Sonlanma serisi:** 4M→16 · 8M→28 · 16M→65 · 32M→83 · **97M→110**.

## 4. BİRLEŞİK ÖZ-CHECKSUM YASASI — b1-b110: 110/110 (Y354)

Öncül faz b1-b28 (V424-1c): **28/28 statik ✓** — #840.756'dan (b1)
#7.951.789'a (b28). "M1-öncesi ayrı faz" ayrımı commit semantiğinde
ÇÖKTÜ: İLK commit'ten itibaren tek yürüyüş→CRC32(statik)→commit hattı.
Bayt dağılımı (iz yürüyüş listesinden tek-tip kural): b1-b28 395.538 ·
b29-b100 5.250.948 · b101-b110 86.025 → **b1-b110 toplam 5.732.511**
(b84 tek başına 3.910.883; b72 491.555; b71 96.339).

## 5. YÜRÜYÜŞ HIZI YASASI + b111 ÖNGÖRÜSÜ (Y355)

~16,1 talimat/bayt (b107-b110: 16,0/16,0/16,003/16,385). b110 commit
@#96.582.275 sonrası bir yürüyüş-başı daha var: **@#96.621.769, taban
0x10ba5fbf, 44.553 bayt (b111)** — bütçe 97,1M bunu kesmeden bitti.

**ÖNGÖRÜ:** b111 commit **@#97.338.939** (±), crc **0x87dc6c02** —
bütçe 238.939 talimat kısa kaldı: kesilmenin nedeni nicelleşti.
**V425 testi:** bütçe ≥97.438.939 koşuda b111 konumu+crc öngörüyle
karşılaştırılır (sıfır fark beklenir).

## 6. MOB 16M-32M İZ-SÜRÜLÜ EMÜLASYON — 16M/16M (V424-2)

32M izi GitHub ham arşivinden geri yüklendi (4 parça bayt-bayt);
v424_2b #16.000.001'den #31.999.999'a iz-sürülı emülasyon:

- **15.999.999/15.999.999 birebir · sapma 0** (2013 sn — #16.000.001-#31.999.999) — serbest-koşu
  eşdeğerliği (Y345) artık TALİMAT-düzeyinde doğrulandı.
- Commit 18/18 eşleşti (b66-b83) · ffbc ✓ · v423_1e çapraz ✓.
- **FAZ-1 SON = 32M izinin son satırıyla birebir:** insn 31.999.999 ·
  eip 0x106141d9 · ecx 0xdae64229 — iz↔emülasyon zinciri kapandı.

## 7. SING rdtsc İŞLEVSEL SINIFLANDIRMASI (V424-4)

Dört anti-debug bloğu (Y348 öncelik listesi):

| Site | Sınıf |
|---|---|
| 0x1062c719 (35 koşu) | **ÖLÜ YEM** — rdtsc çöp/karıştırıcı, değer kullanılmıyor |
| 0x105e8716 | **İŞLEVSEL** — TSC belleğe yazılır (anahtar/veri akışına girer) |
| 0x10bb6316 | YAZMAÇTA TAŞINIR (TSC-lo/hi sonraki bloğa) |
| 0x10bb9fc8 | **İŞLEVSEL** — TSC belleğe yazılır |

Üretim penceresi iz-kanıtı @#141.214.332: **TSC-hi=0 → VM yığına 0
yazıldı** — Unicorn TSC'si deterministik (talimat-sayaç türevli).
Delta deseni: [1494, 1197, 848, 1846]×7 (son: 167.422 — üretim
penceresine geçiş). Dispatch envanteri: 589 yazıcı / 10.135 yazma
(baş: 0x1053b70b — 945; hepsi .UzA2).

## 8. DERSLER (Y352-Y356)

Y352 HG koordinat ayrımı · Y353 öncül faz hizalama · Y354 birleşik
öz-checksum yasası · Y355 yürüyüş hızı yasası · Y356 döküm-kapak saha
doğrulaması + NF≠10 toleransı. (Y349'un v373 yaması sahada kapandı.)

## 9. TAMAMLANMA

| Eksen | V423 | V424 |
|---|---|---|
| MOB | 86,0 | **87,4** |
| SING | 76,0 | **76,5** |
| **GENEL** (MOB %60 + SING %40) | 82,0 | **83,0** |

Kampanya: 51 birim tamam · hit 0 (beklenti ~3) — shard-0 tarama
sürüyor. İndirme: 7 deneme, HTTP 429 sürüyor.

**Çatlak yok** — koruma hedefi henüz belirsiz; iz-ufku 97M'e taçlandı,
b111 öngörüsü hazır.

## 10. V425 ÖNERİSİ

1. **b111 öngörü testi** — bütçe ≥97.438.939 koşu; @#97.338.939 /
   crc 0x87dc6c02 sıfır-fark (Y355 yöntemi; b29/b66/b101 geleneği).
2. **Kampanya sürdürme** — ilk hit beklentisi ~3 (değişmedi).
3. **SING 662-aile işlev derinliği** — dispatch envanterindeki baş
   sitelerin (0x1053b70b vb.) hedef çeşitliliği (70 tür) analizi.
4. **Orijinal dosya** — ağ 429 sürüyor (10. tur).
5. **HG tarafının izi** — b84 aralığındaki 35,5M 64-bit talimatın
   kendi izi (kopru/gz kancaları) — dev bölgenin iç yapısı.
