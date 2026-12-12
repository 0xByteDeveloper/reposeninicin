# DURUM RAPORU — V485 (2026-12-13) · SINGULARITY STRING ŞİFRESİ: MODEL KIRILDI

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
