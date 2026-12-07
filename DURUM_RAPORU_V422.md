# DURUM RAPORU V422

**Tarih:** 2026-12-07 · **Kapsam:** MOB 4M-8M emülasyon kapanışı (0-8M uçtan
uca) · fetch-kanalı deşifreme keşfi · M1 motor talimat semantiği · 16M
iz-ufku (bölge-29 öngörü testi + bölge 30-66) · yazma-halkası dersi · SING
bölge-faz aynası · tiling analizi

**Girdi durumu:** V421 arşivi doğrulandı (GitHub 1e266a0; klon-geri 14/14).
Sandbox İKİ KEZ geri döndü: (1) pip paketleri sıfırlandı (capstone/unicorn/
pefile geri kuruldu); (2) 8M iz silindi — GitHub arşivinden geri yüklendi
(gzip -t ✓ · SHA-256 `c8bd8d49…` özdeş ✓ · 7.999.999 satır ✓ — Y335
sigortası ÇALIŞTI). Kampanya kontrol noktasından kayıpsız devam (98 birim).

---

## 1. MOB 4M-8M EMÜLASYONU — ÇÖZÜMSÜZ SAPMA 0 (Y337)

v421t7 8M izi ile 4M sonrası 4M talimat emüle edildi (yazma-tekrarı tohumu:
193 bayt + okuma-ilk 283 bayt):

| Segment | Birebir |
|---|---|
| 4.0M-4.5M … 7.5M-8.0M (8 segment) | her biri 500.000/500.000 |
| **TOPLAM** | **3.999.999/3.999.999 (%100)** |

API 0 · rdtsc 0 · fs-TEB 0 · tohum-boşluğu 0 · kod-fark 0.
**MOB 0-8M emülasyonu UÇTAN UCA KAPALI:** 0-1M (V420-4a) + 1M-4M (V421-3a)
+ 4M-8M (V422-1b).

## 2. FETCH-KANALI DEŞİFREMESİ — V418-#9 YENİDEN SINIFLANDI (Y337)

