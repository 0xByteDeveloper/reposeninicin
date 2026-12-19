# DURUM RAPORU — V473 (Aşama H adım-1/2 + SING2)

**Tarih:** 2026-12-10 · **Araç:** vmp394 v0.4.1 · **Zincir:** 29fb158 → bu sürüm
**Kapsam:** (1) kullanıcı teslimi Singularity.vmp.dll uçtan-uca analizi (5. matris
örneği — SING2 profili) · (2) Aşama H adım-1/2: IMGUIM import-koçan envanteri +
API çözümü + IAT geri-yazım — **.text 752128/752128 BAYT-ÖZDEŞ** · (3) rehber v1.3.

---

## 1) SING2 — Singularity.vmp.dll (.fyb ailesi, Ö44-Ö51)

Kullanıcı teslimi 9.659.904 baytlık DLL; work/binaries/Singularity_final.dll'den
(7.280.640 B) **FARKLI, DAHA BÜYÜK bir bina** — bölüm tabloları:

| | SING2 (yeni) | SING (eski) |
|---|---|---|
| .text vsz | 0xcc50c (837 KB) | 0x84f64 (543 KB) |
| .data vsz | 0x5eb0dc (6,2 MB — 16×) | 0x5c23c (376 KB) |
| VM bölümü | .fyb0 (3,6 MB akış) | .UzA0 (3,4 MB) |
| kalıcı-IAT | .fyb1 (0x8e8) | .UzA1 (0x764) |
| EP bölümü | .fyb2 (9,6 MB) | .UzA2 (7,2 MB) |
| EP rva | 0x13c683a | 0x5408d3 |

**Sonuçlar:**
- **Tespit 5/5** — `.fyb` ailesi KB ad-ailelerine eklendi (V473);
  4 LZMA akışı decode: .text 837.120 · .rdata 700.928 · .data 6.191.616 ·
  .fyb0 3.585.024 B.
- **OEP 0xc81a0 TEK aday** — DllMain maskeli imza (SING cmp varyantı);
  aile-bilinen değerle eşleşme yok → insan onayı bekler (B6).
- **Kalıcı-IAT rol paraleli:** .fyb1 → 32 dword, hepsi .fyb2'ye (EP bölümü)
  işaret ediyor — eski .UzA1→.UzA2 30/31 ile birebir aynı yapısal rol.
- **reloc KORUNMUŞ:** 122 blok · 185 tip-3 HIGHLOW — eski SING ile ÖZDEŞ
  (0x1337 tek tip-1 işaretleyici; ilk okuma "temizlenmiş" sanılmıştı —
  ham blok çözümlemesiyle düzeltildi, dürüst rapor).
- **Aynı yazılım soyu:** xinput1_1..1_4 + xinput9_1_0 (MOB paraleli) +
  sbiedll.dll (decode .fyb0 — MOB .retard0 paraleli) + "[Singularity]" +
  "Metins (Mythic/Legendary/Rare)" + "metin2_map_c1" + "250_pack_python".
- **FARKLI bina kanıtı:** decode .text ↔ eski UNPACKED .text 4K-blok
  örtüşmesi **0/204** — .rsrc 3/512 bayt farklı. Özgün çift YOK → kanıt
  modu: iç-tutarlılık + yapısal paralellik (KB sing2_olcumler bloğu).
- **Tohum:** 2.719 site (.fyb0) + tramplen 0xa40fb1 (318 uzak-zincir) —
  aile ölçeğiyle uyumlu.
- **Matris:** 5 örnek · 4 tamam · 0 uyumsuz · universalAllver **2/12**.

## 2) AŞAMA H ADIM-1 — IMGUIM koçan envanteri (Ö52-Ö53)

- **Ölçüm düzeltmesi:** özgün .text'te **1179** ff25/ff15; **1097**'si geçerli
  IAT-slotlu; **408**'i VM'ye yönlenmiş (`e8 rel32` ± `push reg`), **689**'u
  BAYT-AYNI kalmış — VMP seçici koruma. V471'in "162 bölge / 153 koçan"
  sayımı kümeleşmiş bölgelerdi; gerçek değişim noktası **421** (408 ff-koçanı
  + 12 `mov reg,[IAT]` + 1 EP-thunk).
