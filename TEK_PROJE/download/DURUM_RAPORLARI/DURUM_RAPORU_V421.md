# DURUM RAPORU V421

**Tarih:** 2026-12-06 · **Kapsam:** MOB 1M-4M emülasyon kapanışı · bölge
boyut tablosu 1-28 (değer-düzeyi) · M1 motor anatomisi · SING post-kapı
kapanışı · 8M iz-ufku + bölge-17 öngörü testi · kampanya sürüşü · ağ 7. tur

**Girdi durumu:** V420 arşivi doğrulandı (GitHub 9fe1548 ana + d058313 ham
4M iz; klon-geri + içerik noktası ✓). Sandbox geri-dönüşümü 132 script +
2 orijinal (paketli) DLL kaybettirmişti — GitHub arşivinden geri
yüklendi (md5 ile); 4M iz d058313'ten geri alındı (gzip bütünlüğü ✓ ·
3.999.999 satır ✓). Kampanya kontrol-noktalarından kayıpsız devam;
pozitif kontrol yeniden GEÇTİ (tek hit + c1/c2 çapraz 0/0).

---

## 1. MOB 1M-4M EMÜLASYONU — ÇÖZÜMSÜZ SAPMA 0 (Y330)

V420-4a 0-1M'i kapatmıştı (999.999/999.999). Bu tur kalan 3M kapatıldı:

| Segment | Birebir |
|---|---|
| 1M-1.5M | 500.000/500.000 |
| 1.5M-2M | 500.000/500.000 |
| 2M-2.5M | 500.000/500.000 |
| 2.5M-3M | 500.000/500.000 |
| 3M-3.34M (yazma-ufku) | 340.000/340.000 |
| 3.34M+ (öğütme) | 659.999/659.999 |
| **TOPLAM** | **2.999.999/2.999.999 (%100)** |

