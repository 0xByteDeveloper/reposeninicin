# DURUM RAPORU — V477 (H4-2b KAPANIŞI: import isim şifresi referanssız kırıldı + GOD_SSS_TIER_REHBERI)

**Tarih:** 2026-12-11 · **Araç:** vmp394 v0.5.0 · **Zincir:** 1e7e1def → bu sürüm
**Kapsam:** (1) **H4-2b TAMAMLANDI** — .Okv çözümleyici tablosunun statik kırığı
(Ö69-Ö78): koçan↔API **ad** bağlaması **%94,5 referanssız** (kabul ≥%90 ✅) /
%99,5 tam-K doğrulamasıyla · 266 girdilik referanssız import tablosu ·
FULLUNPACK v2 (.text farkı 2284 → 53 bayt). (2) **GOD_SSS_TIER_REHBERI.md
oluşturuldu** (kullanıcı talebi — dört-a tanımı · katman merdiveni · M1-M12 ·
MVP mesafesi ~4-6 puan). (3) Şifreli-string sorusu yanıtlandı (SING2 .data —
dürüst: çözülmedi, açık kalem). (4) Yöntem kataloğu 449 → **457/457** (+Y459-Y466).
**Test:** 133+1s ana paket + test_yontem 7/7 (457/457 katalog).

---

## 0) YÖNETİM ÖZETİ

| Soru | Sonuç |
|---|---|
| H4-2b: koçan↔API ad bağlaması ≥%90 | **GEÇTİ — %94,5 REFERANSSIZ** (205/217; tam-K ile 216/217=%99,5) — üretim zinciri özgün dosyayı OKUMAZ |
| .Okv çözümleyici tablosu kırıldı mı? | **EVET** — .]9M içinde 12-bayt kayıt dizisi [dll-grup][isim-blob][.Okv-T] (~660 kayıt) + isim şifresi = konumsal-XOR (blob = isim ⊕ K(i)) |
| K anahtar-akışı referanssız türetilebiliyor mu? | **EVET** — Y464 çapa-oylaması: paketli dosyanın kendi düzmetinleri (.]9M DLL adları + hint/name + .Okv CRT grubu) → K[0..32] kanıtlı; kuyruk (33+) istatistiksel |
| FULLUNPACK .text geri-yazımı | **2284 → 53 bayt** (%0,007; 13 küçük bölge — düz-e8 girişleri, L4 halkası) |
| K evrensel mi (VMP sabiti)? | **HAYIR** — dosya-başına özgü (MOB/SING/SING2 ile eşleşmedi); ama önyükleme zinciri her dosyada çalışır |
| Ölçüm hatası bulundu mu? | **EVET (Ö78)** — eski e8-atıf penceresi (±16) 87/257 stub'ı KOMŞU koçana atıyordu; düzeltme ölçümü %65,7→%99,5 taşıdı |
| SING2 .data:1075CD0E şifreli stringleri çözüldü mü? | **HAYIR (dürüst)** — basit şifre aileleri eşleşmedi, doğrudan kod referansı yok; Y42-emülatör kampanyası bekliyor (rehber §6/4) |

## 1) H4-2b ÇÖZÜM ZİNCİRİ (Ö69-Ö78) — scripts/v477_0..14

**Ö69 — Deterministik okuma kestirimi (Y459):** 40 koçan stub'ı 4'er
rastgele-çağıran koşusuyla izlendi; koşular-arası okuma KESİŞİMİ = gerçek
yol (junk tohum-duyarlı, gerçek tohum-bağımsız). Sonuç: her stub tam 1
adet .Okv tablo okuması yapar; kalan binlerce okuma junk.

**Y460/Kanun:** aynı API'nin tüm stub kopyaları AYNI adresten AYNI V'yi
okur: _invalid_parameter 9 kopya → 0x445b9f → 0x82a3848d · UpdateWindow →
0x4a4f51 → 0x5f0a6b3f · fseek → 0xfdc48 → 0x3285c0a1. V = API kimliği;
yükleme-zamanında çözücü [T]'yi API adresiyle yamar.

**Ö71 — Terminal-duyarlılık (Y461):** V'nin 32 biti tek tek çevrildi;
terminal = V + K_junk + imm32 (toplama-deseni kanıtı; iz: `mov
edi,[esp+…]` → `mov edi,[edi+ecx*4+0x9b13c638]` → `lea edi,[edi+ecx+0xc1806d88]`).

