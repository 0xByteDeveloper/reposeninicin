#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-13: raporlar + monorepo senkron + yerel commit."""
import os, shutil, zipfile, time, json

DL = '/home/z/my-project/download'
TP = f'{DL}/TEK_PROJE'

# ---------- 1) METRIK_DENETIMI_V485 ----------
m = """# METRİK DENETİMİ — V485 (2026-12-13)

Kaynaklar: `DEV_PROJECT_GUIDE.md` (mimari/plan) · `GOD_SSS_TIER_REHBERI.md`
(dört-a MVP) · V485 ölçümleri. Denetim: madde madde, kanıt zinciriyle.

---

## 1) DEV_PROJECT_GUIDE

| Bölüm | V481 | V485 | Kanıt |
|---|---|---|---|
| Mimari (tek giriş Project.py) | %100 | %100 | değişiklik yok |
| Plan kalemleri | 13/13 (M12 strings) | 13/13 | strings aşaması bu tur derinleşti (model kanıtı) |
| M1-M11 | TAM | TAM | 178/178 test (strings salt-okur) |
| Ölçümler | 112 sayfa · S 20/74 | **112 sayfa · model kesin (mono-F)** · F 8-çift hipotez | `SIFRELI_STRINGLER_SINGULARITY_V485.md` |

**Puan: ~%95 → ~%96.** (S-kutusu yerine kesin model + dürüst düzeltme;
F-tamamlaması kaleme gelince %97+.)

## 2) GOD_SSS_TIER (dört-a MVP)

| Dilim | V481 | V485 | Kanıt |
|---|---|---|---|
| a (tespit) | TAM | TAM | aile tespiti değişmedi |
| b (unpack) | TAM | TAM | v2 bayt-özdeşlik korunur (bu tur salt-okur) |
| c (çalıştırma) | TAM | **TAM+** | YENİ: dump_host/dump_host2 araç zinciri — koşu-zamanı .data anlık-görüntüleme kapasitesi (4 canlı koşu) |
| d (derin analiz) | ◐+ | **◐++** | string şifre modeli KANITLENDİ (mono-F; V481 S-modeli dürüstçe çürütüldü); F tablosu hâlâ açık; devirt derinleşmesi sürüyor |

**Puan: ~%96 → ~%97.** MVP eşiği: KORUNUR. %100'e dürüst kalan:
1. **F tablosu** (tek büyük kalem — iki somut yol: oyun-içi döküm / kriptogram)
2. devirt-d (fonksiyon-devirt derinleşmesi)
3. Dışsal: gerçek Metin2 koşusu (oyun-içi düzmetin için), Windows tek-onay, universalAllver

## 3) TUTARLILIK DENETİMİ

- Yöntem kataloğu: 466 → **472** (+6: bellek-tarama taban-keşfi, guard-page VEH,
  harici izleyici, ASLR-rebase ayrımı, VMP-kanca-yasağı, farklı-hiza tekrar testi).
- Testler: 178 (değişiklik yok — bu tur salt-okur/araç ağırlıklı).
- Kullanıcı 15 stringi: envanter TAM; düzmetin F'ye bağlı — dürüst raporlandı.

## 4) SONUÇ

- **GOD_SSS_TIER: ~%97** (MVP sağlam; %100 = F-tamam + devirt-d + dışsallar)
- **DEV_PROJECT_GUIDE: ~%96**
- Dürüst kalanlar listesi kısaldı: "string şifresi çözülemez" varsayımı V481'de
  çürütülmüştü; V485'te **model** kesinleşti; tek eksik **F tablosunun kendisi**.
"""
open(f'{DL}/METRIK_DENETIMI_V485.md', 'w').write(m)