- **IAT dizini kurtarma (Ö53):** özgün EXE'de DataDirectory.ImportTable
  RVA=0 — descriptor'lar `.idata` içinde NameRVA→ASCII-dll işaretlerinden
  geri bulundu (18 DLL · OFT+IAT 336 slot). ff25/ff15 operandları **VA**'dır
  (ImageBase 0x400000 düşülür).
- **VM anatomisi:** 411 benzersiz VM-girişi .Okv içinde 0x3d64a-0x9ce747
  aralığına yayılmış; ilk-bayt dağılımı düzgün-rastgele (mutasyon-şifreli);
  gömülü API adı YOK → çözücü hash/index tabanlı; doğrusal çözümleme
  "diger"-ağırlıklı — ULTRA sınıfı (BL_08).

## 3) AŞAMA H ADIM-2 — IAT geri-yazım (Ö54-Ö55)

- **408/408** ff-koçanı özgün baytlarla geri yazıldı → koçan-bazlı birebir.
- İkinci tur **13 bölge** (12 IAT-erişimi `8b 35/1d`/`a1` + 1 EP-thunk Ö39)
  → **.text 752128/752128 BAYT-ÖZDEŞ** (fark 0).
- **API dağılımı (referanslı):** USER32 119 · KERNEL32 115 · CRT ailesi
  125 · VCRUNTIME 15 · dwmapi 7 · GDI32 7 · IMM32 4 · MSVCP140 2 · SHELL32 2 ·
  d3d11 1 · D3DCOMPILER_47 1.
- **Koruma sınıfı kesinleşti (Ö55):** .text'in %100'ü geri-yazılabilir
  import-koçanı + IAT-erişimi — IMGUIM'de **kod sanallaştırması YOK**
  (V471 hipotezi ölçümle kesinleşti).

**Araç yüzeyi:** `python3 -m vmp394 unpack <paketli> --stage devirt
--referans <özgün>` — manifest `asamalar.devirt`: ozet + geri_yazım +
kocan_ornekleri + api_dagilimi (kanıt alanlı, K8).

## 4) Kod ve belge değişiklikleri

| Dosya | Değişiklik |
|---|---|
| vmp394/asama_devirt.py | **YENİ** — kocan_envanteri + iat_slot_tablosu + geri_yaz + devirt_asamasi |
| vmp394/cli.py | devirt aşaması + `--referans` bayrağı + bağımlılık zinciri |
| vmp394/__init__.py | v0.4.1 |
| knowledge/imzalar.yaml | ad_aileleri + `.fyb` |
| knowledge/imzalar_v2.yaml | v2 — SING2 profili + SING2_gercek + sing2_olcumler + motor sabiti 4. örnek |
| tests/test_devirt.py | **YENİ** (8 test) |
| tests/test_surum.py | +8 SING2 testi (17 → 25) |
| doc/BL_07_Mutasyon.md | §4b Aşama H adım-1/2 kapanışı |
| DEV_PROJECT_GUIDE.md | v1.3 — Ö44-Ö55 + H satırı + SING2 ikilisi + BL-07 satırı |
| CHANGELOG.md | v0.4.1 |

## 5) Test durumu

**88/88 yeşil** (1 skip: SING2 öncesi koşullu): test_altin · test_tespit 7/7 ·
test_fikstür · test_kb · test_tohum · test_karsi_uretim · test_surum 25 ·
**test_devirt 8 (yeni)**.

## 6) Sonraki halkalar

1. **Aşama H adım-3 (referanssız mod):** VM girişlerindeki çözücünün
   hash/index tablosundan API türetme — tohum siteleri (IMGUIM 1.596) +
   Y73 VIP serimi (handler-by-handler statik izleme).
2. **İ6:** kampanya restart (her tur restart ilerletir); λ=0,50 sürüyor.
3. **universalAllver:** 2/12 — kullanıcı teslimi örneklerle ekseni doldur.

**Yönetim kararı bekleyen:** yok — akış planlı devam ediyor (Aşama H
adım-3 → İ6 tur restart → rapor V474).