**Ö75 — Kayıt dizisi (Y462):** stub okuma adresleri .]9M'de
0xbb1000-0xbb3000'de kümeleşir (354 tekil T) → **12-bayt adımlı kayıt
dizisi**: `[dw1: DLL-grup-başlığı RVA][dw2: isim-blob RVA][dw3: .Okv-T
RVA]` — ~660 kayıt; dw1 yalnız grup ilk kaydında DLL işaretçisidir.

**Ö76 — İsim şifresi (Y463):** isim-blob = **isim ⊕ K(i)** — konumsal XOR,
dosya-başı sabit K. Kanıt: MessageBoxA/W şifreli önekleri ilk 10 baytta
ÖZDEŞ ("MessageBox"), 11. baytta 'A'/'W' ayrışır; UpdateWindow aynı K'yı
doğrular; _invalid_parameter… (35 B) K[0..34] tek kayıttan türetir.
IMGUIM K = `29 54 a9 51 a1 40 7c f3 e0 b9 6a cc 8f …` (43 bayt).

**Ö77 — Referanssız önyükleme (Y464/Y465):** paketli dosyanın KENDİ
düzmetinleri (18 DLL adı + hint/name kayıtları + .Okv CRT grubu =
"MessageBoxA"…) × kayıt blob'ları → ≥2-farklı-isim VE ≥2-farklı-blob
çapraz desteği → K[0..11] (8 çapa); çapa-oylaması (api-ms-*.dll
başlıkları, 26-29 karakter) → K[0..32]; istatistiksel kuyruk (tüm-geçerli
disiplini) → K[0..38]. Tuzaklar çözüldü: aynı-blob çiftleri (FlsSet/
FlsGet → aslında **Tls** kayıtları!) ve tek-konum charset eşitlikleri
('j'↔'A') — kazanan aday olduğu gibi kullanılır.

**Ö78 — e8-atıf düzeltmesi (Y466):** koçan e8'i ff-konumunun +1'inde
(push+call, 6↔6 bayt); eski ±16 pencere 87/257 stub'ı komşuya attı.
Düzeltilmiş referansla nihai ölçüm.

### 1a) NİHAİ ÖLÇÜMLER

| Ölçüm | Değer |
|---|---|
| Koçan↔API ad bağlama — referanssız üretim | **205/217 = %94,5** (kabul ≥%90 ✅) |
| — tam-K doğrulaması (ölçüm modu) | **216/217 = %99,5** (kalan: 34-karakter ailenin kuyruk konumu 33) |
| Referanssız import tablosu | **266 dll!api** (DLL grup başlıkları çözüldü: d3d11 · D3DCOMPILER_47 · KERNEL32 · USER32 · GDI32 · SHELL32 · MSVCP140 · IMM32 · dwmapi · VCRUNTIME140 · api-ms-win-crt-×9 …) |
| FULLUNPACK v2 (.text geri-yazımlı) | fark 2284 → **53 bayt** (%0,007) · sha256 5fcef2e2… · 30.186.496 B |
| K evrensellik testi | MOB/SING/SING2 → EŞLEŞMEDİ (dosya-başına anahtar) |

### 1b) Gerçek örnek — çıktının içinden (kullanıcının x1.3 sorusunun
IMGUIM karşılığı: "MessageBoxA bile şifreli" — artık çözülü hâliyle):

```
kayıt @0xbb1b9a:  dw1(grup)  dw2=0xafd4b0  T=0x6a6fdd
blob @0xafd4b0:   64 31 da 22 c0 27 19 b1 8f c1 2b cc …
                  ⊕ K = 29 54 a9 51 a1 40 7c f3 e0 b9 6a cc …
                  = "MessageBoxA\0"
koçanlar:         e8=0xa6fd (+9 kopya daha aynı T'yi okur) → USER32.dll!MessageBoxA
```

## 2) GOD_SSS_TIER_REHBERI.md — OLUŞTURULDU (kullanıcı talebi)

İçerik: dört-a tanımı (herhangi dosya · referanssız · tam unpack · devirt)
· katman merdiveni L0→L5 (zaman cetveli: saniyeler/dakikalar/saatler) ·
M1-M12 güncel değerler (ağırlıklı genel **~%94**, +2) · MVP kalan-mesafe
dürüst listesi (~4-6 puan; universalAllver dışsal) · yol haritası
(H4-2c → K-kuyruğu → düz-e8 → SING2 strings → universalAllver → tam devirt)
· kullanım kılavuzu · güvenilirlik beyanı.