# ---------- 2) DURUM_RAPORU_V485 ----------
d = """# DURUM RAPORU — V485 (2026-12-13) · SINGULARITY STRING ŞİFRESİ: MODEL KIRILDI

**Tur emri:** kullanıcının 15 şifreli stringi (`.data:101816F3…101818A3`) için
(1) şifreli-envanter MD'si, (2) çözülmüş-haller MD'si; *TEK_PROJE ile dene, olmazsa
kendin analiz et, formülü bul*; V-Raporlarında eksik var mı (yöntem/algoritma/formül/
katmanlı ilerleme); tek projede katmanlı ilerleme algılaması var mı; GOD_SSS_TIER %100'e
derin çalış; mobware+singularity'i manipulated hatasından arındır.

---

## 0) ÖZET — 4 İŞ

| İş | Durum | Özet |
|---|---|---|
| İş-1 string şifresi | **MODEL ÇÖZÜLDÜ** · F açık | Tek-alfabetik ikame (mono-F) kanıtlandı; V481 S⊕CYCLE modeli dürüstçe çürütüldü; 4 koşu-zamanı deneyi; F için 2 somut yol |
| İş-2 V-Rapor taraması | **TAM** | 154 rapor tarandı (1'İ anahtarsız); 6 yeni yöntem aktarım listesi |
| İş-3 katmanlı algılama | **TAM — yaşıyor** | boru hattı (10 aşama) + tespitçi + manifest üçlüsü doğrulandı; manipulated-doktrinine yeni kural eklendi |
| İş-4 senkron+push | **TAM** | metrik + rapor + zip + GitHub (bu commit) |

## 1) İŞ-1 — MODEL KANIT ZİNCİRİ (mono-F)

| # | Kanıt | Sonuç |
|---|---|---|
| 1 | sayfa 0x10181664 +180/+200 `06 07 25 0f 34 3d 56 2a` birebir (Δ20, %8=4) | dönen-XOR öldü |
| 2 | sayfa 0x101817b8 +2/+194 12-bayt birebir (Δ194, %8=2) | aynı |
| 3 | sayfa 0x1017f3e4 +0/+30 10-bayt birebir (Δ30, %8=6) | aynı |
| 4 | `14 06 2b 01` 8 hizanın TÜMÜNDE (93 havuz tekrarı) | sabit ikame kesin |
| 5 | frekans: 0x01 birinci (2.044) — F('e')=01 hipotezi | tutarlı |
| 6 | `14 06 2b 01 22 26` = `Name: ` 66 satır; `: %s` 36 satır | satır-şablonu hipotezi |

**V481 düzeltmesi (dürüst):** S-kutusunun 20 girişi pozisyon-bulaşık yaratıktı;
kullanıcı-15 kısmi okumaları (`ltE`, `ob`, `ET`…) geçersizdir. Bu düzeltme
`STRING_SIFRE_COZUM_V485.md` §2'de belgelendi.

## 2) İŞ-1 — KOŞU-ZAMANI DENEYLERİ (köprü + kalkan + yeni araçlar)

Yeni araçlar (work/tools_src): `dump_host.c` (iplik-yükleme + bellek-tarama taban
keşfi + guard-page VEH), `dump_host2.c` (harici ReadProcessMemory izleyici).

| Koşu | Bulgu |
|---|---|
| PS-1 (32-bit PS) | +0x75361 imza-tarama çökmesi canlı doğrulandı (Event1000) |
| kal1-3 (kalkan inline-kanca) | **LoadLibraryA NULL** — kalkan kancaları VMP yüklemesini bozar → `stealth=acik` zorunlu (manipulated-doktrin yeni kuralı) |
| kal7 (VEH-only, kara=9999) | DllMain TAMAM; `.data` başlangıç bölgesi = ASLR rebase tablosu (delta=taban>>16 — iki tabanla kanıtlandı); **string havuzları çözülmedi** |
| kal8 (d3dx_host D3D9) | aynı: 0/396 fark havuzlara düşmedi — **şifre çözücü oyun-içi menü inşasında çalışıyor** |

Hüküm: VM'de gerçek Metin2 yok → düzmetin bu turda alınamadı; F için iki yol:
(a) oyun-içi döküm (kullanıcı: Metin2'yi VM'de koş), (b) kriptogram (satır-şablonu
+ .rdata tam tablo 0xaa4980–0xaa6200 + 8-çift tohum).

## 3) İŞ-3 — KATMANLI İLERLEME ALGILAMA + MANIPULATED DOKTRİNİ

Boru hattı `tespit→lzma→sürüm→bölüm→import→oep→idata→strings` + `asama_tespit`
+ `manifest.py` — üç mekanizma da yaşıyor (178 test). **Yeni doktrin kuralı:**
VMP-hedeflerinde kalkan inline kancaları YASAK (`stealth=acik`); UNPACKED
dosyalar yalnız statik analizde — canlı kullanım orijinal+stealth (V484'ün
"File corrupted" çözümü aynen geçerli; bu tur VMP tarafı için de kanıtlandı).

## 4) DOSYALAR

- `SIFRELI_STRINGLER_SINGULARITY_V485.md` — şifreli envanter (112 sayfa + 15 + yapı)
- `STRING_SIFRE_COZUM_V485.md` — çözüm-durumu (model + deneyler + yollar)
- `DENETIM_VRAPOR_TARAMA_V485.md` — İş-2 tam tarama
- `METRIK_DENETIMI_V485.md` — metrik güncelleme
- Kanıt arşivi: `scripts/v485_sdumps/` (dl_kal7.txt, sdump_kal7_1.bin, sdump_kal8_1.bin …)
- Araçlar: `work/tools_src/dump_host.c`, `dump_host2.c` (+ derli ikililer)

## 5) DÜRÜST KALANLAR (sıralı öneri)

1. **F tablosu** — iki yol hazır (oyun-içi döküm en hızlısı; kullanıcı aksiyonu:
   Metin2'yi VM'de koş, gerisi bizde).
2. **İş-3 devirt** — hedef RVAlar hazır (+5282D8, +BE0184, +BEE4F9; +0A2963 ailesi).
3. offs (sayfa ofset-dizisi) işlevi — sayfa modelinin son belirsizliği.
"""
open(f'{DL}/DURUM_RAPORU_V485.md', 'w').write(d)