İlk koşuda (v422_1a) tek sapma: `movzx esi,[eax] @#5.043.504` — EAX =
**0x10be804f** (V418-#9 kod-fark adresinin kendisi), iz ESI=0xc8, emülatör
overlay 0x09. Köken:

| Kanal | 0x10be804f değeri |
|---|---|
| Statik imaj (disk) | 0xc8 (anlamsız `enter 0x68f,3`) |
| Yürütme (fetch/disasm) | 0x09 (V418-#9 bulgusu) |
| Veri okuması (movzx) | **0xc8 — ham kalır** |

**V418-#9 "kod-fark" değil, FETCH-KANALI DEŞİFREME artifact'ı.** Düzeltme:
overlay yalnız EIP-fetch'e (fetch_read) — veri okumaları ham imajdan →
sapma 0. Anlamı: **bölge CRC yürüyüşleri HAM (deşifresiz) imaj üzerinden
hesaplanıyor** — statik hesabın runtime commit'le eşleşmesinin yapısal
nedeni.

## 3. M1 MOTOR TALİMAT DÜZEYİ SEMANTİĞİ (Y338)

8M kesinti anındaki ECX üç fazlı doğrulandı:

- #7.999.984: ECX = `0xcb5ee112` = crc_raw[0:544] (maskesiz, birebir)
- 545. iterasyon maskeli faza kesildi: ECX = `0x952f3d06` =
  crc_raw[0:545] ^ 0x23824eda (döngü-B `xor ecx,0x23824eda` henüz yürütülmedi)
- Commit yazımı **~ECX** (final ^FF): crc_aile(bölge-17) = `0x84b1e915` =
  runtime kanıt; crc_raw = 0x7b4e16ea

Formül disiplini: **CRC-32 init=0 final=^FF (V411)** — zlib.crc32
(init=0xFFFFFFFF) FARKLI değer üretir; analizlerde crc_aile kullanılır.

## 4. 16M İZ-UFKU — DETERMİNİZM + BÖLGE 29-66 (Y339)

**v422t9:** 15.999.999 satır · çökme yok · iz 1.43 GB.

**Determinizm kanıtı:** 16M izinin ilk 7.999.999 satırı 8M iziyle
BİREBİR (satır-satır tarama).

**Yazma-halkası dersi (Y340):** YAZRING=800000 → **60.000 kayıt
kapasitesi**. 16M koşusunda halka DÖNDÜ: 0-8.36M yazmaları sessizce
kayboldu (kalan: son 60.000 kayıt, min #8.363.174). 8M koşusundaki "60.000
yazma TAMAMEN günlüklü" ifadesi aslında tam-sınır doluluğuydu. Telafi:
commit değerleri İZDEN çıkarıldı (previous-line deseni: önceki satır EIP
0x106141e9 → şu anki ECX = yazılan crc).

**Bölge-29 öngörü testi — GEÇTİ:**

| | Öngörü (V421, koşu öncesi) | Sonuç (16M izi) |
|---|---|---|
| crc | 0x3032dad5 | **0x3032dad5** ✓ birebir |
| insn | ~#8.133.785 | #8.133.784 (yazma-kancası +1 geleneğiyle tam) |

**Bölge 30-65 keşfi:** 36 yeni bölge, **36/36 değer-kanıtı**
(crc_aile(statik) = runtime commit):

- b30: taban 0x1056f465 · 2.050 bayt (komşu-commit yasası b29→b30:
  72.299 = 39.499+16×2050 ✓)
- b32/b44/b50: 1-baytlık 0xea işaretçi doğrulamaları (crc 0xbf20f499 —
  bölge-2/12 sınıfının üç yeni üyesi)
- b63: **PE-başlık bölgesi** (taban 0x100000b8 · 32 bayt) —
  bölüm-eşlemeli okuyucular başlığı kaçırır; dosya-başı okuması gerekir
- Zamanlama netleşmesi: komşu-commit aralığı = 39.499+16×boyut;
  yürüyüş-başı→commit = 16×boyut + ~5 (genel gider yürüyüş-dışı hazırlıkta)

**Bölge tablosu 1-65: 778.687 bayt · 65/65 değer-kanıtlı.**
**Bölge-66 öngörüsü (V423 testi):** taban 0x105e644b · 30.610 bayt · crc
**0x9d6e2a6d** · commit ~#16.073.007 (16M koşusu 26.048/30.610 bayt
işlenmişken bitti).

## 5. SING BÖLGE-FAZ AYNASI — KAPALI (Y341)

SING'in tam-kapsama yazma günlüğünde (v421s5, kapıya kadar):

- MOB commit mimarisi SING'de **YOK**: 0x2f7b58'e 0 yazma · MOB commit
  EIP'leri 0 kez
- SING'in kendi üretim penceresi: **#139.66M-141.31M** (kapıya 1.65M kala)
  — 0x2f6de8 işaretçi akışı: 10.135 yazma · **683 benzersiz değer** (662'si
  imaj-içi veri işaretçisi; liste-gezme deseni, medyan 53 talimat aralık)
- Durum hücreleri: 0x2f6e96/9a/9c ← 0x43 → **0xffbc** → 0x82 (3 tekil
  imza — MOB'un ffbc sabiti SING'de paylaşımlı ama tekil)
- Kesişim: 662 işaretçiden yalnız 61'i MOB bölgelerine (%9) — iki katmanın
  doğrulama kapsamları büyük ölçüde ayrık

**Sonuç:** İki diyalekt farklı bütünlük mimarileri kullanıyor — MOB
periyodik bölge-CRC (65+ bölge), SING tek-geçiş işaretçi-listesi (683
girdi). "Bölge-faz aynası" hipotezi yanıtlandı: SING'de ayna YOK.

## 6. TİLİNG ANALİZİ (bölge 1-28 tabanlı)

- **Sıfır örtüşme** (birleşim = ayrı toplam 395.531 bayt) —
  yeniden-imza/çatlak mimarisi elendi
- **+4 bayt kuralı:** 5 komşu çiftinde tam +4 boşluk (b23→b2, b19→b3,
  b5→b9, b9→b28, b25→b17) — yapısal gruplama ipucu
- b6/b27 (0x10c002a0/0x10c002ac): imaj penceresi düzeltmesi — bölüm-4
  kapsamı RVA 0x550000+0x6b0400=0xc00400; **imaj içindir** (önceki
  0x10bf8200 sabiti yanlıştı); bölüm-4 kuyruk sıfır-dolgusu
- Commit sırası = bölge numarası ≠ taban sırası — motor bölgeleri liste
  düzeniyle (imaj taraması değil) geziyor

## 7. KAMPANYA + AĞ (Y342)

- **3-bayt kampanyası:** s0: 50 · s1: 48 birim · hit 0 (beklenti ~3) ·
  canavar birimler sürüyor; kontrol-noktası disiplini bu oturumda İKİ
  gerçek geri-dönüşümde kayıpsız kanıtlandı
- **Ağ:** 429 sürüyor — 8. tur deneme 3 (169 bayt gövde)

## 8. TAMAMLANMA

| Bileşen | V421 | V422 |
|---|---|---|
| MOB | 83,0 | **84,5** |
| SING | 74,6 | **75,2** |
| GENEL | 79,6 | **80,8** |

- MOB: vm-emülasyon 98→99 (0-8M uçtan uca) · atıf 98→99 (bölge 1-65 değer
  kanıtı + öngörü) · statik üretim 89→90 (motor semantiği)
- SING: atıf 98→99 (bölge-faz aynası kapanışı)

## 9. TESLİMATLAR

- `v422_kritik_bulgular.json` · `v422_tamamlanma_analizi.json`
- `Yontemler.md` Y337-Y342 · `TotalGuided.md` V422 bölümü
- Betikler: v422_0b (iz geri-yükleme) · v422_1a/1b (4M-8M emülasyon) ·
  v422_2a (tiling) · v422_3b (bölge çıkarımı) · v422_4a/4b/4c (SING
  ayna) · v422_kosu_t9 (16M) · v422_5a (indirme) · v422_7a (teslimat)
- Ham veri: v422t9 16M iz (1.43 GB → gzip split 2 parça) + olay günlükleri
  (ring-dersi belgeli) · v422_3b bölge 30-65 · v422_bolge66_ongoru

## 10. V423 ÖNERİSİ

1. **MOB 8M-16M emülasyonu** — 16M iz hazır; bölge-66 öngörü testi (crc
   0x9d6e2a6d @~#16.073.007); fetch-only overlay + PE-başlık tohumu
   mekanizmaları kurulu
2. **İz-ufku 32M adayı** — bölge sonlanma davranışı: 4M→16 bölge ·
   8M→28 · 16M→65; oran sabitleniyor mu? (bölge-67+ keşfi)
3. **Kampanya sürdürme** — ilk hit beklentisi ~3 (değişmedi)
4. **Yazma-halkası bütçesi** — 32M koşusunda YAZRING≥200.000 (16M
   dersinin uygulanması; ring-kaybı olmasın)
5. **SING işaretçi-listesi çözümü** — 683 girdili listenin semantiği
   (korunan fonksiyon tablosu mu? statik çapraz doğrulama)
6. **Orijinal dosya** — ağ 429 (9. tur listesi hazır)
