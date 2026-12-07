# DURUM RAPORU — V429 (2026-12-07)

## Turun Kanıtlanmış Başlıkları

### b119 ÜÇ EKSEN KESİN (V429-1 / Y376)
v429u1 (bütçe 101,15M, iz #100,5M'den — 650.000 satır Δ≠1=0):
- commit @#101.042.230 — denklem farkı **+0 TAM**
- crc 0x1de9e7e4 — **sıfır fark** → **YASA 119/119 · DENKLEM 39/39**
- **ZİNCİR +0 TAM** (100.506.091 + 39.494 = 100.545.585) — üç eksen
  birden kesin (ilk kez üçlü) · zincir 4/4 boşluk
- ÜÇÜNCÜ ikili-katman çapa: 4 olay-günlüğü çapası + ham-iz örtüşmesi
  **100.000/100.000 satır birebir** ([100,5M-100,6M] bandı)
- gövde **16.0000 talimat/bayt** (496.640/31.040)

### b120 KEŞFİ (üçlü öngörü — V430 testi)
@#101.081.724 · taban **0x10595fb2** · **42.737 bayt** · statik crc
**0x13668c46** · commit @#101.765.521 — denklem +0 · **zincir öngörüsü
de +0** (101.042.230 + 39.494 = 101.081.724 — BEŞİNCİ boşluk). GAP-3
malzeme sitelerinde üç bileşen ECX'te birebir doğrulandı.

### ÜRETİCİ F GİRDİ KANALI + AMPİRİK TERSİNE ÇEVİRME (V429-2 / Y377)
- **İki giriş-yazmacı, tek etkin girdi**: ECX = commit crc[n]
  (ETKİN) · EAX = taban[n]+boyut[n] (görünür ama ETKİSİZ — f4: +0x20
  kaydırma b118'i değiştirmedi) · taban+boyut özdeşliği 4/4 TAM
- **REGPIN ampirik kanalı** (motor eklentisi, soy-korunmuş prob 4/4):
  kontrol koşusu doğal girdilerle b118 tanımlayıcısını **BİREBİR**
  üretti — F(0x10624ffb, 0xc47251fc) = (0x107763e3, 0x353a, 0x66daaff7)
- **Statik/dinamik ayrışım**: boyut+crc girdi-bağımsız (yanlış crc'de
  bile malzemeleşiyor — Y361 öz-imza) · **taban tek dinamik bileşen**;
  yanlış crc → taban hiç malzemeleşmiyor (geçerlilik kapısı) ·
  f2↔f3: 1733/1733 adres özdeş, 38 değer farkı
- Bellek izomorfizmi: 1.736/1.736 yazma · 1.671/1.671 okuma ·
  malzeme dizinleri 1492/1566/1726 (yuva 0x2f7b58)

### SING DIŞ-GÖVDE KAPALI FORMU + MODEL (V429-3 / Y378)
- **Çapraz değişmez 680/680 %100**: EBX_yeni = EBX_eski ^ (ΔEDI) —
  dispatch eden ECX aynı zamanda anahtarı yuvarlıyor (iz-geniş, 9 site)
- **İki dword varyantı (site-mükemmel-eşlemeli)**:
  A1 (7 site, 552): `ECX_final = 0x4fea55aa − fetched`
  X2 (2 site, 128): `ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2`
- **Bayt borusu**: `AL = ((raw ^ BL) ^ 0x48) − 1 · BL ^= AL`
- **Dışsallaştırılmış model** (v429_3h_sing_disgovde_modeli.py):
  çalışır Python sınıfı, öz-doğrulama 4/4 ✓ — Y374 betimsel modeli
  koda dönüştü

### MOB 3-BAYT KAMPANYASI KAPANDI (V429-4 / Y379)
shard-0 165/165 + shard-1 165/165 · **hit 0** — 100 baytlık uzayda
3-bayt yama crack'e ulaşmıyor (negatif sonuç, kataloglandı). SING
kampanyası 206→211/1303 sürüyor · hit 0 · beklenti ~3.

### Kurtarma #3 + v414k1 Yeniden Üretim (Y380)
Geri-dönüşüm pip modülleri + paketli DLL + izleri sildi → zincir
kurtarma (modüller + blob-sha DLL + pip) · **motor probu 4/4** ·
v414k1 izi deterministik yeniden üretildi (MessageBoxW @#128.141.565
birebir) — kampanya motoru yeniden üretimden besleniyor.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 93,0→**94,0** · SING 80,5→**82,0** · GENEL 88,0→**%89.2** ·
çatlak yok. (Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## REGPIN Örnek Tablosu
| koşu | EAX | ECX | boyut | crc | taban | #yazma |
|---|---|---|---|---|---|---|
| v429f1 | 0x10624ffb | 0xc47251fc | 0x353a | 0x66daaff7 | 0x107763e3 | 1735 |
| v429f2 | 0x10624ffb | 0x0 | 0x353a | 0x66daaff7 | malzemeleşmedi | 1733 |
| v429f3 | 0x10624ffb | 0xc47251fd | 0x353a | 0x66daaff7 | malzemeleşmedi | 1733 |
| v429f4 | 0x1062501b | 0xc47251fc | 0x353a | 0x66daaff7 | 0x107763e3 | 1735 |
| v429f5 | 0x10624ffb | 0x447251fc | 0x353a | 0x66daaff7 | malzemeleşmedi | 1733 |
| v429f6 | 0x10624ffb | 0x12345678 | 0x353a | 0x66daaff7 | malzemeleşmedi | 1733 |
(Kontrol v429f1 = doğal girdiler → b118 birebir. f2/f3: yanlış crc →
boyut/crc statik malzemeleşir, taban malzemeleşmez.)
