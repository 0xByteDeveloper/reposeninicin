# METRİK DENETİMİ — V480 (2026-12-11) · TEK PROJE %=?

**Soru:** TEK PROJE, DEV_PROJECT_GUIDE.md ve GOD_SSS_TIER_REHBERI.md
metriklerine yüzde kaç uyumlu? (V479 denetimi + V480 kazanımları)
İlke: "çözüldü" her cümle TANIMLI KAPSAMLA okunur.

---

## 1) TEK PROJE ↔ DEV_PROJECT_GUIDE.md

### 1a. DEPO MİMARİSİ (§3) — değişiklik yok
8/10 tam + 2 bilinçli dışarıda (scripts/ arşiv, upload/ girdi) →
**%100 işlevsel uyum** (tek-giriş Project.py; "vXXX betiği kullan" dönemi
kapalı — V478 kanıtı geçerli).

### 1b. V468 İCRA PLANI (§6)
A0-A8 ✅ · B ✅ · C ✅ · D ✅ · E ✅ · H ✅ · H3 ✅ · H4-1 ✅ · H4-2a ✅ ·
H4-2b ✅ · **H4-2c ◐ dilim-1 ✅ + V480: 5-isim türetme yöntemi (Y474)
tanımlandı — 3/5 kriptografik kanıt** · İ6 🔄 · λ ⬜ → **%92 (değişmedi)**

### 1c. TAMAMLANMA KARNESİ (M1-M12)

| # | Metrik | V479 | **V480** | Durum |
|---|--------|------|----------|-------|
| M1 | Katalog testli | 464/464 | **465/465** (+Y474) | ✅ |
| M2 | Tespit 7/7 | 7/7 | 7/7 | ✅ |
| M3 | Profil matrisi | 5/5 | 5/5 | ✅ |
| M4 | Altın + aile-dışı | 2/2+2 | 2/2+2 | ✅ |
| M5 | Çift-doğrulama | TAM | TAM | ✅ |
| M6 | Tohum 4 profil | 4/4 | 4/4 | ✅ |
| M7 | .text bayt-özdeş | TAM | TAM | ✅ |
| M8 | Referanssız 6 halka | 5,5/6 | 5,5/6 + Y474 kanalı | ◐ |
| M9 | Kapsül 5×7 | TAM | TAM | ✅ |
| M10 | universalAllver | 2/12 | 2/12 (dışsal) | ◐ dışsal |
| M11 | Test paketi | 163/163 | 163/163 | ✅ |
| M12 | doc↔KB↔kod | bağlı | bağlı | ✅ |

Eşit-ağırlık ham: **%92,5** · M10 hariç: **%94,7** (V479: %94,6)

## 2) TEK PROJE ↔ GOD_SSS_TIER_REHBERI.md

### 2a. DÖRT-A TESTİ

| | Ölçüt | V480 |
|---|-------|------|
| a | Herhangi dosya | ✅ |
| b | Referanssız | ✅ — isim türetmede 4 kanal: yapı/sözlük/referans/Y474-çağrı-bağlam (3/5 kriptografik kanıt: _wassert, _purecall, fclose) |
| c | Tam statik unpack | ✅ yapısal (v3) · gerçek yükleyici = insan |
| d | Devirt | ◐ tohum %100 · bağlama %94,5 · fonksiyon-devirt kalan |

**MVP eşiği: SAĞLANIYOR. Ağırlıklı genel: ~%95 → ~%95,5.**

### 2b. %100 YOL HARİTASI (öncelik sıralı — teknik kalemler)

1. **Fonksiyon-devirt derinleşmesi** (~2 puan): 53 bayt düz-e8 + MOB/SING
   VM-giriş serimi — emulatu.py + referanssız envanter hazır (H5)
2. **H4-2c dilim-2** (~0,5): MOB/SING/SING2 import bölümlerinin keşfi
3. **Ö79 ölçüm modu** (~0,5): Y459-Y466 yönteminin asama_okv'ye eklenmesi
4. **Y474 entegrasyonu** (~0,2): asama_idata'ya otomatik düşme kanalı
5. Dışsal: universalAllver 10 örnek (~1) · Windows çift-tık (~0,5)

**Teknik tepe: ~%99,2 → %100 için 1-2 dışsal girdi + insan testi.**

## 3) DENETİM YANITLARI (bu turun ek soruları)

- **V-Raporlarında eksik yöntem var mı?** Örneklem denetimi (25/45 rapor,
  48 Y-kod): **eksik YOK.** V478 tam taraması (GELISIM_TARIHI 21 formül +
  KAYNAK_HARITASI) geçerli.
- **Katmanlı ilerleme algılama var mı?** **VAR:** 9 aşamalı boru hattı
  (cli.py) + aşama-aşama manifest.json kaydı + --stage tek-katman inişi.

## 4) YÖNTEM

Tüm sayılar bu oturumda yeniden ölçüldü: katalog sayımı (465 · YAML
doğrulamalı) · örneklem denetimi (rastgele tohum=42) · Y474 kanıtları
(FULLUNPACK_v2 .text çözümleme + .rdata vftable + UTF-16 string okuma).