## 3) ŞİFRELİ STRİNG SORUSU (SING2 .data:1075CD0E) — DÜRÜST YANIT

Kullanıcının gösterdiği bölge (`.data:1075CD0E 21 2b 0b 07 07` …)
Singularity.vmp.dll (=SING2) .data'sında: LZMA-decode edilmiş içerikte
0x75c000-0x75e000 bölgesi **%95,2 oranında <0x60 değerli** tek-parça
şifreli string tablosu. Denenenler: Y66 isim-KDF (SING/SING2 tohumları) —
eşleşmedi · 768 dönüşüm bataryası (XOR/ADD/SUB sabitleri · pozisyon-XOR ·
harf-indeksi) — okunabilir çıktı YOK · VA-referans taraması (kodda
`0x1075cd0e` imm32'si) — YOK (referanslar hesaplanmış → VM-içi).
**Sonuç: bu tablo henüz ÇÖZÜLMEDİ** — açık kalem olarak GOD_SSS_TIER_REHBERI
§6/4'te kayıtlı; saldırı planı: Y42-string-emülatör kampanyası (string-
tüketici fonksiyonların VM girişlerinden). NOT: MOB/SING'in VMP KATMAN
stringleri (Y42 41.471 talimat/karakter error-string KDF'si + Y66 isim-KDF)
o dosyalarda çözülmüştü — bu tablo farklı bir katman (yazar-kendi ya da
VMP string-protection), SING2'ye özgü açık.

## 4) METRİKLER (M1-M12)

| # | Metrik | Şimdiki değer | Δ |
|---|---|---|---|
| M1 | Yöntem kataloğu | **457/457 %100** | +8 |
| M2-M7 | tespit · profil · altın · çift-doğrulama · tohum · L4-referanslı | ✅ | — |
| M8 | L4-referanssız 6 halka | **5,5/6 (~%92)** — API-ad ✅ (%94,5) · tam-devirt ◐ | +1 |
| M9-M11 | kapsül · test · tutarlılık | ✅ (133+1s · 7/7) | — |
| M12 | sürüm ekseni | 2/12 (dış girdi) | — |
| Ağırlıklı genel | **~%94** | +2 |

## 5) KOD/BELGE DEĞİŞİKLİKLERİ + TESLİMATLAR

| Dosya | Değişiklik |
|---|---|
| scripts/v477_0..14 | keşif · derin iz · duyarlılık · kayıt dizisi · K türetimi · önyükleme · ölçüm · FULLUNPACK v2 |
| download/Yontemler.md | +Y459 (deterministik okuma) · Y460 (paylaşım kanunu) · Y461 (delta testi) · Y462 (kayıt dizisi) · Y463 (konumsal-XOR) · Y464 (çapa-oylaması) · Y465 (kuyruk uzatma) · Y466 (e8-atıf düzeltmesi) |
| knowledge/yontem_endeksi.yaml | 449 → 457 (yeniden üretildi; aracta 14 · belge 14 · arşiv 429) |
| **download/GOD_SSS_TIER_REHBERI.md** | **YENİ TESLİMAT** (kullanıcı talebi) |
| download/ImguimDemo.vmp_FULLUNPACK_v2.exe | **YENİ TESLİMAT** (.text geri-yazımlı, 30,2 MB) |
| DEV_PROJECT_GUIDE.md | v1.7 — H4-2b kapanışı + H4-2c satırı + V477 giriş bloğu |
| out/v477/*.json | kanıt çıktıları (10 dosya — yeniden üretilebilir) |

## 6) SONRAKİ HALKALAR

1. **H4-2c:** FULLUNPACK çalıştırılabilirliği (.rdata meta-veri
   yeniden-kurulumu + .idata yeniden yazımı — isimler elimizde) + K-kuyruğu
   %100 (konum 33+).
2. **Düz-e8 devirt:** kalan 53 bayt .text (13 bölge).
3. **SING2 .data string kampanyası** (Y42-uyarlaması).
4. **universalAllver:** 10 dış örnek (kullanıcı girdisi).

**Yönetim kararı bekleyen:** yok — planlı akış (H4-2c) devam eder.