**Yöntem — yazma-tekrarı tohumu:** koşunun TAM yığın-yazma günlüğü
(46.847 yazma; 24.279'u ≤#1M) sırada tekrarlandı → #1M anında yığın
durumu hassas (yalnız 512 bayt aktif alan + 4 bayt okuma-ilk). 1M sonrası
API YOK (son #227.181) · rdtsc YOK (son #532.453) — saf hesap fazı;
sapma = motor hatası veya kod-fark olurdu: **ikisi de 0**.

- Tohum-boşluğu: 83 (TÜMÜ PE-başlık baytları @0x1000003c+; 30/30 ham dosya
  baytıyla özdeş — oracle değil, deterministik; ders: bölüm-eşlemeli
  img_read başlık bölgesini kapsamıyor, ilk-bölüm-öncesi baytlar da
  tohumlanmalı).
- Kod-fark adayı: 0 — 1M-4M penceresinde 0x10be804f dışında fark yok.
- **Bölge 4-16 commit doğrulaması: 13/13 crc + 13/13 0xffbc** — değer VE
  talimat düzeyinde (harness yazma-kancası sayaç geleneği: kayıt insn =
  emülasyon insn + 1; 13/13 sabit).

## 2. BÖLGE BOYUT TABLOSU 1-16 (Y331)

Yazma günlüğünde boyut YAZIMI yok (EIP-izleme dışı sınıf) → **CRC
yürüyüşaraması**: tabandan ileri artımlı CRC-32 (V411 formülü init=0
final=not); commit crc'sine eşleşen uzunluk = boyut.

- Formül doğrulaması: bölge-1 (bilinen 0x4559) tek-eşleşme ✓
- **Tam-sayı zamanlama yasası: commit-aralık = 39.499 + 16×boyut** —
  15/15 bölge tamsayı-dakik (r5 16.00 · r9 16.00 · r10 16.00 çevrim/bayt)
- **Bölge-6:** crc=0xffffffff sentinel DEĞİL — all-zero içeriğin doğal
  CRC-32'si (bölüm-4 kuyruk dolgusu; her önek eşleşir); boyut yasadan:
  **8 bayt**
- **Bölge-12 gizemi ÇÖZÜLDÜ:** bölge-2 ile aynı crc = her ikisi 1-baytlık
  bölge ve İKİSİ DE **0xea işaretçi baytını** doğruluyor (0x10589791 /
  0x105a06a7 — 'ea + dword-adres' kayıt deseni). Aynı içerik → aynı crc;
  yeniden-doğrulama / çatlak-yeniden-imza mimarisi ELENDİ.

| Bölge | Taban | Boyut | Bölge | Taban | Boyut |
|---|---|---|---|---|---|
| 1 | 0x105d9984 | 17.753 | 9 | 0x1073a1f0 | 28.192 |
| 2 | 0x10589791 | 1 | 10 | 0x1077ac4d | 63.205 |
| 3 | 0x106a886e | 862 | 11 | 0x10bba168 | 12 |
| 4 | 0x10b6e579 | 3.583 | 12 | 0x105a06a7 | 1 |
| 5 | 0x10735bf8 | 17.908 | 13 | 0x106c4346 | 17 |
| 6 | 0x10c002a0 | 8 (0-dolu) | 14 | 0x10bba12c | 12 |
| 7 | 0x1061a30b | 13 | 15 | 0x10701afd | 2.272 |
| 8 | 0x10000024 | 144 (PE-hdr) | 16 | 0x106b3cb0 | 71 |

Toplam 1-16: **134.054 bayt**.

## 3. M1 MOTOR ANATOMİSİ (Y332)

Öğütme fazı (3.34M-4M; 660k talimat; 16 benzersiz EIP × 41.250 çevrim) =
**bölge-17'nin CRC yürüyüşü**. Döngü gövdeleri:

```
A @0x10721d6d: movzx esi,[eax]      ; bayt oku
               xor esi,ecx          ; crc ^ bayt
               clc                  ; (şase)
               and esi,0xff
               test esi,0x4ea65d16  ; (şase)
               mov esi,[esi*4+0x1075d7e0]  ; TABLO
               jmp B
B @0x105813c2: shr ecx,8
               xor ecx,esi          ; crc ^= tablo
               inc eax              ; ileri
               stc                  ; (şase)
               test ebx,ebp         ; (şase)
               xor ecx,0x23824eda   ; MASKE ÇÖZ
               dec edx              ; sayaç
               jmp denetleyici
```

**Kanıt:** tablo @0x1075d7e0 = standart CRC-32 tablosu XOR 0x23824eda —
**256/256 girdi özdeş**. Döngü-içi sabit XOR maskeyi geri alır → net
etki = standart CRC-32 (yürüyüşaraması eşleşmelerinin açıklaması).
V410 "master^maske" mimarisi döngü-düzeyinde kanıtlandı.

## 4. SING POST-KAPI FAZI — OEP YOK (Y333)

Kapı #141.307.785 (NtRaiseHardError "File corrupted!") sonrası 1,68M
talimat hiç izlenmemişti. İki koşu:

- **v421s5** (TRACE_FROM=141.3M): olay-kancası izi OLAY ANINDA kapattı →
  ön-kapı 7.785 satır + tam olay halkaları (kapıya kadar)
- **v421s5b** (TRACE_FROM=141.308M — olay sonrası): post-kapı ana iz
  7.899 satır (#141.315.897 çökeye kadar)

**Sonuç:** istisna kaskadı (0xC0000008 @#141.307.800 → 0xC0000026) → SEH
işleyici 0x101d51a0 (2 talimat) → **kontrol kaybı**: PE-başlık baytlarının
kod olarak yürütülmesi (0x1000004e) · sıfır-sayfa kızak (6.046 talimat
`add [eax],al`) · 12 çılgın-işaretçi otomatik-haritası (0xdbabc92d,
0x9070ec5e, ...) · yığın 0x2f31-0x2f3f → FETCH-UNMAPPED 0x3000.

**"Post-OEP faza giriş" hipotezi yanıtladı: KAPIDA OEP YOK** — hüküm
terminal (MOB k4 aynası: post-el-sıkışma NULL dönüş). İki diyalektin de
bozuk-dosya yolu ölümdür. Ders: s5 (çöke #142.988.310) ile s5b (çöke
#141.315.897) ayrışması harness otomatik-harita etkileşimidir — post-hüküm
fazları harness-bağımlı; analiz sınırı kapıdır.

## 5. 8M İZ-UFKU — ÖNGÖRÜ DOĞRULANDI + BÖLGE 18-28 (Y334)

**v421t7:** 8M talimat · 397.6 sn · çökme yok · 7.999.999 satır.

**Bölge-17 öngörü testi (koşu ÖNCESİ kayıtlı):**

| | Öngörü | Gerçek |
|---|---|---|
| crc | 0x84b1e915 | **0x84b1e915** ✓ birebir |
| crc-yazım | ~#4.240.687 | #4.240.693 (+6) |

**Bölge 18-28 keşfi** (12 yeni): yürüyüş-başı tespiti (commit(k-1)+39.400
sonrası ilk döngü-A; EAX=taban, EDX=boyut) — yasa-fark **+6 tüm 12 bölgede
sabit**; **CRC değer-kanıtı 12/12** (statik imajdan hesap = runtime commit).

| Bölge | Taban | Boyut | crc | Bölge | Taban | Boyut | crc |
|---|---|---|---|---|---|---|---|
| 17 | 0x10b84760 | 56.696 | 0x84b1e915 | 23 | 0x10588723 | 4.202 | 0xf005bf73 |
| 18 | 0x10b45027 | 7.184 | 0x4278947a | 24 | 0x105a858d | 48.063 | 0xc1424857 |
| 19 | 0x106a192d | 28.477 | 0xaefcf018 | 25 | 0x10b81d2b | 10.801 | 0x76612541 |
| 20 | 0x10be648a | 65.158 | 0x10d8e80c | 26 | 0x10753026 | 102 | 0xe7e505c5 |
| 21 | 0x10767d39 | 28.962 | 0xac3ad775 | 27 | 0x10c002ac | 84 | 0x25c62117 |
| 22 | 0x105ccf21 | 223 | 0xe6f7d307 | 28 | 0x10741014 | 11.532 | 0xe211f0b8 |

Tutarlılık: toplam döngü iterasyonu **261.484 = bölge 17-28 toplam bayt**
(her iterasyon 1 bayt ✓). Bölge 1-28 toplam: **395.538 bayt**. Bölge-18
tabanı 0x10b45027, V411 dev-bölge sonunun (0x10b4501e) 9 bayt sonrası.

**Bölge-29 öngörüsü (V422 testi):** taban 0x1069f65f · 8.906 bayt · crc
**0x3032dad5** · crc-yazım ~#8.133.785 (8M koşusu yürüyüşün 544. baytında
bitti).

## 6. KAMPANYA + AĞ (Y335)

- **3-bayt kampanyası:** 98 birim (s0: 50 · s1: 48) · hit 0 (beklenti ~3) ·
  2 shard CPU-stabil; canavar birimler 46-84 dk/birim — çok-günlük görev,
  kontrol-noktası disipliniyle geri-dönüşüme dayanıklı.
- **Ağ:** 429 sürüyor — 7. tur 3+ deneme (169 bayt gövde) · liste hazır
  (8 parça + MD5).

## 7. TAMAMLANMA

| Bileşen | V420 | V421 |
|---|---|---|
| MOB | 82,1 | **83,0** |
| SING | 74,2 | **74,6** |
| GENEL | 78,9 | **79,6** |

- MOB: VM-emülasyon 97→98 (1M-4M kapandı) · atıf 96→98 (bölge 1-28
  değer-kanıtı + öngörü testi) · statik üretim 88→89 (motor anatomisi)
- SING: atıf 97→98 (post-kapı kapanışı — ömür döngüsü tamamen haritalı)

## 8. TESLİMATLAR

- `v421_kritik_bulgular.json` · `v421_tamamlanma_analizi.json`
- `Yontemler.md` Y330-Y335 · `TotalGuided.md` V421 bölümü
- Betikler: v421_3a (emülasyon) · v421_4a/4b (boyut+yasa) · v421_kosu_s5/s5b
  (SING ayna) · v421_kosu_t7 (8M) · v421_6a (indirme) · v421_8a (teslimat)
- Ham veri: v421t7 8M iz + olay günlükleri · v421s5/s5b SING izleri ·
  bölge-17/29 öngörü JSON'ları · v421_3a/4a/4b analiz çıktıları

## 9. V422 ÖNERİSİ

1. **MOB 4M-8M emülasyonu** — 8M iz hazır; mekanizlar (yazma-tekrarı
   tohumu + PE-başlık tohumu) kuruldu; bölge 17-28 üretim sitelerinin
   değer-düzeyi + bölge-29 öngörü testi (crc 0x3032dad5 @~#8.133.785)
2. **Kampanya sürdürme** — ilk hit beklentisi ~3 (değişmedi)
3. **İz-ufku 16M adayı** — bölge sonlanma davranışı (imaj yüzdesi ↔ bölge
   sayısı) için
4. **Bölge tiling analizi** — 28 bölgenin imaj üzerindeki örtüşme/
   bitişiklik haritası (bölge-5 sonu → bölge-9 tabanı -4 bayt; bölge-18 ↔
   V411 dev-bölge +9 bayt ipuçları)
5. **Orijinal dosya** — ağ 429 (8. tur listesi hazır)
6. **SING bölge-faz aynası** — MOB bölge döngüsünün SING diyalektindeki
   karşılığı (kapı-öncesi üretim penceresi izleme)

## 10. OTURUM SONU ARŞİV DÜZELTMESİ VE NİHAİ DOĞRULAMA (Y336)

Teslimat sonrası bağımsız doğrulama (klon-geri) ham arşiv commitinde
(2e98bf4) yol hatası buldu: 38 dosya `tmp/push_v421_ham/repo/ham_veri/…`
iç içe yolunda (kopyala_gz rel-parametresi mutlak yoldu × fonksiyon içi
`{WORK}/repo/` öneki). Üç adımlı kapanış:

| Commit | İçerik |
|---|---|
| 6e0fa74 | 38 dosya doğru `ham_veri/v393/` yoluna taşındı — içerik blob değişmedi (düzeltme öncesi kanıt: gzip -t ✓ · 7.999.999 satır ✓ · SHA-256 `c8bd8d49…` kaynakla özdeş ✓) |
| 5199473 | Kaynak-taraflı tamlık denetimi bulgusu: 8b listesi v418 deseninden eksikti → s5/s5b tam set (yaz_pencere 76 MB→gz · snap · canli · blob_sira · sayfa_okuma/yazma) + t7 olay_yigin/sayfa_yazma + başlatma logları + betikler 8c/8d/8e |
| (bu) | DURUM_RAPORU ek + Yontemler Y336 + 8d nihai sürüm |

**Nihai bağımsız doğrulama (temiz klon): 14/14** — HEAD 5199473 · tmp/
ağacı yok · kaynak tamlığı 67/67 v421 çıktısı arşivde · 8M iz gzip -t +
7.999.999 satır + baş/son satır spotu · ana teslimatlar + Y330-Y335 ·
kampanya kontrol noktaları.

**Süreç envanteri (kapanış anı):** sandbox geri-dönüşümü OLMADI (oturum
bağlam doldu, makine devam etti) — kampanya shard'ları 21:02'den beri
kesintisiz; son tamamlanan birim s0 #19:39 / s1 #17:01 (canavar birimler
sürüyor, hit 0). 60 saniyelik çift-shard olayı kontrol noktasına
yazılmadan yakalandı ve temizlendi (Y336 ders 3). İndirme döngüsü canlı:
7. tur deneme 6 (hâlâ 429); deneme 7 ~22:55.