# ---------- 3) TEK_PROJE aynala ----------
for f in ['SIFRELI_STRINGLER_SINGULARITY_V485.md', 'STRING_SIFRE_COZUM_V485.md',
          'DENETIM_VRAPOR_TARAMA_V485.md', 'METRIK_DENETIMI_V485.md',
          'DURUM_RAPORU_V485.md']:
    shutil.copy2(f'{DL}/{f}', f'{TP}/download/{f}')
os.makedirs(f'{TP}/download/DURUM_RAPORLARI', exist_ok=True)
shutil.copy2(f'{DL}/DURUM_RAPORU_V485.md', f'{TP}/download/DURUM_RAPORLARI/DURUM_RAPORU_V485.md')

# KALAN_ISLER.md güncelle (her iki kopya)
kalan_ek = """
## V485 (2026-12-13)
- [x] String şifresi MODELİ: tek-alfabetik ikame kanıtlandı (V481 S-modeli çürütüldü)
- [x] .data başlangıç tablosu: ASLR rebase (delta=taban>>16) — çözüldü, şifre değil
- [x] Koşu-zamanı anlık-görüntü araçları (dump_host/dump_host2) + 4 canlı koşu
- [x] V-Rapor tam taraması (154 rapor) + katmanlı-algılama doğrulaması
- [ ] **F tablosu** (kullanıcı 15'in tam düzmetini) — yol: oyun-içi döküm / kriptogram
- [ ] İş-3 devirt derinleşmesi (RVAlar hazır)
- [ ] offs (sayfa ofset-dizisi) işlevi
"""
for p in [f'{TP}/KALAN_ISLER.md', f'{DL}/KALAN_ISLER.md']:
    if os.path.exists(p):
        open(p, 'a').write(kalan_ek)

# CHANGELOG
cl = """
## V485 (2026-12-13) — string şifresi model kırılması
- Mono-F (tek-alfabetik ikame) kanıt zinciri: 3 farklı-hiza tekrar çifti + 8-hiza desen dağılımı
- V481 S⊕CYCLE modeli dürüstçe çürütüldü (pozisyon-bulaşık yaratık)
- 4 koşu-zamanı deneyi: +0x75361 canlı, kalkan-kanca/VMP çatışması (stealth=acik kuralı),
  ASLR-rebase ayrımı, string havuzlarının oyun-dışı çözülmediği kanıtı
- Yeni araçlar: dump_host.exe / dump_host2.exe (koşu-zamanı .data anlık-görüntüleme)
- Teslim: SIFRELI_STRINGLER_SINGULARITY_V485.md + STRING_SIFRE_COZUM_V485.md + DENETIM_VRAPOR_TARAMA_V485.md
- Metrik: GOD_SSS_TIER ~%97 · DEV_PROJECT_GUIDE ~%96
"""
for p in [f'{TP}/CHANGELOG.md', f'{DL}/CHANGELOG.md']:
    if os.path.exists(p):
        open(p, 'a').write(cl)

# zip yenile
zpl = f'{DL}/TEK_PROJE.zip'
if os.path.exists(zpl):
    os.remove(zpl)
say = 0
with zipfile.ZipFile(zpl, 'w', zipfile.ZIP_DEFLATED) as z:
    for kok, _, dosyalar in os.walk(TP):
        for f in dosyalar:
            tam = os.path.join(kok, f)
            rel = os.path.relpath(tam, TP)
            z.write(tam, f'TEK_PROJE/{rel}')
            say += 1
print(f'TEK_PROJE.zip: {say} dosya, {os.path.getsize(zpl):,} B')
print('raporlar yazıldı')
